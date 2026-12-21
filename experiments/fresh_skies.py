"""Fresh lensed skies, S0 (docs/plan-fresh-skies.md; D40). Builds nothing of the real sky but its noise's unevenness.

    python -W error::RuntimeWarning -m experiments.fresh_skies unevenness    the noise's strength over the sky
    python -W error::RuntimeWarning -m experiments.fresh_skies time          one full-size sky, timed
    python -W error::RuntimeWarning -m experiments.fresh_skies s2            S2's skies' slopes, A_L = 1 and 1.18 (D41)
    python -W error::RuntimeWarning -m experiments.fresh_skies s2look        S2 judged against the real sky's slopes

`unevenness`: how the full map's noise strength varies over the sky, from SMICA's half-mission difference, which holds
no sky (rule 1 allows measuring the noise; stage 0 measured its spectrum the same way): the difference's square and the
observed pixels, each smoothed with a 2° Gaussian, their ratio, at Nside 256; where less than half the smoothed
neighbourhood was observed in both halves (the half-missions' holes), the same with a 6° Gaussian instead; its square
root normalised so that its square averages 1 over the common mask's kept sky. Kept in
`cmb_analysis/inputs/noise_unevenness_256.npy`.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import harness, hawking, inputs, lensed, manifest, skies
from experiments import hawking2 as h2
from experiments import hawking_looks as looks
from experiments import stage0

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SMOOTH_DEG, HOLE_DEG, NSIDE_OUT, LMAX_SMOOTH = 2.0, 6.0, 256, 600
S2_SEEDS, S2_LENSING, S2_BATCH = (7_401, 7_600), (1.0, 1.18), 3
S2_OUT = ROOT / "data" / "derived" / "working" / "fresh-s2"
S2_DOCS = ROOT / "docs" / "data" / "fresh-skies" / "s2.json"


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def cmd_unevenness():
    started, state = time.time(), manifest.tree_state()
    observed = stage0.column(RAW / stage0.MISSING, "TMASK") > 0.5
    a, b = (stage0.column(RAW / h, "I_STOKES") for h in stage0.HALVES)
    d = np.where(observed, 0.5 * (a - b) * 1e6, 0.0)
    del a, b
    waves = {name: hp.map2alm(x, lmax=LMAX_SMOOTH, iter=1) for name, x in (("power", d * d), ("weight", observed.astype(np.float64)))}
    del d
    def smooth(name, deg):
        return hp.alm2map(hp.almxfl(waves[name], hp.gauss_beam(np.radians(deg), lmax=LMAX_SMOOTH)), NSIDE_OUT, lmax=LMAX_SMOOTH)
    weight = smooth("weight", SMOOTH_DEG)
    near = smooth("power", SMOOTH_DEG) / np.maximum(weight, 1e-3)
    wide = smooth("power", HOLE_DEG) / np.maximum(smooth("weight", HOLE_DEG), 1e-3)
    variance = np.where(weight >= 0.5, near, wide)
    kept = hp.ud_grade(harness.full_mask(RAW / stage0.MASK).astype(np.float64), NSIDE_OUT) > 0.5
    u = np.sqrt(np.clip(variance, 0.0, None) / variance[kept].mean())
    out = inputs.HERE / "noise_unevenness_256.npy"
    np.save(out, u.astype(np.float32))
    q = np.quantile(u[kept], (0.01, 0.1, 0.5, 0.9, 0.99))
    say(f"noise strength over the kept sky, relative to its average: quantiles 1%, 10%, 50%, 90%, 99%: {np.round(q, 3).tolist()}; "
        f"largest {u[kept].max():.3f}, smallest {u[kept].min():.3f}")
    (ROOT / "data" / "derived").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "derived" / "noise_unevenness.json").write_text(json.dumps({
        "what": "the noise's unevenness over the sky (D40)", "quantiles over the kept sky 1, 10, 50, 90, 99%": q.tolist(),
        "smoothing, deg": SMOOTH_DEG, "in the half-missions' holes, deg": HOLE_DEG, "nside": NSIDE_OUT, "state": state, "seconds": round(time.time() - started, 1)}) + "\n")
    say("written:", out)


def cmd_time():
    for label, f in (("waves (lensed, project)", lambda: lensed.lensed_waves(1)), ("full sky with uneven noise", lambda: lensed.lensed_sky(1, noise="uneven"))):
        t0 = time.time()
        f()
        say(f"{label}: {time.time() - t0:.1f} s")


def cmd_s2():
    """Each seed drawn once, lensed with A_L = 1 and 1.18, the same noise; the slopes as H2 made them."""
    (S2_OUT / "slopes").mkdir(parents=True, exist_ok=True)
    keep = h2.common_mask()
    dirs = np.load(h2.settings(False)["out"] / "directions.npy")
    (S2_OUT / "state.json").write_text(json.dumps({"state": manifest.tree_state()}) + "\n")
    todo = [s for s in range(S2_SEEDS[0], S2_SEEDS[1] + 1) if not (S2_OUT / "slopes" / f"{s}.npz").exists()]
    say(f"{len(todo)} seeds to do")
    window = skies.full_window(lensed.LMAX_OUT)
    for b in range(0, len(todo), S2_BATCH):
        batch, t0 = todo[b:b + S2_BATCH], time.time()
        n = len(batch)
        maps = np.empty((keep.size, len(S2_LENSING) * n))
        for i, seed in enumerate(batch):
            t, e, p = lensed.draw(seed, "project")
            noise = lensed.noise_map(seed, "even")
            for j, a_l in enumerate(S2_LENSING):
                alm = hp.almxfl(lensed.lens(t, e, p, lensing=a_l), window)
                maps[:, j * n + i] = h2.without_dipole(hp.alm2map(alm, lensed.NSIDE, lmax=lensed.LMAX_OUT) + noise, keep)
            del t, e, p, noise
        a, _ = hawking.slopes(hawking.ring_sums(maps, keep, dirs, chunk=256), least_kept=h2.ANNULUS_KEPT)
        del maps
        for i, seed in enumerate(batch):
            np.savez(S2_OUT / "slopes" / f"{seed}.tmp.npz", **{str(a_l): a[:, :, j * n + i].astype(np.float32) for j, a_l in enumerate(S2_LENSING)})
            (S2_OUT / "slopes" / f"{seed}.tmp.npz").rename(S2_OUT / "slopes" / f"{seed}.npz")
        say(f"seeds {batch[0]} to {batch[-1]}: {time.time() - t0:.0f} s")
    say("s2: done")


def cmd_s2look():
    started, state = time.time(), manifest.tree_state()
    seeds = list(range(S2_SEEDS[0], S2_SEEDS[1] + 1))
    sets = {}
    for a_l in S2_LENSING:
        sets[a_l] = np.stack([np.load(S2_OUT / "slopes" / f"{s}.npz")[str(a_l)] for s in seeds])
    real = np.load(looks.real_path())
    (p1, m1), [(p18, m18), (pr, mr)] = looks.judge(sets[1.0], [sets[1.18], real[None]])
    marg1, marg18, margr = m1.max(axis=1), m18.max(axis=1), float(mr[0].max())
    plus1, plus18, plusr = p1.max(axis=1), p18.max(axis=1), float(pr[0].max())
    q = (0.5, 0.87, 0.95, 0.99)
    change = marg18 - marg1
    out = {"what": "S2 (D41): skies of the generator lensed with A_L = 1 and 1.18 from the same seeds, the Hawking statistic as H2 made it, "
                   "judged by F from the A_L = 1 skies; and the real sky's slopes (D33) by the same F; a look",
           "seeds": S2_SEEDS, "lensing amplitudes": S2_LENSING,
           "mean A+ and A-": {"A_L = 1": [float(p1.mean()), float(m1.mean())], "A_L = 1.18": [float(p18.mean()), float(m18.mean())]},
           "marginalised A-: quantiles 0.5, 0.87, 0.95, 0.99": {"A_L = 1": np.quantile(marg1, q).tolist(), "A_L = 1.18": np.quantile(marg18, q).tolist()},
           "per seed, A_L = 1.18 minus A_L = 1: mean, spread, share above zero": [float(change.mean()), float(change.std(ddof=1)), float(np.mean(change > 0))],
           "the real sky under this F": {"marginalised A-": margr, "marginalised A+": plusr},
           "share at least the real sky's marginalised A-": {"A_L = 1": float(np.mean(marg1 >= margr)), "A_L = 1.18": float(np.mean(marg18 >= margr))},
           "share at least the real sky's marginalised A+": {"A_L = 1": float(np.mean(plus1 >= plusr)), "A_L = 1.18": float(np.mean(plus18 >= plusr))},
           "mean A- by annulus": {"A_L = 1": m1.mean(axis=0).round(3).tolist(), "A_L = 1.18": m18.mean(axis=0).round(3).tolist()},
           "state": state, "seconds": round(time.time() - started, 1)}
    S2_DOCS.parent.mkdir(parents=True, exist_ok=True)
    S2_DOCS.write_text(json.dumps(out, indent=1) + "\n")
    say(f"mean A-: A_L=1 {m1.mean():.3f}, A_L=1.18 {m18.mean():.3f}; marginalised A- medians {np.median(marg1):.2f}, {np.median(marg18):.2f}; "
        f"per seed change {change.mean():+.2f} +- {change.std(ddof=1):.2f}; the real sky {margr:.2f}: reached by {np.mean(marg1 >= margr):.3f} and {np.mean(marg18 >= margr):.3f}")
    say("written:", S2_DOCS)


if __name__ == "__main__":
    {"unevenness": cmd_unevenness, "time": cmd_time, "s2": cmd_s2, "s2look": cmd_s2look}[sys.argv[1]]()
