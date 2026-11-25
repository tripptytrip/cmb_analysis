"""The statistics that compare a sky with the empty skies, and the judge (docs/prereg/stage0.md §5 and §7).

One function turns a masked base map into 28 numbers. The real sky and every simulated sky go through it alike.
"""
import numpy as np
import healpy as hp

from . import inputs, working

BANDS = [(2, 4), (5, 9), (10, 19), (20, 39), (40, 79), (80, 149), (150, 249), (250, 399)]
NAMES = [f"band {a}-{b}" for a, b in BANDS] + [f"{kind} {pair}" for pair in working.PAIRS
                                               for kind in ("spread", "skewness", "kurtosis", "edge")]
MIN_GROUP = 50            # an edge statistic needs at least this many pixels on each side
OUTSIDE = 14              # fewer simulated values than this beyond the real one, on either side, is "outside"


def moments(x):
    d = x - x.mean()
    s = np.sqrt(np.mean(d * d))
    return s, np.mean(d ** 3) / s ** 3, np.mean(d ** 4) / s ** 4 - 3.0


def statistics(base_map):
    """The 28 numbers of §5 for one masked base map. A statistic that cannot be tested is NaN."""
    masks = inputs.masks()
    nside, _ = working.PAIRS["base"]
    lmax = working.lmax_of(nside)
    alm = working.waves(base_map, lmax)
    cl = hp.alm2cl(alm)
    weight = 2.0 * np.arange(lmax + 1) + 1.0
    out = [float(np.sum(weight[a:b + 1] * cl[a:b + 1]) / np.sum(weight[a:b + 1])) for a, b in BANDS]
    for name, (ns, _) in working.PAIRS.items():
        m = masks[name]
        if name == "base":
            x_map = base_map
        else:
            x_map = working.masked(working.rebuild(alm, lmax, working.base_to_coarse_factor(name), ns), m["keep"])
        x = x_map[m["keep"]]
        near, far = x_map[m["keep"] & m["edge"]], x_map[m["keep"] & ~m["edge"]]
        edge = near.std() / far.std() if min(near.size, far.size) >= MIN_GROUP else np.nan
        out.extend([*moments(x), float(edge)])
    return np.array(out)


def judge(real, sims):
    """Place each real statistic among the simulated ones and apply the pass rule (without the noise rule)."""
    rows, outside, beyond = [], 0, 0
    for k, name in enumerate(NAMES):
        col = sims[:, k]
        if not np.isfinite(real[k]) or not np.all(np.isfinite(col)):
            rows.append({"name": name, "real": None, "verdict": "not tested"})
            continue
        below, above = int(np.sum(col < real[k])), int(np.sum(col > real[k]))
        verdict = "beyond all" if min(below, above) == 0 else "outside" if min(below, above) < OUTSIDE else "inside"
        outside += verdict == "outside"
        beyond += verdict == "beyond all"
        rows.append({"name": name, "real": float(real[k]), "sim_mean": float(col.mean()), "sim_sd": float(col.std()),
                     "below": below, "above": above, "verdict": verdict})
    return {"rows": rows, "outside": int(outside), "beyond_all": int(beyond), "passes": bool(beyond == 0 and outside <= 1)}
