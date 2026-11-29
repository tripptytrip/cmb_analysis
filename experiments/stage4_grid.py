"""Stage 4a: would a grid twice as fine repay itself for the sharp disk's filter? (docs/prereg/stage4a-look.md §8)

    python -W error::RuntimeWarning -m experiments.stage4_grid

The look's rule: if the best pixel of the grid keeps over two points less of the oracle's answer at the fine reading
than at the low one, a grid twice as fine is tried. For the sharp disk it keeps 93% against 97%. This is the trial,
made small and on building seeds. It claims nothing.

A finer grid does two things to a searching filter. It catches more of a pattern's peak, which lowers the strength
the pattern needs. It also catches more of every chance peak of an empty sky, which raises the threshold. Both are
measured here for the sharp disk's matched filter, read to multipole 1024 from the finer map not cut, on the grid
the look used (Nside 512) and on one twice as fine (Nside 1024):

- **the pattern's side:** over places and radii, how much of the oracle's answer the best pixel keeps on each grid;
- **the empty sky's side:** sky by sky, the highest score among cells in the clear on the finer grid over the same
  on the coarser. The scores are in units of the filter's spread on a whole sky, which is the same for both grids,
  and only cells well clear of the mask are used, where the true spread is close to it.

**The criterion, set before the trial was run:** the finer grid is taken for the sharp disk's filter if it lowers
the strength a pattern needs by more than 5%. Less than that would not repay four times the memory and twice the
time.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import time

import numpy as np
import healpy as hp

from cmb_analysis import floor, harness, methods, shapes
from experiments import stage4 as s4

SOURCE, TOP = "w512s", 1024
GRIDS = (512, 1024)
SKIES = (3_001, 3_120)                               # building seeds no look has used
PLACES_SEED, PLACES = 21, 40
WORTH = 0.05


def main():
    started = time.time()
    searches = {grid: methods.matched("disk", harness.Setting(SOURCE, TOP, grid)) for grid in GRIDS}
    clear = {grid: harness.answers(searches[grid]) >= s4.CLEAR for grid in GRIDS}             # (11, pixels)
    spread = np.array([floor.one_sigma("disk", radius, SOURCE, TOP) for radius in shapes.RADII])
    radii = list(shapes.RADII)

    # ---- the pattern's side
    vec, _ = harness.places(PLACES_SEED, PLACES)
    oracle = harness.Oracle(harness.Setting(SOURCE, TOP, GRIDS[0]), vec)
    kept = {grid: np.full((PLACES, len(radii)), np.nan) for grid in GRIDS}
    for j in range(PLACES):
        for i, radius in enumerate(radii):
            alm = harness.map_waves(harness.pattern_map("disk", radius, vec[j], SOURCE, False), searches[GRIDS[0]].setting)
            answer = oracle.response(alm, j, harness.PAIRS.index(("disk", radius)))
            if answer < s4.NOT_HIDDEN:
                continue
            for grid in GRIDS:
                which, pix = harness.match_cells(grid, vec[j], float(radius), searches[grid].sizes)
                here = pix[which == i]
                kept[grid][j, i] = float(searches[grid].one(alm, i)[here].max()) / answer
        if (j + 1) % 10 == 0:
            s4.say(f"patterns: {j + 1} of {PLACES} places")
    kept_median = {grid: [float(np.nanmedian(kept[grid][:, i])) for i in range(len(radii))] for grid in GRIDS}

    # ---- the empty sky's side
    seeds = list(range(SKIES[0], SKIES[1] + 1))
    tops = {grid: np.full((len(seeds), len(radii)), np.nan) for grid in GRIDS}
    judged = [i for i in range(len(radii)) if all(clear[grid][i].any() for grid in GRIDS)]   # at the largest radii no cell is clear
    for n, seed in enumerate(seeds):
        alm = harness.map_waves(harness.sky_map(seed, SOURCE, whole=False), searches[GRIDS[0]].setting)
        for grid in GRIDS:
            for i in judged:
                tops[grid][n, i] = np.abs(searches[grid].one(alm, i)[clear[grid][i]]).max() / spread[i]
        if (n + 1) % 30 == 0:
            s4.say(f"skies: {n + 1} of {len(seeds)}")
    ratio = tops[GRIDS[1]] / tops[GRIDS[0]]                                                    # (skies, radii)
    none = lambda x: None if not np.isfinite(x) else float(x)
    rise = [none(np.mean(ratio[:, i])) for i in range(len(radii))]
    rise_error = [none(np.std(ratio[:, i], ddof=1) / np.sqrt(len(seeds))) for i in range(len(radii))]

    # the strength a pattern needs, on the finer grid over the coarser: its peak better caught, against a higher threshold
    gain = [None if rise[i] is None else kept_median[GRIDS[0]][i] / kept_median[GRIDS[1]][i] * rise[i] for i in range(len(radii))]
    middle = float(np.median([g for g in gain if g is not None]))
    result = {"what": "would a grid twice as fine repay itself for the sharp disk's filter? building seeds; it claims nothing",
              "source": SOURCE, "top": TOP, "grids": list(GRIDS), "skies": list(SKIES), "places": PLACES, "places_seed": PLACES_SEED,
              "radii": radii, "best_pixel_keeps": {str(g): kept_median[g] for g in GRIDS},
              "highest_score_finer_over_coarser": rise, "its_error": rise_error,
              "highest_score_mean": {str(g): [none(tops[g][:, i].mean()) for i in range(len(radii))] for g in GRIDS},
              "strength_needed_finer_over_coarser": gain, "its_median": middle, "worth_taking_if_under": 1 - WORTH,
              "taken": bool(middle < 1 - WORTH), "seconds": round(time.time() - started, 1)}
    s4.OUT.mkdir(parents=True, exist_ok=True)
    (s4.OUT / "grid_trial.json").write_text(json.dumps(result, indent=1) + "\n")
    print("radius                     " + " ".join("%6d" % r for r in radii))
    for grid in GRIDS:
        print("best pixel keeps, Nside %-4d" % grid + " ".join("%6.3f" % x for x in kept_median[grid]))
    show = lambda v: " ".join("     -" if x is None else "%6.3f" % x for x in v)
    print("highest score, finer/coarser " + show(rise))
    print("strength needed, finer/coarser" + show(gain))
    print("median %.3f; the finer grid is %s (taken if under %.2f)" % (middle, "taken" if result["taken"] else "not taken", 1 - WORTH))


if __name__ == "__main__":
    main()
