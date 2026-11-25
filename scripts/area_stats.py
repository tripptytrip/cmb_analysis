#!/usr/bin/env python
"""Full-resolution numbers for round areas of sky, straight from the Planck files.

    python -I scripts/area_stats.py RAW_DIR NAME:L:B:RADIUS [NAME:L:B:RADIUS ...]
    python -I scripts/area_stats.py RAW_DIR --json AREAS.json

L, B and RADIUS are Galactic longitude, latitude and radius in degrees. AREAS.json is a
list of {"name", "l", "b", "r"} (an "id" is passed through), as the explorer page saves
them. Prints one JSON object per area: the pixels inside it at Nside 2048, how many
survive the common mask, the cleaned temperature's average and spread over those, and the
noise per pixel from the half-mission difference. Reads only the rows it needs.
"""
import json
import sys
from pathlib import Path

import numpy as np
import healpy as hp
from astropy.io import fits

SMICA = "COM_CMB_IQU-smica_2048_R3.00_full.fits"
HM = ("COM_CMB_IQU-smica_2048_R3.00_hm1.fits", "COM_CMB_IQU-smica_2048_R3.00_hm2.fits")
MASK = "COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits"
MISS = "COM_Mask_CMB-HM-Misspix-Mask-Int_2048_R3.00.fits"


def column(path, name):
    """One column of a map file, opened so that only the rows asked for are read from disk."""
    hdul = fits.open(path, memmap=True)
    return hdul, hdul[1].data[name]


def main():
    raw = Path(sys.argv[1])
    if sys.argv[2] == "--json":
        areas = json.loads(Path(sys.argv[3]).read_text())
    else:
        areas = []
        for spec in sys.argv[2:]:
            name, l, b, r = spec.rsplit(":", 3)
            areas.append({"name": name, "l": float(l), "b": float(b), "r": float(r)})

    opened = []
    def col(fname, name):
        h, c = column(raw / fname, name)
        opened.append(h)
        return c
    temp, mask, miss = col(SMICA, "I_STOKES"), col(MASK, "TMASK"), col(MISS, "TMASK")
    hm1, hm2 = col(HM[0], "I_STOKES"), col(HM[1], "I_STOKES")

    for a in areas:
        rows = hp.query_disc(2048, hp.ang2vec(a["l"], a["b"], lonlat=True), np.radians(a["r"]), nest=True)
        rows.sort()
        keep = np.asarray(mask[rows]) > 0.5
        t = np.asarray(temp[rows], dtype=np.float64)[keep] * 1e6
        both = keep & (np.asarray(miss[rows]) > 0.5)
        hd = (np.asarray(hm1[rows], dtype=np.float64) - np.asarray(hm2[rows], dtype=np.float64))[both] * 0.5e6
        out = {"id": a.get("id"), "name": a["name"], "l": a["l"], "b": a["b"], "r": a["r"],
               "n_total": int(rows.size), "n_unmasked": int(keep.sum())}
        if t.size:
            out.update(mean_uK=round(float(t.mean()), 3), std_uK=round(float(t.std()), 3),
                       min_uK=round(float(t.min()), 2), max_uK=round(float(t.max()), 2))
        if hd.size:
            out["noise_uK"] = round(float(hd.std()), 3)
        print(json.dumps(out))
    for h in opened:
        h.close()


if __name__ == "__main__":
    main()
