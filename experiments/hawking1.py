"""Hawking points H1, first part: a look on simulated skies (docs/plan-hawking.md; D29). It claims nothing, and reads
nothing of the real sky (only the mask).

    python -W error::RuntimeWarning -m experiments.hawking1 slopes [--smoke]
    python -W error::RuntimeWarning -m experiments.hawking1 look [--smoke]

`slopes`: for each building seed 7,001 to 7,200, two skies at full resolution: the reply's kind (Gaussian, SMICA's blur
and the full grid's pixels, no noise) and ours (the same sky with this project's noise). The slopes at all 52 annuli
about all 49,152 directions (`cmb_analysis/hawking.py`) of three: the reply's kind under the reply's mask (SMICA's own,
the TMASK column of the SMICA file, 84% of the sky), the reply's kind under the common mask (78%), and ours under the
common mask. They are kept one file per seed, so a run that stops goes on where it stopped.

`look`: the reply's tail statistics A+ and A- of every sky at every annulus and marginalised, with F made from the same
skies (as the reply did) and from the other half; under five readings of the direction rule; with the reply's published
numbers for its simulated skies beside them; the nearest-neighbour distance of the 30 most significant points; and how
many of those have annuli the mask cuts.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import harness, hawking, manifest, skies
from experiments import stage0

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEEDS = (7_001, 7_200)
BATCH = 5                                        # seeds per pass over the pixel geometry
KINDS = {"reply's kind, SMICA's mask": ("clean", "smica"), "reply's kind, common mask": ("clean", "common"),
         "ours, common mask": ("noisy", "common")}
RULES = {"as written: disc at most 99% masked": 0.99, "disc at most 50% masked": 0.5, "disc at most 10% masked": 0.1,
         "disc at most 2% masked": 0.02, "the other reading: disc at most 1% masked": 0.01}
PUBLISHED = {"marginalised A- at least 8.46": 0.13, "A- at (0.01, 0.02) at least 8.46": 0.0,
             "A- at (0.01, 0.03) at least 6.25": 0.0, "top-30 nearest-neighbour distance, rad": (0.20, 0.03)}
TOP = 30


def settings(smoke):
    if smoke:
        return {"seeds": (1, 4), "directions every": 97, "out": ROOT / "data" / "derived" / "working" / "hawking1-smoke"}
    return {"seeds": SEEDS, "directions every": 1, "out": ROOT / "data" / "derived" / "working" / "hawking1"}


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def masks():
    """True where kept, RING order, at full resolution: the common mask, and SMICA's own (only its TMASK column is
    read from the SMICA file)."""
    from astropy.io import fits
    with fits.open(RAW / stage0.SMICA, memmap=True) as h:
        assert h[1].header["ORDERING"].strip() == "NESTED"
        smica = hp.reorder(np.asarray(h[1].data["TMASK"], dtype=np.float64), n2r=True) > 0.5
    return {"common": harness.full_mask(RAW / stage0.MASK), "smica": smica}


def maps_of(seed):
    """The reply's kind of sky and ours, from one seed, in µK on the full grid."""
    clean = hp.alm2map(skies.full_waves(seed, noise=False), skies.FULL_NSIDE, lmax=skies.FULL_LMAX)
    noise = hp.alm2map(skies.full_waves(seed, sky=False), skies.FULL_NSIDE, lmax=skies.FULL_LMAX)
    return clean, clean + noise


def cmd_slopes(smoke):
    cfg = settings(smoke)
    out = cfg["out"]
    (out / "slopes").mkdir(parents=True, exist_ok=True)
    keeps = masks()
    dirs = np.arange(0, hp.nside2npix(hawking.DIRECTION_NSIDE), cfg["directions every"])
    if not (out / "directions.npz").exists():
        np.savez(out / "directions.npz", dirs=dirs, **{f"masked share, {m}": hawking.disc_masked_share(k)[dirs] for m, k in keeps.items()})
    (out / "state.json").write_text(json.dumps({"state": manifest.tree_state(), "settings": {k: str(v) for k, v in cfg.items()}}) + "\n")
    todo = [s for s in range(cfg["seeds"][0], cfg["seeds"][1] + 1) if not (out / "slopes" / f"{s}.npz").exists()]
    say(f"{len(todo)} seeds to do, {dirs.size} directions")
    for b in range(0, len(todo), BATCH):
        started = time.time()
        batch = todo[b:b + BATCH]
        n = len(batch)
        maps = np.empty((keeps["common"].size, 2 * n))              # the clean skies, then the noisy ones
        for i, seed in enumerate(batch):
            clean, noisy = maps_of(seed)
            maps[:, i], maps[:, n + i] = clean - clean[keeps["common"]].mean(), noisy - noisy[keeps["common"]].mean()
        a = {}
        for mask, cols in (("common", slice(0, 2 * n)), ("smica", slice(0, n))):
            a[mask], kept = hawking.slopes(hawking.ring_sums(maps[:, cols], keeps[mask], dirs, chunk=256))
            if not (out / f"kept {mask}.npy").exists():
                np.save(out / f"kept {mask}.npy", kept.astype(np.float32))
        del maps
        for i, seed in enumerate(batch):
            tmp = out / "slopes" / f"{seed}.tmp.npz"
            np.savez(tmp, **{"reply's kind, SMICA's mask": a["smica"][:, :, i].astype(np.float32),
                             "reply's kind, common mask": a["common"][:, :, i].astype(np.float32),
                             "ours, common mask": a["common"][:, :, n + i].astype(np.float32)})
            tmp.rename(out / "slopes" / f"{seed}.npz")
        say(f"seeds {batch[0]} to {batch[-1]}: {time.time() - started:.0f} s")
    say("slopes: done")


def nearest_neighbour_mean(vectors):
    """The mean over points of the angle to each one's nearest neighbour."""
    cos = np.clip(vectors @ vectors.T, -1.0, 1.0)
    np.fill_diagonal(cos, -2.0)
    return float(np.mean(np.arccos(np.clip(cos.max(axis=1), -1.0, 1.0))))


def statistics(ref, judged, sel):
    """A+ and A- (skies, annuli) of the judged skies, with F made from the reference skies' slopes, over the selected
    directions. `ref` and `judged` are (skies, D, S)."""
    S = ref.shape[2]
    plus, minus = np.empty((judged.shape[0], S)), np.empty((judged.shape[0], S))
    for s in range(S):
        reference = hawking.Reference([ref[:, sel, s].ravel()])
        for i in range(judged.shape[0]):
            lower, upper = reference.tails(0, judged[i, sel, s])
            plus[i, s], minus[i, s] = hawking.tail_statistics(lower, upper)
    return plus, minus


def summary(plus, minus, scales):
    i12, i13 = scales.index((0.01, 0.02)), scales.index((0.01, 0.03))
    mp, mm = hawking.marginalised(plus), hawking.marginalised(minus)
    q = (0.5, 0.87, 0.95, 0.99)
    return {"skies": int(plus.shape[0]),
            "marginalised A- at least 8.46": float(np.mean(mm >= 8.46)),
            "A- at (0.01, 0.02) at least 8.46": float(np.mean(minus[:, i12] >= 8.46)),
            "A- at (0.01, 0.03) at least 6.25": float(np.mean(minus[:, i13] >= 6.25)),
            "marginalised A-: quantiles 0.5, 0.87, 0.95, 0.99": np.quantile(mm, q).tolist(),
            "marginalised A+: quantiles 0.5, 0.87, 0.95, 0.99": np.quantile(mp, q).tolist(),
            "A- at (0.01, 0.02): quantiles 0.5, 0.87, 0.95, 0.99": np.quantile(minus[:, i12], q).tolist(),
            "mean A+ and A- over annuli and skies (pi^2/6 = 1.645)": [float(plus.mean()), float(minus.mean())],
            "mean A- by annulus": minus.mean(axis=0).round(3).tolist(),
            "annulus giving the marginalised A-: counts": np.bincount(np.argmax(minus, axis=1), minlength=len(scales)).tolist()}


def cmd_look(smoke):
    cfg = settings(smoke)
    out = cfg["out"]
    started, state = time.time(), manifest.tree_state()
    seeds = list(range(cfg["seeds"][0], cfg["seeds"][1] + 1))
    with np.load(out / "directions.npz") as z:
        dirs, shares = z["dirs"], {m: z[f"masked share, {m}"] for m in ("common", "smica")}
    kepts = {m: np.load(out / f"kept {m}.npy") for m in ("common", "smica")}
    vec = np.array(hp.pix2vec(hawking.DIRECTION_NSIDE, dirs)).T
    scales = hawking.scale_radians()
    i12 = scales.index((0.01, 0.02))
    half = len(seeds) // 2
    result = {"what": "Hawking points H1's first part: a look on simulated skies; claims nothing (D29)",
              "seeds": cfg["seeds"], "annuli": scales, "published, the reply's simulated skies": PUBLISHED, "kinds": {}}

    def load(kind):
        a = np.empty((len(seeds), dirs.size, len(scales)), dtype=np.float32)
        for i, seed in enumerate(seeds):
            with np.load(out / "slopes" / f"{seed}.npz") as z:
                a[i] = z[kind]
        return a

    for kind, (_, mask) in KINDS.items():
        share, kept = shares[mask], kepts[mask]
        a = load(kind)
        sigma = [float(np.nanstd(a[:, :, s])) for s in range(len(scales))]
        result["kinds"][kind] = {"sigma by annulus, uK/rad": sigma, "rules": {}}
        for rule, most in RULES.items():
            sel = share <= most
            rows = list(range(len(seeds)))
            plus, minus = statistics(a, a, sel)
            first = summary(*statistics(a[half:], a[:half], sel), scales)
            second = summary(*statistics(a[:half], a[half:], sel), scales)
            # the 30 most significant points at (0.01, 0.02): most negative slopes, and largest in size
            ahat = a[:, sel, i12] / sigma[i12]
            vs = vec[sel]
            nn_neg, nn_abs, cut_share = [], [], []
            for i in rows:
                good = np.flatnonzero(np.isfinite(ahat[i]))
                neg = good[np.argsort(ahat[i, good])[:TOP]]
                big = good[np.argsort(-np.abs(ahat[i, good]))[:TOP]]
                nn_neg.append(nearest_neighbour_mean(vs[neg]))
                nn_abs.append(nearest_neighbour_mean(vs[big]))
                cut_share.append(float(np.mean(kept[sel][big, i12] < 1.0)))
            row = summary(plus, minus, scales)
            row.update({"directions": int(sel.sum()),
                        "directions with a slope, by annulus": np.isfinite(a[0, sel]).sum(axis=0).tolist(),
                        "F from the other half: first half judged": first, "F from the other half: second half judged": second,
                        "top-30 nearest-neighbour distance, most negative: mean, spread": [float(np.mean(nn_neg)), float(np.std(nn_neg, ddof=1))],
                        "top-30 nearest-neighbour distance, largest in size: mean, spread": [float(np.mean(nn_abs)), float(np.std(nn_abs, ddof=1))],
                        "top-30 largest in size with the annulus cut by the mask: mean share": float(np.mean(cut_share)),
                        "annuli cut by the mask among all, at (0.01, 0.02)": float(np.mean(kept[sel][:, i12] < 1.0))})
            result["kinds"][kind]["rules"][rule] = row
            say(f"{kind} | {rule}: {row['directions']} directions; marginalised A- >= 8.46 in {row['marginalised A- at least 8.46']:.3f} "
                f"(halves {first['marginalised A- at least 8.46']:.3f}, {second['marginalised A- at least 8.46']:.3f}); "
                f"A-(0.01,0.02) >= 8.46: {row['A- at (0.01, 0.02) at least 8.46']:.3f}; A-(0.01,0.03) >= 6.25: {row['A- at (0.01, 0.03) at least 6.25']:.3f}; "
                f"median marginalised A- {row['marginalised A-: quantiles 0.5, 0.87, 0.95, 0.99'][0]:.2f}, 87% {row['marginalised A-: quantiles 0.5, 0.87, 0.95, 0.99'][1]:.2f}; "
                f"mean A {row['mean A+ and A- over annuli and skies (pi^2/6 = 1.645)'][1]:.3f}; "
                f"NN {row['top-30 nearest-neighbour distance, most negative: mean, spread'][0]:.3f}; cut {row['top-30 largest in size with the annulus cut by the mask: mean share']:.2f}")
        del a
    # F made from the skies without noise, judging the same skies with this project's noise (both under the common mask):
    # what calibrating on skies without noise does to a sky with noise
    clean, noisy = load("reply's kind, common mask"), load("ours, common mask")
    cross = result["F from the reply's kind, judging ours, common mask"] = {}
    for rule, most in RULES.items():
        row = cross[rule] = summary(*statistics(clean, noisy, shares["common"] <= most), scales)
        say(f"cross | {rule}: marginalised A- >= 8.46 in {row['marginalised A- at least 8.46']:.3f}; "
            f"median marginalised A- {row['marginalised A-: quantiles 0.5, 0.87, 0.95, 0.99'][0]:.2f}; "
            f"mean A+ {row['mean A+ and A- over annuli and skies (pi^2/6 = 1.645)'][0]:.3f}, A- {row['mean A+ and A- over annuli and skies (pi^2/6 = 1.645)'][1]:.3f}")
    del clean, noisy
    result.update({"state": state, "seconds": round(time.time() - started, 1)})
    (out / "look.json").write_text(json.dumps(result, indent=1) + "\n")
    say("written:", out / "look.json")


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    {"slopes": cmd_slopes, "look": cmd_look}[sys.argv[1]](smoke)
