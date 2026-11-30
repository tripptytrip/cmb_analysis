#!/bin/bash
# Stage 4b's registered run on a pod (docs/prereg/stage4b.md). In order:
#
# 1. fetch the common mask and the real sky's files (the cleaned map, its two halves, the missing-pixel mask);
# 2. fetch Planck's realizations 0 to 3 and bring them down: the small test's skies;
# 3. start fetching realizations 60 to 299 and bringing each down as it arrives, on two streams, each with its own
#    reducer and kept at most three realizations ahead of it (keeping the files of 60 to 69 for the arrival checks,
#    deleting the rest once brought down);
# 4. make the small test of the run's new parts (one of Planck's skies stands in for the real one); and only if it
#    passes, delete its realizations' files and
# 5. make the registered run, which waits for the files it needs.
#
#   bash cloud/s4b_run_job.sh
set -u
SIMS=/root/sims
mkdir -p data/raw "$SIMS" job
# However the job ends: Planck's files are deleted, so that the job's end can be written even on a full disk, and
# the list of them (with each file's SHA-256) comes back with the job's record.
finish() {
    rm -f -- "$SIMS"/*.fits "$SIMS"/*.part
    cp "$SIMS/SOURCES.tsv" job/planck-sources.tsv 2> /dev/null
}
trap finish EXIT
for f in COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits COM_CMB_IQU-smica_2048_R3.00_full.fits COM_CMB_IQU-smica_2048_R3.00_hm1.fits \
         COM_CMB_IQU-smica_2048_R3.00_hm2.fits COM_Mask_CMB-HM-Misspix-Mask-Int_2048_R3.00.fits; do
    curl -sS -L --fail --retry 5 --retry-delay 10 -o "data/raw/$f" "https://pla.esac.esa.int/pla/aio/product-action?MAP.MAP_ID=$f" || exit 1
    echo "$f: $(stat -c %s "data/raw/$f") bytes, $(sha256sum "data/raw/$f" | cut -d' ' -f1)"
done
# The pod's memory and disk, once a minute: the first start of this run was stopped by its memory, the second by its
# disk (docs/prereg/stage4b.md). Memory: all in use, then apart ("anon") from the file cache ("file"), which gives way.
( while true; do
    echo "$(date -Is) $(cat /sys/fs/cgroup/memory.current 2> /dev/null) $(grep -E '^(anon|file) ' /sys/fs/cgroup/memory.stat 2> /dev/null | tr '\n' ' ')$(grep oom_kill /sys/fs/cgroup/memory.events 2> /dev/null) disk $(df -B1 --output=used,avail /root | tail -n 1)" >> job/memory.log
    sleep 60
done ) &
WATCH=$!
bash scripts/fetch_sims.sh "$SIMS" 0 3 > job/fetch-small.log 2>&1 || exit 1
python3 -W error::RuntimeWarning -m experiments.stage4b reduce "$SIMS" 0 3 > job/reduce-small.log 2>&1 || exit 1
# Two streams from the archive, on halves of the realizations, each with its own reducer taking its files in order,
# and each kept at most three realizations ahead of its reducer, so that waiting files cannot fill the disk (stage 4b's
# second start filled 80 GB so).
PLANCK=data/derived/working/planck
AHEAD=3 AHEAD_OF=$PLANCK bash scripts/fetch_sims.sh "$SIMS" 60 179 > job/fetch.log 2>&1 &
FETCH_A=$!
AHEAD=3 AHEAD_OF=$PLANCK bash scripts/fetch_sims.sh "$SIMS" 180 299 > job/fetch-b.log 2>&1 &
FETCH_B=$!
CMB_DELETE_RAW_FROM=70 python3 -W error::RuntimeWarning -m experiments.stage4b reduce "$SIMS" 60 179 > job/reduce.log 2>&1 &
REDUCE=$!
CMB_DELETE_RAW_FROM=180 python3 -W error::RuntimeWarning -m experiments.stage4b reduce "$SIMS" 180 299 > job/reduce-b.log 2>&1 &
REDUCE_B=$!
if ! CMB_SIMS=$SIMS python3 -W error::RuntimeWarning -m experiments.stage4b smoke-run > job/small-test.log 2>&1; then
    echo "the small test failed: the registered run is not made"
    tail -n 20 job/small-test.log
    kill "$FETCH_A" "$FETCH_B" "$REDUCE" "$REDUCE_B" "$WATCH" 2> /dev/null
    exit 1
fi
echo "the small test passed: $(tail -n 1 job/small-test.log)"
rm -f "$SIMS"/dx12_v3_smica_cmb_mc_0000[0-3]_raw.fits "$SIMS"/dx12_v3_smica_noise_mc_0000[0-3]_raw.fits   # its skies: the run does not read them
CMB_SIMS=$SIMS python3 -W error::RuntimeWarning -m experiments.stage4b run
status=$?
if [ "$status" = 0 ]; then
    wait "$FETCH_A" "$FETCH_B" "$REDUCE" "$REDUCE_B"    # done already: the run waited for every realization
else
    kill "$FETCH_A" "$FETCH_B" "$REDUCE" "$REDUCE_B" 2> /dev/null    # a failed run needs no more of them
fi
kill "$WATCH" 2> /dev/null
tail -n 2 job/fetch.log job/fetch-b.log job/reduce.log job/reduce-b.log
exit "$status"
