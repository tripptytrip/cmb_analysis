#!/bin/bash
# Pull a pod's run back to this box while it runs, and close the pod's job when it is done. Started as its own
# unit, so it outlives the session that started it:
#
#   systemd-run --user --unit=cmb-pull-NAME bash cloud/pull_run.sh POD_ID NAME OUTDIR "MUST ..." ["EXTRA ..."]
#
#   OUTDIR  the run's results folder, relative to the repository (docs/data/stage2/look1)
#   MUST    files that must be in OUTDIR before the pod is let go (result.json manifest.json)
#   EXTRA   other files to fetch once at the end, relative to the repository on the pod; they land under
#           data/derived/working/pod/NAME/ here
#
# Every PULL_EVERY seconds (default 180): pull OUTDIR into this repository, and the pod's job record into
# ~/cmb-runs/. When the pod's job has ended: pull again, fetch EXTRA, check MUST, then write PULLED on the pod (its
# job then deletes it). If a MUST file is missing from a job that ended well, PULLED is not written, so the pod waits
# out its pull wait (or its deadline) for the results to be fetched by hand; a job that failed lets its pod go at
# once. The pod's deadline and the sweeper cap everything if this box is down. Log: ~/cmb-runs/pull-NAME-POD.log.
set -u
POD=$1
NAME=$2
OUTDIR=$3
MUST=${4:-}
EXTRA=${5:-}
PULL_EVERY=${PULL_EVERY:-180}
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO" || exit 1
CHESS=$HOME/Documents/dev/chess
RP=("$CHESS/.venv/bin/python" "$CHESS/scripts/runpod_pod.py")
OUT=$HOME/cmb-runs
LOG=$OUT/pull-$NAME-$POD.log
mkdir -p "$OUT" "$OUTDIR" "data/derived/working/pod/$NAME"

log() { echo "$(date -Is) $*" >> "$LOG"; }

pull_all() {
    "${RP[@]}" pull "$POD" "/root/cmb_analysis/$OUTDIR/" "$OUTDIR/" >> "$LOG" 2>&1
    "${RP[@]}" pull "$POD" /root/cmb_analysis/job/ "$OUT/$NAME-$POD-job/" >> "$LOG" 2>&1
}

# One failed status call is not a missing pod: the API can fail for a moment. Three misses in a row, 30 s apart, are.
pod_alive() {
    for _ in 1 2 3; do
        "${RP[@]}" status 2> /dev/null | grep -q "^$POD " && return 0
        log "the pod was not listed; asking again"
        sleep 30
    done
    return 1
}

# The job has ended when it has marked DONE, or when its record, as last pulled, says so: on a full disk the mark
# cannot be written (stage 4b's second start).
job_ended() {
    "${RP[@]}" ssh "$POD" -- test -e /root/cmb_analysis/job/DONE 2> /dev/null && return 0
    grep -q "job exit" "$OUT/$NAME-$POD-job/lifecycle.log" 2> /dev/null
}

log "pull start: pod $POD run $NAME, results in $OUTDIR, pulling every ${PULL_EVERY}s"
while pod_alive; do
    if job_ended; then
        log "the pod's job has ended; final pull"
        pull_all
        for f in $EXTRA; do
            fetched=0  # a refused call (the API's rate limit, or its answer a moment late) must not lose a file: look 1 lost one so
            for _ in 1 2 3 4 5 6; do
                if "${RP[@]}" pull "$POD" "/root/cmb_analysis/$f" "data/derived/working/pod/$NAME/" >> "$LOG" 2>&1; then fetched=1; break; fi
                sleep 30
            done
            [ "$fetched" = 1 ] || log "could not fetch $f"
        done
        missing=0
        for f in $MUST; do
            [ -s "$OUTDIR/$f" ] || { log "MISSING $OUTDIR/$f"; missing=1; }
        done
        status=$(cat "$OUT/$NAME-$POD-job/job.exit" 2> /dev/null)
        [ "$status" = 0 ] || log "the job's exit status was not 0: '$status'"
        # A job that failed made no results to wait for: let the pod go at once (stage 4b's second start waited an hour).
        # Failed means a status other than 0, or none written at all (a full disk), as the pod's record shows it.
        failed=0
        if [ -n "$status" ] && [ "$status" != 0 ]; then failed=1; fi
        if [ -z "$status" ] && grep -q "job exit ;" "$OUT/$NAME-$POD-job/lifecycle.log" 2> /dev/null; then failed=1; fi
        if [ "$missing" = 0 ] || [ "$failed" = 1 ]; then
            [ "$missing" = 0 ] || log "the job failed, so its results will not come: letting the pod go"
            marked=0  # a refused call (the API's rate limit) must not pass for a written mark
            for _ in 1 2 3 4 5 6; do
                if "${RP[@]}" ssh "$POD" -- touch /root/cmb_analysis/job/PULLED >> "$LOG" 2>&1; then marked=1; break; fi
                sleep 40
            done
            if [ "$marked" = 1 ]; then
                log "everything pulled; PULLED written; the pod deletes itself"
            else
                log "everything pulled; PULLED COULD NOT BE WRITTEN: terminating the pod from here"
                "${RP[@]}" terminate "$POD" >> "$LOG" 2>&1 || log "TERMINATE FAILED for $POD: terminate it by hand"
            fi
            notify-send "cmb $NAME" "pulled; the pod deletes itself" 2> /dev/null || true
        else
            log "results missing: PULLED NOT written; fetch by hand before the pod's pull wait or deadline"
            notify-send -u critical "cmb $NAME" "results missing on $POD" 2> /dev/null || true
        fi
        exit "$missing"
    fi
    pull_all
    log "pulled ($(du -sh "$OUTDIR" 2> /dev/null | cut -f1))"
    sleep "$PULL_EVERY"
done
log "the pod is gone"
