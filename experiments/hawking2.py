"""Hawking points H2 (docs/prereg/hawking-h2.md; D31): the null (H2a), and the real sky read once (H2b).

    python -W error::RuntimeWarning -m experiments.hawking2 directions [--smoke]
    python -W error::RuntimeWarning -m experiments.hawking2 null [--smoke]
    python -W error::RuntimeWarning -m experiments.hawking2 check [--smoke]

`directions`: the pixel centres of the Nside 64 grid whose disc of radius 0.08 rad is at least 99% kept by the common
mask (22,002 of them; §3). Reads only the mask.

`null`: the 700 null skies (§4): Planck's texture realization r, 300 to 999, with this project's noise from seed
84,701 + r; the monopole and dipole of the kept pixels taken away; the slopes at all 52 annuli about the directions,
an annulus counting only if at least 90% of its pixels are kept. One file per realization, so a run that stops goes
on where it stopped; it waits for realizations still being fetched.

`check`: A+ and A- of every null sky at every annulus, each judged by F made from the other 699 (§3); the marginalised
A- and the claim's statistic; the null's spread at each annulus; and N1 (§6) judged. Reads nothing of the real sky.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import harness, hawking, manifest, skies
from experiments import stage0
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SIMS = Path(os.environ.get("CMB_SIMS", "/media/michael/expansion/cmb-collisions-sims/raw"))
DOCS = ROOT / "docs" / "data" / "hawking" / "h2"
REALIZATIONS = (300, 999)
NOISE_SEED_OFFSET = 84_701                       # realization r's noise: seed 84,701 + r (85,001 to 85,700)
DIRECTIONS = 22_002                              # §3: what the rule gives on the common mask
DISC_KEPT = 0.99                                 # the 0.08 rad disc at least this much kept
ANNULUS_KEPT = 0.90                              # an annulus counts only if at least this much kept
N1 = (1.60, 1.69)                                # §6
CLAIM = ((0.01, 0.02), (0.01, 0.03))             # the claim's two annuli
BATCH = 5
WAIT_HOURS = 12.0                                # how long `null` waits without a new realization arriving


def settings(smoke):
    if smoke:
        return {"realizations": (0, 1), "seed offset": 1, "directions every": 97,
                "out": ROOT / "data" / "derived" / "working" / "hawking2-smoke"}
    return {"realizations": REALIZATIONS, "seed offset": NOISE_SEED_OFFSET, "directions every": 1,
            "out": ROOT / "data" / "derived" / "working" / "hawking2"}


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def common_mask():
    return harness.full_mask(RAW / stage0.MASK)


def without_dipole(m, keep):
    """The map with the monopole and dipole of its kept pixels taken away (masked pixels are never read after)."""
    m = np.where(keep, m, hp.UNSEEN)
    m = hp.remove_dipole(m, bad=hp.UNSEEN, copy=False)
    return np.where(keep, m, 0.0)


def cmd_directions(smoke):
    cfg = settings(smoke)
    out = cfg["out"]
    out.mkdir(parents=True, exist_ok=True)
    keep = common_mask()
    every = np.arange(hp.nside2npix(hawking.DIRECTION_NSIDE))
    _, kept = hawking.slopes(hawking.ring_sums(np.zeros(keep.size), keep, every))
    whole = kept[:, hawking.scale_index(0.0, 0.08)]
    dirs = every[whole >= DISC_KEPT]
    say(f"{dirs.size} directions whose 0.08 rad disc is at least {DISC_KEPT:.0%} kept")
    if dirs.size != DIRECTIONS:
        sys.exit(f"the rule gives {dirs.size} directions, not the {DIRECTIONS} the preregistration states")
    np.save(out / "directions.npy", dirs[:: cfg["directions every"]])


def wait_for(paths, hours):
    started = time.time()
    while not all(p.exists() for p in paths):
        if time.time() - started > hours * 3600:
            sys.exit(f"waited {hours} h for {[p.name for p in paths if not p.exists()]}")
        time.sleep(60)


def null_sky(r, seed, keep):
    """Planck's texture realization r with this project's noise from `seed`, in µK, without its monopole and dipole."""
    texture = base.read_sim(SIMS / base.sim_name("cmb", r))
    noise = hp.alm2map(skies.full_waves(seed, sky=False), skies.FULL_NSIDE, lmax=skies.FULL_LMAX)
    return without_dipole(texture + noise, keep)


def cmd_null(smoke):
    cfg = settings(smoke)
    out = cfg["out"]
    (out / "null").mkdir(parents=True, exist_ok=True)
    keep = common_mask()
    dirs = np.load(out / "directions.npy")
    (out / "null-state.json").write_text(json.dumps({"state": manifest.tree_state(), "settings": {k: str(v) for k, v in cfg.items()}}) + "\n")
    todo = [r for r in range(cfg["realizations"][0], cfg["realizations"][1] + 1) if not (out / "null" / f"{r}.npy").exists()]
    say(f"{len(todo)} null skies to make, {dirs.size} directions")
    for b in range(0, len(todo), BATCH):
        batch = todo[b:b + BATCH]
        wait_for([SIMS / base.sim_name("cmb", r) for r in batch], WAIT_HOURS)
        started = time.time()
        maps = np.empty((keep.size, len(batch)))
        for i, r in enumerate(batch):
            maps[:, i] = null_sky(r, cfg["seed offset"] + r, keep)
        a, _ = hawking.slopes(hawking.ring_sums(maps, keep, dirs, chunk=256), least_kept=ANNULUS_KEPT)
        del maps
        for i, r in enumerate(batch):
            tmp = out / "null" / f"{r}.tmp.npy"
            np.save(tmp, a[:, :, i].astype(np.float32))
            tmp.rename(out / "null" / f"{r}.npy")
        say(f"realizations {batch[0]} to {batch[-1]}: {time.time() - started:.0f} s")
    say("null: done")


def load_null(cfg):
    out = cfg["out"]
    reals = list(range(cfg["realizations"][0], cfg["realizations"][1] + 1))
    first = np.load(out / "null" / f"{reals[0]}.npy")
    a = np.empty((len(reals), *first.shape), dtype=np.float32)
    digest = hashlib.sha256()
    for i, r in enumerate(reals):
        a[i] = np.load(out / "null" / f"{r}.npy")
        digest.update(np.ascontiguousarray(a[i]).tobytes())
    return reals, a, digest.hexdigest()


def claim_statistic(minus, scales):
    """The larger of A- at the claim's two annuli."""
    return np.maximum(*(minus[..., scales.index(c)] for c in CLAIM))


def cmd_check(smoke):
    cfg = settings(smoke)
    out = cfg["out"]
    started, state = time.time(), manifest.tree_state()
    reals, a, digest = load_null(cfg)
    scales = hawking.scale_radians()
    S = len(scales)
    plus, minus = np.empty((len(reals), S)), np.empty((len(reals), S))
    sigma, lowest = np.empty(S), np.empty((len(reals), S))
    for s in range(S):
        reference = hawking.Reference([a[:, :, s].ravel()])
        sigma[s] = reference.spread(0)
        for i in range(len(reals)):
            plus[i, s], minus[i, s] = hawking.tail_statistics(*reference.tails_leaving_out(0, a[i, :, s]))
            lowest[i, s] = np.nanmin(a[i, :, s]) / sigma[s]
    mean_plus, mean_minus = float(plus.mean()), float(minus.mean())
    n1 = bool(N1[0] <= mean_plus <= N1[1] and N1[0] <= mean_minus <= N1[1])
    marg, claim = hawking.marginalised(minus), claim_statistic(minus, scales)
    q = (0.5, 0.87, 0.95, 0.99)
    result = {"what": "Hawking points H2a: the null, 700 of Planck's skies with this project's noise, each judged by F from the "
                      "other 699 (docs/prereg/hawking-h2.md)", "registered": not smoke, "realizations": cfg["realizations"],
              "directions": int(a.shape[1]), "annuli": scales, "the null's slopes, SHA-256 in order": digest,
              "N1": {"bar": N1, "mean A+": mean_plus, "mean A-": mean_minus, "holds": n1},
              "marginalised A-: quantiles 0.5, 0.87, 0.95, 0.99": np.quantile(marg, q).tolist(),
              "the claim's statistic: quantiles 0.5, 0.87, 0.95, 0.99": np.quantile(claim, q).tolist(),
              "marginalised A+: quantiles 0.5, 0.87, 0.95, 0.99": np.quantile(hawking.marginalised(plus), q).tolist(),
              "the null's spread by annulus, uK/rad": sigma.tolist(),
              "directions counted, by annulus": np.isfinite(a[0]).sum(axis=0).tolist(),
              "state": state, "seconds": round(time.time() - started, 1)}
    np.savez(out / "null-statistics.npz", realizations=np.array(reals), plus=plus, minus=minus, sigma=sigma, lowest=lowest)
    (out / "null.json").write_text(json.dumps(result, indent=1) + "\n")
    say(f"N1: mean A+ {mean_plus:.4f}, mean A- {mean_minus:.4f}, bar {N1}: {'holds' if n1 else 'DOES NOT HOLD'}")
    say(f"marginalised A- quantiles {np.round(result['marginalised A-: quantiles 0.5, 0.87, 0.95, 0.99'], 2).tolist()}; "
        f"the claim's statistic {np.round(result['the claim' + chr(39) + 's statistic: quantiles 0.5, 0.87, 0.95, 0.99'], 2).tolist()}")
    say("written:", out / "null.json")


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    {"directions": cmd_directions, "null": cmd_null, "check": cmd_check}[sys.argv[1]](smoke)
