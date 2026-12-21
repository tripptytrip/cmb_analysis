#!/bin/bash
# R2a's null on a pod (docs/prereg/r2.md; D47). In order:
#
# 1. fetch the common mask from ESA's archive and check it against the SHA-256 recorded on this project's machine
#    (nothing of the real sky is fetched or read); the two files pushed with the job are checked by the code itself;
# 2. the small test of every part, on building seeds 1 and 2; and only if it passes,
# 3. the geometry (which pixels lie in which ring about every centre), shared out among the workers;
# 4. the null: seeds 87,001 to 88,000, shared out among WORKERS processes, one file a sky, so that a stopped run
#    goes on where it stopped;
# 5. done.json: which skies were made.
#
#   WORKERS=24 bash cloud/r2_null_job.sh
set -u
W=${WORKERS:-24}
PY="python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2"
mkdir -p data/raw job
f=COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits
want=23f49a3479073408b83a7f1bb2cca490d9be7f934b2e0e891524b6a1d06a5fc4
curl -sS -L --fail --retry 5 --retry-delay 10 -o "data/raw/$f" "https://pla.esac.esa.int/pla/aio/product-action?MAP.MAP_ID=$f" || exit 1
got=$(sha256sum "data/raw/$f" | cut -d' ' -f1)
echo "$f: $(stat -c %s "data/raw/$f") bytes, $got"
[ "$got" = "$want" ] || { echo "the common mask is not the one recorded here"; exit 1; }
# The pod's memory and disk, once a minute (stage 4b's first two starts were stopped by them).
( while true; do
    echo "$(date -Is) $(cat /sys/fs/cgroup/memory.current 2> /dev/null) $(grep -E '^(anon|file) ' /sys/fs/cgroup/memory.stat 2> /dev/null | tr '\n' ' ')$(grep oom_kill /sys/fs/cgroup/memory.events 2> /dev/null) disk $(df -B1 --output=used,avail /root | tail -n 1) load $(cut -d' ' -f1-3 /proc/loadavg)" >> job/memory.log
    sleep 60
done ) &
WATCH=$!
if ! { $PY geometry --smoke --part 0/1 && $PY null --smoke --part 0/1 && $PY done --smoke; } > job/small-test.log 2>&1; then
    echo "the small test failed: the null is not made"
    tail -n 20 job/small-test.log
    kill "$WATCH" 2> /dev/null
    exit 1
fi
echo "the small test passed: $(tail -n 1 job/small-test.log)"
pids=()
for i in $(seq 0 $((W - 1))); do $PY geometry --part "$i/$W" > "job/geometry-$i.log" 2>&1 & pids+=($!); done
status=0
for p in "${pids[@]}"; do wait "$p" || status=1; done
if [ "$status" != 0 ]; then echo "the geometry failed"; tail -n 5 job/geometry-*.log; kill "$WATCH" 2> /dev/null; exit 1; fi
echo "geometry: $(du -sh data/derived/rings/r2/geometry | cut -f1)"
pids=()
for i in $(seq 0 $((W - 1))); do $PY null --part "$i/$W" > "job/null-$i.log" 2>&1 & pids+=($!); done
status=0
for p in "${pids[@]}"; do wait "$p" || status=1; done
$PY done
made=$?
kill "$WATCH" 2> /dev/null
[ "$status" = 0 ] && [ "$made" = 0 ] || { echo "workers' status $status, skies complete: $([ "$made" = 0 ] && echo yes || echo no)"; tail -n 3 job/null-*.log; exit 1; }
echo "the null is made: $(cat data/derived/rings/r2/null/done.json | cut -c1-120)"
