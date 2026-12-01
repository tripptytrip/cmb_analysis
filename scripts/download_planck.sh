#!/usr/bin/env bash
# Download the Planck 2018 (PR3) products this project uses.
#
#   scripts/download_planck.sh [RAW_DIR]
#
# Big files come from the ESA Planck Legacy Archive (fast from Europe). The
# NASA/IRSA mirror serves the same files with a Content-Length, so each
# download is checked against the size IRSA reports. Re-running skips files
# that are already complete. A manifest with sizes and SHA-256 sums is
# written to RAW_DIR/../SOURCES.tsv.
set -u

RAW="${1:-$(cd "$(dirname "$0")/.." && pwd)/data/raw}"
mkdir -p "$RAW"
MANIFEST="$(dirname "$RAW")/SOURCES.tsv"

PLA="https://pla.esac.esa.int/pla/aio/product-action"
IRSA="https://irsa.ipac.caltech.edu/data/Planck/release_3"
LAMBDA="https://lambda.gsfc.nasa.gov/data/map/dr5"

# name | ESA query | IRSA path
FILES="
COM_PowerSpect_CMB-TT-full_R3.01.txt|COSMOLOGY.FILE_ID|ancillary-data/cosmoparams
COM_PowerSpect_CMB-TT-binned_R3.01.txt|COSMOLOGY.FILE_ID|ancillary-data/cosmoparams
COM_PowerSpect_CMB-TE-full_R3.01.txt|COSMOLOGY.FILE_ID|ancillary-data/cosmoparams
COM_PowerSpect_CMB-TE-binned_R3.02.txt|COSMOLOGY.FILE_ID|ancillary-data/cosmoparams
COM_PowerSpect_CMB-EE-full_R3.01.txt|COSMOLOGY.FILE_ID|ancillary-data/cosmoparams
COM_PowerSpect_CMB-EE-binned_R3.02.txt|COSMOLOGY.FILE_ID|ancillary-data/cosmoparams
COM_PowerSpect_CMB-low-ell-BB-full_R3.01.txt|COSMOLOGY.FILE_ID|ancillary-data/cosmoparams
COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt|COSMOLOGY.FILE_ID|ancillary-data/cosmoparams
COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum_R3.01.txt|COSMOLOGY.FILE_ID|ancillary-data/cosmoparams
COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits|MAP.MAP_ID|ancillary-data/masks
COM_Mask_CMB-common-Mask-Pol_2048_R3.00.fits|MAP.MAP_ID|ancillary-data/masks
COM_Mask_CMB-HM-Misspix-Mask-Int_2048_R3.00.fits|MAP.MAP_ID|ancillary-data/masks
COM_Mask_CMB-HM-Misspix-Mask-Pol_2048_R3.00.fits|MAP.MAP_ID|ancillary-data/masks
COM_CMB_IQU-smica_2048_R3.00_full.fits|MAP.MAP_ID|all-sky-maps/maps/component-maps/cmb
HFI_SkyMap_143_2048_R3.01_full.fits|MAP.MAP_ID|all-sky-maps/maps
HFI_SkyMap_353_2048_R3.01_full.fits|MAP.MAP_ID|all-sky-maps/maps
LFI_SkyMap_030_1024_R3.00_full.fits|MAP.MAP_ID|all-sky-maps/maps
HFI_SkyMap_857_2048_R3.01_full.fits|MAP.MAP_ID|all-sky-maps/maps
LFI_SkyMap_044_1024_R3.00_full.fits|MAP.MAP_ID|all-sky-maps/maps
LFI_SkyMap_070_1024_R3.00_full.fits|MAP.MAP_ID|all-sky-maps/maps
HFI_SkyMap_100_2048_R3.01_full.fits|MAP.MAP_ID|all-sky-maps/maps
HFI_SkyMap_217_2048_R3.01_full.fits|MAP.MAP_ID|all-sky-maps/maps
HFI_SkyMap_545_2048_R3.01_full.fits|MAP.MAP_ID|all-sky-maps/maps
COM_CMB_IQU-smica_2048_R3.00_hm1.fits|MAP.MAP_ID|all-sky-maps/maps/component-maps/cmb
COM_CMB_IQU-smica_2048_R3.00_hm2.fits|MAP.MAP_ID|all-sky-maps/maps/component-maps/cmb
COM_CMB_IQU-nilc_2048_R3.00_full.fits|MAP.MAP_ID|all-sky-maps/maps/component-maps/cmb
COM_CMB_IQU-sevem_2048_R3.01_full.fits|ESA|MAP.MAP_ID
COM_CMB_IQU-commander_2048_R3.00_full.fits|MAP.MAP_ID|all-sky-maps/maps/component-maps/cmb
LFI_RIMO_R3.31.fits|IRSA|ancillary-data
HFI_RIMO_BEAMS_R3.01.tar.gz|IRSA|ancillary-data
wmap_band_forered_imap_r9_9yr_Q_v5.fits|LAMBDA|skymaps/9yr/forered
wmap_band_forered_imap_r9_9yr_V_v5.fits|LAMBDA|skymaps/9yr/forered
wmap_band_forered_imap_r9_9yr_W_v5.fits|LAMBDA|skymaps/9yr/forered
wmap_ilc_9yr_v5.fits|LAMBDA|dfp/ilc
wmap_temperature_kq85_analysis_mask_r9_9yr_v5.fits|LAMBDA|ancillary/masks
wmap_ampl_bl_V1_9yr_v5.txt|LAMBDA|ancillary/beams
wmap_ampl_bl_V2_9yr_v5.txt|LAMBDA|ancillary/beams
wmap_ampl_bl_W1_9yr_v5.txt|LAMBDA|ancillary/beams
wmap_ampl_bl_W2_9yr_v5.txt|LAMBDA|ancillary/beams
wmap_ampl_bl_W3_9yr_v5.txt|LAMBDA|ancillary/beams
wmap_ampl_bl_W4_9yr_v5.txt|LAMBDA|ancillary/beams
"
# Stage 6b's maps (D13): the other three cleaned maps; Planck's beam files; WMAP's nine-year maps, mask and beams,
# which only NASA's LAMBDA serves. SEVEM is taken as the ESA archive serves it now (R3.01; NASA's mirror has R3.00
# only), so its size cannot be checked against NASA's and it is fetched again on every run.

fetch_one() {
  local name="$1" query="$2" path="$3"
  local out="$RAW/$name" irsa_url="$IRSA/$path/$name" pla_url="$PLA?$query=$name"
  case "$query" in
    LAMBDA) irsa_url="$LAMBDA/$path/$name"; pla_url="" ;;    # one source, which reports sizes
    IRSA) pla_url="" ;;
    ESA) pla_url="$PLA?$path=$name"; irsa_url="" ;;           # one source, which does not
  esac
  local want
  want=0
  [ -n "$irsa_url" ] && want=$(curl -sSI -m 60 -L "$irsa_url" | tr -d '\r' | awk 'tolower($1)=="content-length:"{l=$2} END{print l+0}')
  if [ -f "$out" ] && [ "$want" -gt 0 ] && [ "$(stat -c %s "$out")" = "$want" ]; then
    echo "have   $name"; return 0
  fi
  local src ok=1
  local srcs=()
  [ -n "$pla_url" ] && srcs+=("$pla_url")
  [ -n "$irsa_url" ] && srcs+=("$irsa_url")
  for src in "${srcs[@]}"; do
    echo "start  $name  <-  ${src%%\?*}"
    if curl -sS -L --fail --retry 3 --retry-delay 5 -m 7200 -o "$out.part" "$src"; then
      local got; got=$(stat -c %s "$out.part")
      if [ "$want" -gt 0 ] && [ "$got" != "$want" ]; then
        echo "SIZE MISMATCH $name: got $got, expected $want"; rm -f "$out.part"; continue
      fi
      mv "$out.part" "$out"; echo "done   $name  ($got bytes)"; ok=0; break
    fi
    rm -f "$out.part"
  done
  [ "$ok" = 0 ] || echo "FAILED $name"
  return "$ok"
}
export -f fetch_one
export RAW PLA IRSA LAMBDA

echo "$FILES" | grep -v '^$' | tr '|' ' ' | xargs -P 2 -L 1 bash -c 'fetch_one "$0" "$1" "$2"'

# Manifest: what we have, where it came from, and a checksum.
{
  printf "file\tbytes\tsha256\tsource\n"
  echo "$FILES" | grep -v '^$' | while IFS='|' read -r name query path; do
    f="$RAW/$name"
    if [ -f "$f" ]; then
      src="$IRSA/$path/$name"
      case "$query" in LAMBDA) src="$LAMBDA/$path/$name" ;; ESA) src="$PLA?$path=$name" ;; esac
      printf "%s\t%s\t%s\t%s\n" "$name" "$(stat -c %s "$f")" "$(sha256sum "$f" | cut -d' ' -f1)" "$src"
    else
      printf "%s\tMISSING\t-\t%s\n" "$name" "$IRSA/$path/$name"
    fi
  done
} > "$MANIFEST"
echo "manifest: $MANIFEST"
grep -c MISSING "$MANIFEST" | sed 's/^/missing files: /'
