"""Fresh lensed skies, S0 (docs/plan-fresh-skies.md; D40). Builds nothing of the real sky but its noise's unevenness.

    python -W error::RuntimeWarning -m experiments.fresh_skies unevenness    the noise's strength over the sky
    python -W error::RuntimeWarning -m experiments.fresh_skies time          one full-size sky, timed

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

from cmb_analysis import harness, inputs, lensed, manifest
from experiments import stage0

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SMOOTH_DEG, HOLE_DEG, NSIDE_OUT, LMAX_SMOOTH = 2.0, 6.0, 256, 600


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


if __name__ == "__main__":
    {"unevenness": cmd_unevenness, "time": cmd_time}[sys.argv[1]]()
