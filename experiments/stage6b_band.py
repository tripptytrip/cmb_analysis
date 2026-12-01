"""Stage 6b, the band check: a look on building seeds (docs/prereg/stage6b.md, section 6). It claims nothing.

    python -W error::RuntimeWarning -m experiments.stage6b_band look

The band check asks whether a candidate shows in coarse, medium and fine detail in the proportions its shape
predicts. The argument (D13, the plan's section 6): for a candidate the bank found, a chance fluctuation of the CMB
splits among the bands as a true pattern does, so the check cannot tell them apart. This look tests it, for two
members of the bank: the sharp disk read to 1024 and the bump read to 256.

Each member is split into three bands holding a third of its pattern's information each (`methods.matched_band`, as
in stage 3). A band's **strength** at a cell is its output over its output for a pattern of strength 1 there; the
three strengths of a true pattern agree, up to the sky. How far apart they lie is measured by the spread of the three
strengths about their mean weighted by the inverse of their variances (from empty skies), in those variances: a
number that is small when they agree.

- (a) 100 patterns of the member's shape, at random radii and random places not hidden, at their half-found strength
  (stage 6a), planted in skies of ours: at the pattern's own cell and radius.
- (b) 100 empty skies of ours: at the cell and radius where the member's score is highest, as a false alarm's would be.

If the argument holds, (a) and (b) are spread alike. Skies are made the short way; seeds 6,401 to 6,700, places 6,303.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import harness, manifest, methods, rng, shapes
from experiments import stage0, stage4, stage6b
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "derived" / "working" / "stage6" / "checks"
FROZEN = ROOT / "docs" / "data" / "stage6" / "run1" / "result.json"
MEMBERS = {"M4 disk fine": ("disk", "fine"), "M4 bump low": ("bump", "low")}
SPREAD_SEEDS, PLANT_SEEDS, EMPTY_SEEDS, PLACES_SEED = (6_401, 6_500), (6_501, 6_600), (6_601, 6_700), 6_303
say = base.say


def cmd_look():
    started, state = time.time(), manifest.tree_state()
    M, names, searched, sigma = stage6b.setup(ROOT / "data" / "derived" / "working" / "pod" / "s6a-run" / "A.npz")
    S = stage4.SET
    frozen = json.loads(FROZEN.read_text())
    half = frozen["half_found_uK"][base.BANK]
    kinds = [tuple(k) for k in frozen["kinds"]]
    bands = {name: [methods.matched_band(shape, b, S[tag]) for b in range(3)] for name, (shape, tag) in MEMBERS.items()}

    # the bands' spreads, cell by cell, from empty skies
    sq = {name: [np.zeros((len(shapes.RADII), hp.nside2npix(band.nside))) for band in bands[name]] for name in MEMBERS}
    seeds = range(SPREAD_SEEDS[0], SPREAD_SEEDS[1] + 1)
    for seed in seeds:
        alm = base.waves_of(base.short_way(seed))
        for name, (_, tag) in MEMBERS.items():
            for b, band in enumerate(bands[name]):
                sq[name][b] += band.maps(alm[tag]) ** 2
    spread = {name: [np.sqrt(x / len(seeds)) for x in sq[name]] for name in MEMBERS}
    say("the bands' spreads: done")

    def strengths(name, alm_sky, cell, size, centre):
        shape, tag = MEMBERS[name]
        unit = base.waves_of(harness.pattern_map(shape, shapes.RADII[size], centre, base.FINE, False))[tag]
        out = []
        for b, band in enumerate(bands[name]):
            response = band.one(unit, size)[cell]
            out.append((band.one(alm_sky[tag], size)[cell] / response, spread[name][b][size, cell] / abs(response)))
        a, s = np.array(out).T
        w = 1.0 / s ** 2
        mean = np.sum(w * a) / np.sum(w)
        return float(np.sum(w * (a - mean) ** 2)), a.tolist()

    gen = rng.stream(PLACES_SEED, "checks")
    keep_full = harness.full_mask(base.RAW / stage0.MASK)
    clear = [stage6b.clear_share(keep_full, radius) for radius in shapes.RADII]
    result = {}
    for name, (shape, tag) in MEMBERS.items():
        nside = M[name].nside
        planted, empty = [], []
        for seed in range(PLANT_SEEDS[0], PLANT_SEEDS[1] + 1):
            while True:                                           # a random radius and a place not hidden
                size = int(gen.integers(len(shapes.RADII)))
                v = gen.normal(size=3)
                v /= np.linalg.norm(v)
                cell = hp.vec2pix(nside, *v)
                if clear[size][hp.vec2pix(256, *v)] >= stage6b.CLEAR and searched[name][size, cell]:
                    break
            centre = np.array(hp.pix2vec(nside, cell))
            strength = half[kinds.index((shape, shapes.RADII[size]))] * (1.0 if gen.random() < 0.5 else -1.0)
            sky = base.short_way(seed) + strength * harness.pattern_map(shape, shapes.RADII[size], centre, base.FINE, False)
            chi, a = strengths(name, base.waves_of(sky), cell, size, centre)
            planted.append({"radius": shapes.RADII[size], "spread of the bands": chi, "strengths": a, "planted": strength})
        say(f"{name}: planted done")
        for seed in range(EMPTY_SEEDS[0], EMPTY_SEEDS[1] + 1):
            alm = base.waves_of(base.short_way(seed))
            z = np.where(searched[name], np.abs(M[name].maps(alm[tag])) / sigma[name], 0.0)
            size, cell = np.unravel_index(int(np.argmax(z)), z.shape)
            centre = np.array(hp.pix2vec(nside, int(cell)))
            chi, a = strengths(name, alm, int(cell), int(size), centre)
            empty.append({"radius": shapes.RADII[int(size)], "score": float(z[size, cell]), "spread of the bands": chi, "strengths": a})
        say(f"{name}: empty skies done")
        p = np.array([x["spread of the bands"] for x in planted])
        e = np.array([x["spread of the bands"] for x in empty])
        cut = float(np.quantile(p, 0.99, method="inverted_cdf"))
        result[name] = {"planted, median": float(np.median(p)), "empty skies' best, median": float(np.median(e)),
                        "planted, 99% within": cut, "empty skies' best beyond it": float(np.mean(e > cut)),
                        "planted": planted, "empty": empty}
        say(f"{name}: planted median {np.median(p):.2f}, empty median {np.median(e):.2f}, empty beyond planted's 99% {np.mean(e > cut):.2f}")
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"what": "stage 6b, the band check: a look on building seeds; it claims nothing", "members": list(MEMBERS),
           "seeds": {"spreads": SPREAD_SEEDS, "planted": PLANT_SEEDS, "empty": EMPTY_SEEDS, "places": PLACES_SEED},
           "result": result, "state": state, "seconds": round(time.time() - started, 1)}
    (OUT / "band-look.json").write_text(json.dumps(base.for_json(out), indent=1) + "\n")
    say("written:", OUT / "band-look.json")


if __name__ == "__main__":
    if (sys.argv[1] if len(sys.argv) > 1 else "") == "look":
        cmd_look()
    else:
        sys.exit(__doc__)
