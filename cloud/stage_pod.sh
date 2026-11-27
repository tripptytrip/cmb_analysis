#!/bin/bash
# Make a booted pod ready to run this project at this checkout's commit:
#
#   bash cloud/stage_pod.sh POD_ID
#
# Pushes a git bundle of the current branch (the pod never holds GitHub credentials) and the pod scripts, then runs
# cloud/setup_pod.sh there. Refuses a dirty tree: a run's manifest must name a commit that holds its code.
set -euo pipefail
POD=$1
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "refusing: the tree has uncommitted changes" >&2
    exit 1
fi
BRANCH=$(git rev-parse --abbrev-ref HEAD)
CHESS=$HOME/Documents/dev/chess
RP=("$CHESS/.venv/bin/python" "$CHESS/scripts/runpod_pod.py")
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
COMMIT=$(git rev-parse --short "$BRANCH")  # what the bundle holds: this checkout may move on while the pod is set up
git bundle create "$STAGE/cmb.bundle" "$BRANCH" 2> /dev/null
"${RP[@]}" ssh "$POD" -- mkdir -p /root/cmb
"${RP[@]}" push "$POD" "$STAGE/cmb.bundle" /root/cmb/cmb.bundle
for f in setup_pod.sh pod_job.sh; do "${RP[@]}" push "$POD" "cloud/$f" "/root/cmb/$f"; done
"${RP[@]}" ssh "$POD" -- bash /root/cmb/setup_pod.sh /root/cmb/cmb.bundle "$BRANCH" 2>&1 | grep -E '^(code|stack|cpu|tests|bits):'
echo "staged $COMMIT on $POD"
