#!/usr/bin/env bash
# Fetch Planck's 2018 end-to-end simulations for SMICA (stage 4b): texture and noise realizations FIRST to LAST.
#
#   scripts/fetch_sims.sh OUTDIR FIRST LAST
#   TEXTURE_ONLY=1 scripts/fetch_sims.sh OUTDIR FIRST LAST     (texture realizations alone: the noise stops at 299)
#
# One file at a time from the ESA archive, in the order texture i, noise i, texture i+1, ... Each file is fetched to
# NAME.part and kept only if it has the exact size every one of these files has (two header blocks and the table,
# 603,987,840 bytes; the archive sends no Content-Length to check against). Its SHA-256 is then added to
# OUTDIR/SOURCES.tsv. Re-running skips files already complete. Started as its own unit, so that it does not depend
# on the session that started it.
set -u
OUT=${1:?the folder for the files}
FIRST=${2:?the first realization}
LAST=${3:?the last realization}
SIZE=603987840
URL="https://pla.esac.esa.int/pla/aio/product-action?SIMULATED_MAP.FILE_ID="
mkdir -p "$OUT"
LIST="$OUT/SOURCES.tsv"
[ -f "$LIST" ] || printf "file\tbytes\tsha256\tsource\tfetched\n" > "$LIST"
say() { echo "$(date -Is) $*"; }

fetch() {
    local name=$1 out="$OUT/$1"
    if [ -f "$out" ] && [ "$(stat -c %s "$out")" = "$SIZE" ]; then
        grep -q "^$name	" "$LIST" || printf "%s\t%s\t%s\t%s\t%s\n" "$name" "$SIZE" "$(sha256sum "$out" | cut -d' ' -f1)" "$URL$name" "$(date -Is)" >> "$LIST"
        return 0
    fi
    for attempt in 1 2 3 4 5; do
        if curl -sS -L --fail --retry 3 --retry-delay 10 -m 3600 -o "$out.part" "$URL$name"; then
            local got; got=$(stat -c %s "$out.part")
            if [ "$got" = "$SIZE" ]; then
                mv "$out.part" "$out"
                printf "%s\t%s\t%s\t%s\t%s\n" "$name" "$SIZE" "$(sha256sum "$out" | cut -d' ' -f1)" "$URL$name" "$(date -Is)" >> "$LIST"
                say "done $name"
                return 0
            fi
            say "wrong size for $name: $got bytes (attempt $attempt)"
        else
            say "fetch failed for $name (attempt $attempt)"
        fi
        rm -f "$out.part"
        sleep $((30 * attempt))
    done
    say "GAVE UP on $name"
    return 1
}

# On a pod, keep at most AHEAD realizations fetched beyond those already brought down (in AHEAD_OF), so that files
# waiting to be brought down cannot fill the disk (stage 4b's second start filled 80 GB so).
AHEAD=${AHEAD:-0}
AHEAD_OF=${AHEAD_OF:-}
brought_down() { [ -f "$AHEAD_OF/cmb_$(printf "%05d" "$1")_w512s.npy" ] && [ -f "$AHEAD_OF/noise_$(printf "%05d" "$1")_w512s.npy" ]; }

say "fetch realizations $FIRST to $LAST into $OUT"
failed=0
for i in $(seq "$FIRST" "$LAST"); do
    if [ "$AHEAD" -gt 0 ] && [ -n "$AHEAD_OF" ]; then
        while [ $((i - AHEAD)) -ge "$FIRST" ] && ! brought_down $((i - AHEAD)); do sleep 10; done
    fi
    n=$(printf "%05d" "$i")
    fetch "dx12_v3_smica_cmb_mc_${n}_raw.fits" || failed=$((failed + 1))
    [ "${TEXTURE_ONLY:-0}" = 1 ] || fetch "dx12_v3_smica_noise_mc_${n}_raw.fits" || failed=$((failed + 1))
done
say "finished: $failed file(s) not fetched"
