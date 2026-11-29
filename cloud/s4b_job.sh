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
curl -sS -L --fail --retry 5 --retry-delay 10 -o "data/raw/$MASK" "https://pla.esac.esa.int/pla/aio/product-action?MAP.MAP_ID=$MASK" || exit 1
echo "mask: $(sha256sum "data/raw/$MASK" | cut -d' ' -f1)"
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
