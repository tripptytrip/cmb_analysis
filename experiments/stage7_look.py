"""A look after stage 7, outside the freeze (D19, on the owner's word): how close the real sky came to the frozen
bank's thresholds. It claims nothing, and changes nothing in D18.

    python -W error::RuntimeWarning -m experiments.stage7_look

For each member of the bank, and for the bank: the real sky's **reach**, its highest score over the threshold there,
over every searched cell and radius (a reach of 1 would have been a hit), with where and of which sign it is. Then where
those reaches lie among the 1,000 fresh empty skies of stage 6a's set C, whose reaches were kept
(`docs/data/stage6/run1/places.npz`): how many of them came closer.

The real sky is brought down exactly as stage 7 brought it down, its map and mask read only after their SHA-256 matched.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import harness, manifest, shapes
from experiments import stage0, stage4, stage6b, stage7
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "derived" / "working" / "stage7"
SET_C = ROOT / "docs" / "data" / "stage6" / "run1" / "places.npz"


def main():
    started, state = time.time(), manifest.tree_state()
    for name in (stage0.SMICA, stage0.MASK):
        if stage7.sha256_file(stage7.RAW / name) != stage7.recorded_sha(name):
            sys.exit(f"{name} is not the file recorded in data/SOURCES.tsv")
    M, names, searched, sigma = stage6b.setup(stage7.SPREADS)
    frozen = json.loads(stage7.FROZEN.read_text())
    levels = {m: np.array(frozen["frozen"]["thresholds"]["the bank"][m], dtype=np.float64) for m in names}
    keep_full = harness.full_mask(stage7.RAW / stage0.MASK)
    sky = harness.reduce_full(stage0.column(stage7.RAW / stage0.SMICA, "I_STOKES") * 1e6, keep_full, base.FINE)
    alm = base.waves_of(sky)
    with np.load(SET_C) as z:
        empty = z["reach"]                                       # (skies, the members then the bank)
    rows = {}
    for k, m in enumerate(names):
        zmap = M[m].maps(alm[stage4.tag_of(m)]) / sigma[m]
        reach = np.where(searched[m], np.abs(zmap) / levels[m][:, None], 0.0)
        size, cell = np.unravel_index(int(np.argmax(reach)), reach.shape)
        theta, phi = hp.pix2ang(M[m].nside, int(cell))
        rows[m] = {"reach": float(reach[size, cell]), "radius": shapes.RADII[int(size)], "score": float(zmap[size, cell]),
                   "galactic l, b (degrees)": [float(np.degrees(phi)), float(90 - np.degrees(theta))],
                   "empty skies coming closer, of 1,000": int(np.sum(empty[:, k] >= reach[size, cell]))}
        base.say(f"{m}: reach {rows[m]['reach']:.3f} at {rows[m]['radius']} degrees, score {rows[m]['score']:+.2f}, "
                 f"l, b {rows[m]['galactic l, b (degrees)'][0]:.1f}, {rows[m]['galactic l, b (degrees)'][1]:.1f}; "
                 f"{rows[m]['empty skies coming closer, of 1,000']} of 1,000 empty skies came closer")
    best = max(rows, key=lambda m: rows[m]["reach"])
    bank = {"reach": rows[best]["reach"], "member": best,
            "empty skies coming closer, of 1,000": int(np.sum(empty[:, len(names)] >= rows[best]["reach"])),
            "empty skies' median reach": float(np.median(empty[:, len(names)]))}
    base.say(f"the bank: reach {bank['reach']:.3f} ({best}); {bank['empty skies coming closer, of 1,000']} of 1,000 empty skies came closer")
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"what": "a look after stage 7, outside the freeze: how close the real sky came to the frozen thresholds; it claims nothing",
           "members": rows, "the bank": bank, "state": state, "seconds": round(time.time() - started, 1)}
    (OUT / "closeness.json").write_text(json.dumps(base.for_json(out), indent=1) + "\n")
    base.say("written:", OUT / "closeness.json")


if __name__ == "__main__":
    main()
