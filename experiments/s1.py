"""S1: are the generator's skies like Planck's? (docs/prereg/s1.md; D42). Reads nothing of the real sky.

    python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.s1 make [--smoke]      G-u and G-e
    python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.s1 planck [--smoke]    P, as files arrive
    python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.s1 judge [--smoke]     the predictions

Each sky's numbers are kept one file per seed or realization, so a run that stops goes on where it stopped:
the pseudo-spectrum's six band powers, the spread, skewness and excess kurtosis at three blurs, the Hawking slopes at
H2's directions, and (for G-u and P) the noise's square smoothed with a 2° Gaussian at Nside 256.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import hawking, lensed, manifest, skies
from experiments import hawking2 as h2
from experiments import hawking_looks as looks
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
BANDS = ((30, 99), (100, 299), (300, 599), (600, 999), (1000, 1499), (1500, 1999))
BLURS = (None, 30.0, 60.0)                          # arcmin; None: the map as it is
LMAX_SPECTRUM, LMAX_BLUR = 1999, 1200
NOISE_DEG, NOISE_NSIDE, NOISE_LMAX = 2.0, 256, 600
BARS = {"P1 tolerance": 0.02, "P2 spread tolerance": 0.02, "standard errors": 3.3, "P3 mean A": (1.60, 1.69),
        "P3 share above H's 95%": (0.01, 0.10), "P4 correlation": 0.9, "P4 ratio": (0.9, 1.1)}


def settings(smoke):
    if smoke:
        return {"seeds": (1, 2), "realizations": (0, 1), "directions every": 97,
                "out": ROOT / "data" / "derived" / "working" / "s1-smoke"}
    return {"seeds": (86_001, 86_200), "realizations": (0, 199), "directions every": 1,
            "out": ROOT / "data" / "derived" / "working" / "s1"}


say = h2.say


def statistics(m, keep):
    """The six band powers of the masked map's pseudo-spectrum, and the spread, skewness and excess kurtosis of the
    kept pixels at each blur (blurred over the whole sky before masking)."""
    cl = hp.alm2cl(hp.map2alm(np.where(keep, m, 0.0), lmax=LMAX_SPECTRUM, iter=0))
    ell = np.arange(cl.size)
    bands = [float(np.sum((2 * ell[a:b + 1] + 1) * cl[a:b + 1]) / np.sum(2 * ell[a:b + 1] + 1)) for a, b in BANDS]
    full = hp.map2alm(m, lmax=LMAX_BLUR, iter=0)
    moments = []
    for blur in BLURS:
        x = m if blur is None else hp.alm2map(hp.almxfl(full, hp.gauss_beam(np.radians(blur / 60.0), lmax=LMAX_BLUR)), skies.FULL_NSIDE, lmax=LMAX_BLUR)
        v = x[keep]
        c = v - v.mean()
        sd = np.sqrt(np.mean(c * c))
        moments.append([float(sd), float(np.mean(c ** 3) / sd ** 3), float(np.mean(c ** 4) / sd ** 4 - 3.0)])
    return np.array(bands), np.array(moments)


def noise_square(n):
    """The noise's square, smoothed with a 2° Gaussian, at Nside 256."""
    return hp.alm2map(hp.almxfl(hp.map2alm(n * n, lmax=NOISE_LMAX, iter=0), hp.gauss_beam(np.radians(NOISE_DEG), lmax=NOISE_LMAX)),
                      NOISE_NSIDE, lmax=NOISE_LMAX)


def save(path, **arrays):
    tmp = path.with_name(path.stem + ".tmp.npz")
    np.savez(tmp, **arrays)
    tmp.rename(path)


def cmd_make(smoke):
    cfg = settings(smoke)
    out = cfg["out"] / "G"
    out.mkdir(parents=True, exist_ok=True)
    keep = h2.common_mask()
    dirs = np.load(h2.settings(False)["out"] / "directions.npy")[:: cfg["directions every"]]
    (cfg["out"] / "make-state.json").write_text(json.dumps({"state": manifest.tree_state()}) + "\n")
    window = skies.full_window(lensed.LMAX_OUT)
    todo = [s for s in range(cfg["seeds"][0], cfg["seeds"][1] + 1) if not (out / f"{s}.npz").exists()]
    say(f"{len(todo)} seeds to make")
    for seed in todo:
        t0 = time.time()
        sky = hp.alm2map(hp.almxfl(lensed.lensed_waves(seed, "ffp10"), window), lensed.NSIDE, lmax=lensed.LMAX_OUT)
        even = lensed.noise_map(seed, "even")
        uneven = even * lensed.unevenness_full()
        maps = {"G-u": h2.without_dipole(sky + uneven, keep), "G-e": h2.without_dipole(sky + even, keep)}
        del sky, even
        arrays = {"noise square": noise_square(uneven)}
        del uneven
        for name, m in maps.items():
            bands, moments = statistics(m, keep)
            arrays[f"{name} bands"], arrays[f"{name} moments"] = bands, moments
        a, _ = hawking.slopes(hawking.ring_sums(np.stack([maps["G-u"], maps["G-e"]], axis=1), keep, dirs, chunk=256), least_kept=h2.ANNULUS_KEPT)
        arrays["G-u slopes"], arrays["G-e slopes"] = a[:, :, 0].astype(np.float32), a[:, :, 1].astype(np.float32)
        save(out / f"{seed}.npz", **arrays)
        say(f"seed {seed}: {time.time() - t0:.0f} s")
    say("make: done")


def cmd_planck(smoke):
    cfg = settings(smoke)
    out = cfg["out"] / "P"
    out.mkdir(parents=True, exist_ok=True)
    keep = h2.common_mask()
    dirs = np.load(h2.settings(False)["out"] / "directions.npy")[:: cfg["directions every"]]
    (cfg["out"] / "planck-state.json").write_text(json.dumps({"state": manifest.tree_state()}) + "\n")
    todo = [r for r in range(cfg["realizations"][0], cfg["realizations"][1] + 1) if not (out / f"{r}.npz").exists()]
    say(f"{len(todo)} realizations to measure")
    for r in todo:
        files = [h2.SIMS / base.sim_name(k, r) for k in ("cmb", "noise")]
        h2.wait_for(files, 24.0)
        t0 = time.time()
        texture, noise = (base.read_sim(f) for f in files)
        m = h2.without_dipole(texture + noise, keep)
        del texture
        arrays = {"noise square": noise_square(noise)}
        del noise
        arrays["P bands"], arrays["P moments"] = statistics(m, keep)
        a, _ = hawking.slopes(hawking.ring_sums(m, keep, dirs, chunk=256), least_kept=h2.ANNULUS_KEPT)
        arrays["P slopes"] = a[:, :, 0].astype(np.float32)
        save(out / f"{r}.npz", **arrays)
        say(f"realization {r}: {time.time() - t0:.0f} s")
    say("planck: done")


def mean_se(x):
    x = np.asarray(x, dtype=np.float64)
    return x.mean(axis=0), x.std(axis=0, ddof=1) / np.sqrt(x.shape[0])


def cmd_judge(smoke):
    cfg = settings(smoke)
    started, state = time.time(), manifest.tree_state()
    seeds = range(cfg["seeds"][0], cfg["seeds"][1] + 1)
    reals = range(cfg["realizations"][0], cfg["realizations"][1] + 1)
    G = [dict(np.load(cfg["out"] / "G" / f"{s}.npz")) for s in seeds]
    P = [dict(np.load(cfg["out"] / "P" / f"{r}.npz")) for r in reals]
    k = BARS["standard errors"]
    result = {"what": "S1 (docs/prereg/s1.md): the generator's skies against Planck's", "registered": not smoke,
              "seeds": cfg["seeds"], "realizations": cfg["realizations"], "bars": BARS}

    # P1: the spectrum, band by band
    gm, gs = mean_se([g["G-u bands"] for g in G])
    pm, ps = mean_se([p["P bands"] for p in P])
    ratio = gm / pm
    se = ratio * np.sqrt((gs / gm) ** 2 + (ps / pm) ** 2)
    allowed = np.maximum(k * se, BARS["P1 tolerance"])
    p1 = [{"band": list(b), "ratio": float(r), "combined standard error": float(e), "allowed": float(a), "holds": bool(abs(r - 1) <= a)}
          for b, r, e, a in zip(BANDS, ratio, se, allowed)]
    result["P1"] = {"bands": p1, "holds": all(x["holds"] for x in p1),
                    "G-e against P, reported": (mean_se([g["G-e bands"] for g in G])[0] / pm).tolist()}

    # P2: one-point statistics at three blurs
    gm, gs = mean_se([g["G-u moments"] for g in G])
    pm, ps = mean_se([p["P moments"] for p in P])
    rows = []
    for i, blur in enumerate(BLURS):
        se = np.sqrt(gs[i] ** 2 + ps[i] ** 2)
        d = gm[i] - pm[i]
        spread_ok = abs(d[0]) <= max(k * se[0], BARS["P2 spread tolerance"] * pm[i][0])
        rows.append({"blur, arcmin": blur, "G-u: spread, skewness, kurtosis": gm[i].tolist(), "P": pm[i].tolist(),
                     "combined standard errors": se.tolist(),
                     "holds": bool(spread_ok and abs(d[1]) <= k * se[1] and abs(d[2]) <= k * se[2])})
    result["P2"] = {"blurs": rows, "holds": all(r["holds"] for r in rows)}

    # P3: the Hawking statistic, by F from H
    _, null, stats = looks.the_null()
    dirs_all = np.load(h2.settings(False)["out"] / "directions.npy")
    sel = np.arange(0, dirs_all.size, cfg["directions every"])
    null = null[:, sel] if smoke else null
    ge = np.stack([g["G-e slopes"] for g in G])
    gu = np.stack([g["G-u slopes"] for g in G])
    pp = np.stack([p["P slopes"] for p in P])
    _, outs = looks.judge(null, [ge, gu, pp])
    q95 = float(np.quantile(stats["minus"].max(axis=1), 0.95))
    summary = {}
    for name, (plus, minus) in zip(("G-e", "G-u", "P"), outs):
        marg = minus.max(axis=1)
        summary[name] = {"mean A+": float(plus.mean()), "mean A-": float(minus.mean()),
                         "share above H's 95% point": float(np.mean(marg > q95)),
                         "marginalised A-: quantiles 0.5, 0.95, 0.99": np.quantile(marg, (0.5, 0.95, 0.99)).tolist()}
    lo, hi = BARS["P3 mean A"]
    s_lo, s_hi = BARS["P3 share above H's 95%"]
    ge_s = summary["G-e"]
    result["P3"] = {"H's 95% point": q95, "sets": summary,
                    "holds": bool(lo <= ge_s["mean A+"] <= hi and lo <= ge_s["mean A-"] <= hi and s_lo <= ge_s["share above H's 95% point"] <= s_hi)}

    # P4: the noise's strength over the sky
    keep256 = hp.ud_grade(h2.common_mask().astype(np.float64), NOISE_NSIDE) > 0.5
    g_str = np.sqrt(np.mean([g["noise square"] for g in G], axis=0))
    p_str = np.sqrt(np.mean([p["noise square"] for p in P], axis=0))
    corr = float(np.corrcoef(g_str[keep256], p_str[keep256])[0, 1])
    r10, r90 = np.quantile(g_str[keep256] / p_str[keep256], (0.1, 0.9))
    a, b = BARS["P4 ratio"]
    result["P4"] = {"correlation": corr, "ratio G-u over P, 10% and 90%": [float(r10), float(r90)],
                    "holds": bool(corr >= BARS["P4 correlation"] and a <= r10 and r90 <= b)}

    result["all hold"] = all(result[p]["holds"] for p in ("P1", "P2", "P3", "P4"))
    result.update({"state": state, "seconds": round(time.time() - started, 1)})
    path = (cfg["out"] / "judged-smoke.json") if smoke else (ROOT / "docs" / "data" / "fresh-skies" / "s1" / "result.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=1) + "\n")
    for p in ("P1", "P2", "P3", "P4"):
        say(p, "holds" if result[p]["holds"] else "DOES NOT HOLD")
    say("P1 ratios", [round(x["ratio"], 4) for x in p1], "| P3", {n: (round(v["mean A+"], 3), round(v["mean A-"], 3), round(v["share above H's 95% point"], 3)) for n, v in summary.items()},
        "| P4", round(corr, 3), np.round([r10, r90], 3).tolist())
    say("written:", path)


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    {"make": cmd_make, "planck": cmd_planck, "judge": cmd_judge}[sys.argv[1]](smoke)
