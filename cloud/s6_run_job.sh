#!/bin/bash
# Stage 6a's registered run on a pod (docs/prereg/stage6a.md). In order:
#
# 1. fetch the common mask (nothing of the real sky is fetched or read);
# 2. make the small test of every part, on building seeds; and only if it passes,
# 3. make the registered run.
#
#   bash cloud/s6_run_job.sh
set -u
mkdir -p data/raw job
f=COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits
curl -sS -L --fail --retry 5 --retry-delay 10 -o "data/raw/$f" "https://pla.esac.esa.int/pla/aio/product-action?MAP.MAP_ID=$f" || exit 1
echo "$f: $(stat -c %s "data/raw/$f") bytes, $(sha256sum "data/raw/$f" | cut -d' ' -f1)"
# The pod's memory and disk, once a minute (stage 4b's first two starts were stopped by them). Memory: all in use,
# then apart ("anon") from the file cache ("file"), which gives way.
( while true; do
    echo "$(date -Is) $(cat /sys/fs/cgroup/memory.current 2> /dev/null) $(grep -E '^(anon|file) ' /sys/fs/cgroup/memory.stat 2> /dev/null | tr '\n' ' ')$(grep oom_kill /sys/fs/cgroup/memory.events 2> /dev/null) disk $(df -B1 --output=used,avail /root | tail -n 1)" >> job/memory.log
    sleep 60
done ) &
WATCH=$!
if ! python3 -W error::RuntimeWarning -m experiments.stage6 smoke > job/small-test.log 2>&1; then
    echo "the small test failed: the registered run is not made"
    tail -n 20 job/small-test.log
    kill "$WATCH" 2> /dev/null
    exit 1
fi
echo "the small test passed: $(tail -n 1 job/small-test.log)"
python3 -W error::RuntimeWarning -m experiments.stage6 run
status=$?
kill "$WATCH" 2> /dev/null
exit "$status"
