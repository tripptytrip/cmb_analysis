"""A second look after stage 7, outside the freeze (D21, on the owner's word): the real sky's scores radius by radius.
It claims nothing, and changes nothing in D18.

    python -W error::RuntimeWarning -m experiments.stage7_look2

For each member of the bank and each radius:
(a) the real sky's highest score (in size) over the searched cells, placed among the highest of stage 6a's 1,000
    empty skies at that member and radius (`tops`, docs/data/stage6/run1/places.npz);
(b) the root mean square of the real sky's scores over the searched cells, against the same for 20 empty skies of ours
    made the long way (building seeds 6,901 to 6,920): the frozen spreads make it 1 on average, and the 20 show how
    much it varies from sky to sky.

The real sky is brought down exactly as stage 7 brought it down, after the same checks of its map and mask.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import numpy as np

from cmb_analysis import harness, manifest, shapes
from experiments import stage0, stage4, stage6b, stage7
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "derived" / "working" / "stage7"
SET_C = ROOT / "docs" / "data" / "stage6" / "run1" / "places.npz"
EMPTY = (6_901, 6_920)


def per_radius(alm, M, names, sigma, searched):
    """For each member: the highest score in size and the root mean square, radius by radius."""
    top, rms = {}, {}
    for m in names:
        z = M[m].maps(alm[stage4.tag_of(m)]) / sigma[m]
        top[m] = [float(np.abs(z[i][searched[m][i]]).max()) for i in range(len(shapes.RADII))]
        rms[m] = [float(np.sqrt(np.mean(z[i][searched[m][i]] ** 2))) for i in range(len(shapes.RADII))]
    return top, rms


def main():
    started, state = time.time(), manifest.tree_state()
    for name in (stage0.SMICA, stage0.MASK):
        if stage7.sha256_file(stage7.RAW / name) != stage7.recorded_sha(name):
            sys.exit(f"{name} is not the file recorded in data/SOURCES.tsv")
    M, names, searched, sigma = stage6b.setup(stage7.SPREADS)
    keep_full = harness.full_mask(stage7.RAW / stage0.MASK)
    base.W["keep_full"] = keep_full                                 # what base.long_way reads
    sky = harness.reduce_full(stage0.column(stage7.RAW / stage0.SMICA, "I_STOKES") * 1e6, keep_full, base.FINE)
    top, rms = per_radius(base.waves_of(sky), M, names, sigma, searched)
    with np.load(SET_C) as z:
        tops = z["tops"]                                            # (skies, members, radii)
    empty_rms = {m: [] for m in names}
    for seed in range(EMPTY[0], EMPTY[1] + 1):
        _, r = per_radius(base.waves_of(base.long_way(seed)), M, names, sigma, searched)
        for m in names:
            empty_rms[m].append(r[m])
    base.say("the empty skies' scores: done")
    rows = {}
    for k, m in enumerate(names):
        e = np.array(empty_rms[m])                                  # (20, radii)
        rows[m] = [{"radius": radius, "real highest": top[m][i],
                    "empty skies higher, of 1,000": int(np.sum(tops[:, k, i] >= top[m][i])),
                    "empty highest: median": float(np.median(tops[:, k, i])),
                    "real root mean square": rms[m][i],
                    "empty root mean square: mean, spread over 20": [float(e[:, i].mean()), float(e[:, i].std(ddof=1))]}
                   for i, radius in enumerate(shapes.RADII)]
        for row in rows[m]:
            base.say(f"{m:16s} {row['radius']:>2} deg: highest {row['real highest']:.2f} ({row['empty skies higher, of 1,000']:4d} of 1,000 "
                     f"higher, median {row['empty highest: median']:.2f}); rms {row['real root mean square']:.3f} against "
                     f"{row['empty root mean square: mean, spread over 20'][0]:.3f} +- {row['empty root mean square: mean, spread over 20'][1]:.3f}")
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"what": "a second look after stage 7, outside the freeze: the real sky's scores radius by radius; it claims nothing",
           "empty skies for the root mean square": EMPTY, "members": rows, "state": state, "seconds": round(time.time() - started, 1)}
    (OUT / "radius.json").write_text(json.dumps(base.for_json(out), indent=1) + "\n")
    base.say("written:", OUT / "radius.json")


if __name__ == "__main__":
    main()
