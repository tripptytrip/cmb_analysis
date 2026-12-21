"""Looks after S1 (D43). They make no sky, read nothing of the real sky and claim nothing.

    python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.s1_looks aminus [--smoke]

`aminus`: S1 found the generator's skies' mean A- a little below Planck's by H's F (D42). Every sky's A+ and A- at the
52 annuli by F from the H2 null (H's own skies each by F from the other 698), from the slopes S1 kept; each sky's mean
over the annuli; each set against H, and G-u against G-e sky by sky. Written to
docs/data/fresh-skies/s1/look-aminus.json (the small test, on five skies of each set at every 97th direction, to
data/derived/working/s1-smoke/look-aminus-smoke.json).
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time

import numpy as np
from scipy import stats

from cmb_analysis import hawking, manifest
from experiments import hawking2 as h2
from experiments import hawking_looks as looks
from experiments import s1

PI2_6 = np.pi ** 2 / 6


def compare(x, h):
    """Per-sky values x against h: the difference of their means, its combined standard error, the two's ratio, and
    the two-sided Mann-Whitney p."""
    d = float(x.mean() - h.mean())
    se = float(np.sqrt(x.var(ddof=1) / x.size + h.var(ddof=1) / h.size))
    return {"difference": d, "combined standard error": se, "in standard errors": d / se,
            "Mann-Whitney p": float(stats.mannwhitneyu(x, h, alternative="two-sided").pvalue)}


def paired(x, y):
    """x less y, sky by sky (the same skies): the mean difference, its standard error and their ratio."""
    d = x - y
    se = float(d.std(ddof=1) / np.sqrt(d.size))
    return {"mean difference": float(d.mean()), "standard error": se, "in standard errors": float(d.mean()) / se}


def summary(plus, minus, q95):
    marg = minus.max(axis=1)
    mp, mm = plus.mean(axis=1), minus.mean(axis=1)
    return {"skies": int(plus.shape[0]),
            "mean A+ and its standard error": [float(mp.mean()), float(mp.std(ddof=1) / np.sqrt(mp.size))],
            "mean A- and its standard error": [float(mm.mean()), float(mm.std(ddof=1) / np.sqrt(mm.size))],
            "a sky's mean A-: spread, median": [float(mm.std(ddof=1)), float(np.median(mm))],
            "marginalised A-: quantiles 0.5, 0.95, 0.99": np.quantile(marg, (0.5, 0.95, 0.99)).tolist(),
            "share of marginalised A- above H's 95% point": float(np.mean(marg > q95))}


def cmd_aminus(smoke):
    started, state = time.time(), manifest.tree_state()
    cfg = s1.settings(False)
    n_g, n_p, every = (5, 5, 97) if smoke else (200, 200, 1)
    seeds = range(cfg["seeds"][0], cfg["seeds"][0] + n_g)
    reals = range(cfg["realizations"][0], cfg["realizations"][0] + n_p)
    dirs_all = np.load(h2.settings(False)["out"] / "directions.npy")
    sel = np.arange(0, dirs_all.size, every)
    ge, gu = [], []
    for s in seeds:
        with np.load(cfg["out"] / "G" / f"{s}.npz") as z:
            ge.append(z["G-e slopes"][sel])
            gu.append(z["G-u slopes"][sel])
    ge, gu = np.stack(ge), np.stack(gu)
    pp = []
    for r in reals:
        with np.load(cfg["out"] / "P" / f"{r}.npz") as z:
            pp.append(z["P slopes"][sel])
    pp = np.stack(pp)
    s1.say(f"loaded {len(seeds)} of the generator's skies and {len(reals)} of Planck's at {sel.size} directions")
    _, null, stored = looks.the_null()
    null = np.ascontiguousarray(null[:, sel]) if smoke else null
    s1.say(f"the H2 null: {null.shape[0]} skies; judging")
    (h_plus, h_minus), outs = looks.judge(null, [ge, gu, pp])
    del null
    sets = {"H": (h_plus, h_minus), "G-e": outs[0], "G-u": outs[1], "P": outs[2]}
    q95 = float(np.quantile(h_minus.max(axis=1), 0.95))
    radii = hawking.scale_radians()
    result = {"what": "a look after S1 (D43): every sky's A+ and A- at the 52 annuli by F from the H2 null (H's own "
                      "skies each by F from the others), from the slopes S1 kept; each sky's mean over the annuli",
              "smoke": smoke, "directions": int(sel.size), "pi^2/6": PI2_6, "H's 95% point of the marginalised A-": q95,
              "H's A+ and A- equal the H2 null's stored ones": None if smoke else bool(
                  np.allclose(h_plus, stored["plus"]) and np.allclose(h_minus, stored["minus"])),
              "sets": {name: summary(p, m, q95) for name, (p, m) in sets.items()}}
    hm, hp_ = h_minus.mean(axis=1), h_plus.mean(axis=1)
    result["against H"] = {}
    for name in ("G-e", "G-u", "P"):
        p, m = sets[name]
        result["against H"][name] = {
            "a sky's mean A-": compare(m.mean(axis=1), hm),
            "a sky's mean A+": compare(p.mean(axis=1), hp_),
            "marginalised A-: Kolmogorov-Smirnov p": float(stats.ks_2samp(m.max(axis=1), h_minus.max(axis=1)).pvalue)}
    result["G-u against G-e, sky by sky"] = {
        "a sky's mean A-": paired(sets["G-u"][1].mean(axis=1), sets["G-e"][1].mean(axis=1)),
        "a sky's mean A+": paired(sets["G-u"][0].mean(axis=1), sets["G-e"][0].mean(axis=1))}
    by = []
    for s in range(h_minus.shape[1]):
        row = {"r1, eps (rad)": [round(float(radii[s][0]), 3), round(float(radii[s][1]), 3)]}
        for side, (gx, hx) in (("A-", (sets["G-e"][1][:, s], h_minus[:, s])), ("A+", (sets["G-e"][0][:, s], h_plus[:, s]))):
            c = compare(gx, hx)
            row[f"{side}: G-e, H"] = [float(gx.mean()), float(hx.mean())]
            row[f"{side}: G-e less H in standard errors"] = c["in standard errors"]
        by.append(row)
    result["G-e against H, annulus by annulus"] = by
    result.update({"state": state, "seconds": round(time.time() - started, 1)})
    path = (cfg["out"].parent / "s1-smoke" / "look-aminus-smoke.json") if smoke else (
        s1.ROOT / "docs" / "data" / "fresh-skies" / "s1" / "look-aminus.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=1) + "\n")
    for name, v in result["sets"].items():
        (ap, ap_se), (am, am_se) = v["mean A+ and its standard error"], v["mean A- and its standard error"]
        above = v["share of marginalised A- above H's 95% point"]
        s1.say(f"{name}: mean A+ {ap:.4f} +- {ap_se:.4f}, mean A- {am:.4f} +- {am_se:.4f}, above H's 95% point {above:.3f}")
    for name, v in result["against H"].items():
        c, z_plus = v["a sky's mean A-"], v["a sky's mean A+"]["in standard errors"]
        s1.say(f"{name} less H, mean A-: {c['difference']:+.4f} +- {c['combined standard error']:.4f} "
               f"({c['in standard errors']:+.2f} standard errors; Mann-Whitney p {c['Mann-Whitney p']:.3g}); "
               f"mean A+ {z_plus:+.2f} standard errors")
    big = [(r["r1, eps (rad)"], round(r["A-: G-e less H in standard errors"], 2)) for r in by if abs(r["A-: G-e less H in standard errors"]) > 3]
    s1.say(f"annuli where G-e's mean A- is more than 3 standard errors from H's: {big}")
    s1.say("written:", path)


if __name__ == "__main__":
    {"aminus": cmd_aminus}[sys.argv[1]]("--smoke" in sys.argv)
