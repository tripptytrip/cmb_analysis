#!/bin/bash
# Stage 4b on a pod: fetch Planck's common mask and the simulated skies FIRST to LAST from the ESA archive, bring each
# down to the finer map as it arrives, and run COMMAND alongside; COMMAND waits for what it needs. The files of the
# first ten realizations are kept (the look's arrival checks read them); the rest are deleted once brought down, so
# that the pod's disk stays small.
#
#   bash cloud/s4b_job.sh FIRST LAST -- COMMAND...
set -u
FIRST=$1
LAST=$2
shift 2
[ "${1:-}" = "--" ] && shift
SIMS=/root/sims
MASK=COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits
mkdir -p data/raw "$SIMS" job
# The registered run also reads the real sky's statistics (REAL=1): the cleaned map, its two halves and the
# half-mission missing-pixel mask. The look never fetches them.
FILES="$MASK"
[ "${REAL:-0}" = "1" ] && FILES="$FILES COM_CMB_IQU-smica_2048_R3.00_full.fits COM_CMB_IQU-smica_2048_R3.00_hm1.fits COM_CMB_IQU-smica_2048_R3.00_hm2.fits COM_Mask_CMB-HM-Misspix-Mask-Int_2048_R3.00.fits"
for f in $FILES; do
    curl -sS -L --fail --retry 5 --retry-delay 10 -o "data/raw/$f" "https://pla.esac.esa.int/pla/aio/product-action?MAP.MAP_ID=$f" || exit 1
    echo "$f: $(stat -c %s "data/raw/$f") bytes, $(sha256sum "data/raw/$f" | cut -d' ' -f1)"
done
bash scripts/fetch_sims.sh "$SIMS" "$FIRST" "$LAST" > job/fetch.log 2>&1 &
FETCH=$!
KEEP_BELOW=$((FIRST + 10))
CMB_DELETE_RAW_FROM=$KEEP_BELOW python3 -W error::RuntimeWarning -m experiments.stage4b reduce "$SIMS" "$FIRST" "$LAST" > job/reduce.log 2>&1 &
REDUCE=$!
CMB_SIMS=$SIMS "$@"
status=$?
wait "$FETCH" "$REDUCE"
tail -n 2 job/fetch.log job/reduce.log
exit "$status"
