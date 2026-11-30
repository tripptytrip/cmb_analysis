#!/bin/bash
# Launch a CPU pod and make one run on it: launch at the owner's confirmed ceiling, wait for SSH, ask the host its
# speed, stage this commit and run its tests there, start the run under the job guard, start the puller. Started as
# its own unit, so it does not depend on the session that started it:
#
#   systemd-run --user --unit=cmb-launch-NAME --working-directory=$PWD \
#       --setenv=NAME=look1 --setenv=OUTDIR=docs/data/stage2/look1 --setenv=MUST="result.json manifest.json" \
#       bash cloud/launch_run.sh TAG HOURS MAX_RATE -- python3 -W error::RuntimeWarning -m experiments.stage2 look
#
# The pod's deadline (HOURS from the launch) and the sweeper cap everything if any step fails; a failed step after
# the launch terminates the pod. The owner confirms the flavour, MAX_RATE, HOURS and the worst cost first. Steps
# that ask RunPod's API are tried again when refused: its rate limit is shared with every other pod's polling.
set -u
TAG=$1
HOURS=$2
MAX_RATE=$3
shift 3
[ "${1:-}" = "--" ] && shift
COMMAND=("$@")
NAME=${NAME:?the name of the run}                                       # no apostrophe in these: it would open a quote
OUTDIR=${OUTDIR:?the results folder, relative to the repository}
MUST=${MUST:-}
EXTRA=${EXTRA:-}
PULL_WAIT=${PULL_WAIT:-3600}
VCPU=${VCPU:-4}
FLAVOR=${FLAVOR:-cpu5c}
DISK=${DISK:-20}         # the pod's disk, GB
PUSH=${PUSH:-}           # files to put on the pod before its job starts: "LOCAL=PATH_IN_THE_REPOSITORY_THERE ..."
SLOWEST=${SLOWEST:-0.6}  # the speed gate's seconds: this box takes about 0.24
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO" || exit 1
CHESS=$HOME/Documents/dev/chess
RP=("$CHESS/.venv/bin/python" "$CHESS/scripts/runpod_pod.py")
PY=$REPO/.venv/bin/python
say() { echo "$(date -Is) $*"; }
try() {
    for i in 1 2 3 4 5; do
        "$@" && return 0
        say "retry $i: $*"
        sleep $((40 + RANDOM % 30))
    done
    return 1
}

say "launch $TAG for $NAME: ${COMMAND[*]}; ${HOURS} h cap, at most \$${MAX_RATE}/h, $FLAVOR with $VCPU vCPU and $DISK GB"
out=$("$PY" cloud/cpu_pod.py launch --tag "$TAG" --flavor "$FLAVOR" --vcpu "$VCPU" --hours "$HOURS" --max-rate "$MAX_RATE" --disk "$DISK" --yes 2>&1)
echo "$out"
POD=$(echo "$out" | sed -n 's/^launched \([a-z0-9]*\) .*/\1/p')
if [ -z "$POD" ]; then
    say "no pod launched; stopping"
    exit 1
fi
fail() {
    say "FAILED: $*; terminating $POD"
    try "${RP[@]}" terminate "$POD" || say "TERMINATE FAILED for $POD: its deadline and the sweeper remain; terminate it by hand"
    notify-send -u critical "cmb $TAG" "launch failed: $*" 2> /dev/null || true
    exit 1
}
try "${RP[@]}" wait-ssh "$POD" --timeout 900 || fail "no SSH"
try "${RP[@]}" ssh "$POD" -- mkdir -p /root/cmb || fail "no folder for the scripts"
try "${RP[@]}" push "$POD" cloud/speed_gate.py /root/cmb/speed_gate.py || fail "pushing the speed gate"
try "${RP[@]}" push "$POD" cloud/host_look.sh /root/cmb/host_look.sh || fail "pushing the host's description"
gate() { "${RP[@]}" ssh "$POD" -- python3 /root/cmb/speed_gate.py 2> /dev/null | tail -1; }
fast() { awk -v t="${1:-99}" -v most="$SLOWEST" 'BEGIN { exit !(t + 0 > 0 && t + 0 <= most) }'; }
speed=$(gate)
say "the host's speed gate: ${speed:-none} s (this box about 0.24; at most $SLOWEST)"
if ! fast "$speed"; then
    # A slow reading right after boot can be the pod still starting up. Say what the host looks like, and ask once more.
    "${RP[@]}" ssh "$POD" -- bash /root/cmb/host_look.sh 2>&1 | cut -c1-200
    sleep 45
    speed=$(gate)
    say "the speed gate again, 45 s on: ${speed:-none} s"
    "${RP[@]}" ssh "$POD" -- bash /root/cmb/host_look.sh 2>&1 | cut -c1-200
    fast "$speed" || fail "a slow host (${speed:-no answer} s)"
fi
stage() {
    staged=$(bash cloud/stage_pod.sh "$POD" 2>&1)
    local status=$?
    echo "$staged"
    return $status
}
try stage || fail "staging"
# Staging prints the pod's tests' last line and does not fail on it: read it here, and run nothing on a pod whose tests did not pass.
echo "$staged" | grep -E '^tests: ' | grep -q ' passed' || fail "the pod's tests did not pass"
if echo "$staged" | grep -E '^tests: ' | grep -q -E 'failed|error'; then fail "the pod's tests failed"; fi
for pair in $PUSH; do
    there="/root/cmb_analysis/${pair#*=}"
    try "${RP[@]}" ssh "$POD" -- mkdir -p "$(dirname "$there")" || fail "making room for ${pair%%=*}"
    try "${RP[@]}" push "$POD" "${pair%%=*}" "$there" || fail "pushing ${pair%%=*}"
    say "pushed ${pair%%=*}"
done
# Start the job detached on the pod; the local ssh is cut after 30 s (the job is setsid and nohup there, so it lives on).
timeout 30 "${RP[@]}" ssh "$POD" -- "cd /root/cmb_analysis && nohup setsid bash /root/cmb/pod_job.sh /root/cmb_analysis/job $PULL_WAIT -- ${COMMAND[*]} > /dev/null 2>&1 < /dev/null &" > /dev/null 2>&1
sleep 25
try "${RP[@]}" ssh "$POD" -- "grep -q 'job start' /root/cmb_analysis/job/lifecycle.log" || fail "the job did not start"
say "job started on $POD"
systemd-run --user --unit="cmb-pull-$NAME-$POD" --working-directory="$REPO" bash cloud/pull_run.sh "$POD" "$NAME" "$OUTDIR" "$MUST" "$EXTRA" \
    || fail "the puller did not start"
say "puller started for $POD (log ~/cmb-runs/pull-$NAME-$POD.log)"
