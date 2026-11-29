#!/bin/bash
# Stage 4b's registered run on a pod (docs/prereg/stage4b.md). In order:
#
# 1. fetch the common mask and the real sky's files (the cleaned map, its two halves, the missing-pixel mask);
# 2. fetch Planck's realizations 0 to 3 and bring them down: the small test's skies;
# 3. start fetching realizations 60 to 299 and bringing each down as it arrives (keeping the files of 60 to 69 for
#    the arrival checks, deleting the rest once brought down);
# 4. make the small test of the run's new parts (one of Planck's skies stands in for the real one); and only if it
#    passes,
# 5. make the registered run, which waits for the files it needs.
#
#   bash cloud/s4b_run_job.sh
set -u
SIMS=/root/sims
mkdir -p data/raw "$SIMS" job
for f in COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits COM_CMB_IQU-smica_2048_R3.00_full.fits COM_CMB_IQU-smica_2048_R3.00_hm1.fits \
         COM_CMB_IQU-smica_2048_R3.00_hm2.fits COM_Mask_CMB-HM-Misspix-Mask-Int_2048_R3.00.fits; do
    curl -sS -L --fail --retry 5 --retry-delay 10 -o "data/raw/$f" "https://pla.esac.esa.int/pla/aio/product-action?MAP.MAP_ID=$f" || exit 1
    echo "$f: $(stat -c %s "data/raw/$f") bytes, $(sha256sum "data/raw/$f" | cut -d' ' -f1)"
done
# The pod's memory, once a minute: the first start of this run was stopped by it (docs/prereg/stage4b.md).
( while true; do echo "$(date -Is) $(cat /sys/fs/cgroup/memory.current 2> /dev/null) $(grep oom_kill /sys/fs/cgroup/memory.events 2> /dev/null)" >> job/memory.log; sleep 60; done ) &
WATCH=$!
bash scripts/fetch_sims.sh "$SIMS" 0 3 > job/fetch-small.log 2>&1 || exit 1
python3 -W error::RuntimeWarning -m experiments.stage4b reduce "$SIMS" 0 3 > job/reduce-small.log 2>&1 || exit 1
# Two streams from the archive, on halves of the realizations; the reducer takes the files in order as they arrive.
bash scripts/fetch_sims.sh "$SIMS" 60 179 > job/fetch.log 2>&1 &
FETCH_A=$!
bash scripts/fetch_sims.sh "$SIMS" 180 299 > job/fetch-b.log 2>&1 &
FETCH_B=$!
CMB_DELETE_RAW_FROM=70 python3 -W error::RuntimeWarning -m experiments.stage4b reduce "$SIMS" 60 299 > job/reduce.log 2>&1 &
REDUCE=$!
if ! CMB_SIMS=$SIMS python3 -W error::RuntimeWarning -m experiments.stage4b smoke-run > job/small-test.log 2>&1; then
    echo "the small test failed: the registered run is not made"
    tail -n 20 job/small-test.log
    kill "$FETCH_A" "$FETCH_B" "$REDUCE" "$WATCH" 2> /dev/null
    exit 1
fi
echo "the small test passed: $(tail -n 1 job/small-test.log)"
CMB_SIMS=$SIMS python3 -W error::RuntimeWarning -m experiments.stage4b run
status=$?
wait "$FETCH_A" "$FETCH_B" "$REDUCE"
kill "$WATCH" 2> /dev/null
tail -n 2 job/fetch.log job/fetch-b.log job/reduce.log
exit "$status"
