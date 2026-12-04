"""Hawking points H3: the profile of the strongest discs (D34). A look; it claims nothing.

    python -W error::RuntimeWarning -m experiments.hawking3 profiles     the real sky's and 200 null skies' spots
    python -W error::RuntimeWarning -m experiments.hawking3 compare      the comparison, written to docs/data/hawking/h3/

The real sky's slopes are those the looks made again (data/derived/working/hawking-looks/real.npy, local only); the
null skies' are H2's. Only profiles of spots, not maps, go into the repository.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import hawking, manifest, skies
from experiments import hawking2 as h2
from experiments import hawking_looks as looks
from experiments import stage0
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "derived" / "working" / "hawking3"
DOCS = ROOT / "docs" / "data" / "hawking" / "h3"
SPOTS = 10
RING, REACH = 0.0025, 0.10                       # rad: the profile's rings, and how far it goes
BACKGROUND = (0.08, 0.10)                        # rad: the ring whose mean is the spot's local background
CENTRE = 0.005                                   # rad: the central excess is the mean within this
MATCH = 0.25                                     # null spots matched within this of a real spot's strength
NULL = range(300, 500)
say = h2.say


def profile(m, keep, pix, nside=2048):
    """Mean temperature of the kept pixels in rings of width RING out to REACH about direction `pix` of the direction
    grid, less the mean in BACKGROUND; and the central excess."""
    v = np.array(hp.pix2vec(hawking.DIRECTION_NSIDE, int(pix)))
    p = hp.query_disc(nside, v, REACH)
    p = p[keep[p]]
    chord = np.array(hp.pix2vec(nside, p)) - v[:, None]
    x = 2.0 * np.arcsin(0.5 * np.sqrt(np.einsum("ij,ij->j", chord, chord)))
    ok = x < REACH
    x, t = x[ok], m[p[ok]]
    rings = int(round(REACH / RING))
    k = np.minimum((x / RING).astype(int), rings - 1)
    n = np.bincount(k, minlength=rings)
    s = np.bincount(k, weights=t, minlength=rings)
    prof = np.divide(s, n, out=np.full(rings, np.nan), where=n > 0)
    back = t[(x >= BACKGROUND[0]) & (x < BACKGROUND[1])].mean()
    centre = t[x < CENTRE].mean() - back if np.any(x < CENTRE) else np.nan
    return prof - back, float(centre)


def spots_of(a, sigma, near):
    """The SPOTS strongest spots (as in R1) and their strengths (most negative normalised slope at any annulus)."""
    strength = np.nanmin(a / sigma, axis=1)
    _, chosen = looks.kept_after(strength, near, SPOTS)
    return chosen, strength[chosen]


def cmd_profiles():
    started, state = time.time(), manifest.tree_state()
    OUT.mkdir(parents=True, exist_ok=True)
    keep = h2.common_mask()
    dirs = np.load(looks.H2 / "directions.npy")
    near = looks.neighbours(dirs)
    with np.load(looks.H2 / "null-statistics.npz") as z:
        sigma = z["sigma"]
    if not (OUT / "real.npz").exists():
        looks.checked(stage0.MASK)
        looks.checked(stage0.SMICA)
        sky = h2.without_dipole(stage0.column(RAW / stage0.SMICA, "I_STOKES") * 1e6, keep)
        chosen, strength = spots_of(np.load(looks.real_path()), sigma, near)
        profs = [profile(sky, keep, dirs[i]) for i in chosen]
        np.savez(OUT / "real.npz", pix=dirs[chosen], strength=strength, profiles=np.array([p for p, _ in profs]),
                 centre=np.array([c for _, c in profs]))
        del sky
        say("the real sky's spots: " + ", ".join(f"{s:.2f}" for s in strength))
    for r in NULL:
        path = OUT / f"null-{r}.npz"
        if path.exists():
            continue
        a = np.load(looks.H2 / "null" / f"{r}.npy")
        chosen, strength = spots_of(a, sigma, near)
        sky = h2.null_sky(r, h2.NOISE_SEED_OFFSET + r, keep)
        profs = [profile(sky, keep, dirs[i]) for i in chosen]
        np.savez(path, pix=dirs[chosen], strength=strength, profiles=np.array([p for p, _ in profs]), centre=np.array([c for _, c in profs]))
        if r % 20 == 0:
            say(f"null sky {r} done")
    (OUT / "profiles-state.json").write_text(json.dumps({"state": state, "seconds": round(time.time() - started, 1)}) + "\n")
    say("profiles: done")


def half_and_zero(prof, centre):
    """The radius where the profile first falls to half the central excess, and where it first meets its background
    (the ring's middle, rad)."""
    mids = (np.arange(prof.size) + 0.5) * RING
    half = np.flatnonzero(prof <= 0.5 * centre)
    zero = np.flatnonzero(prof <= 0.0)
    return (float(mids[half[0]]) if half.size else None), (float(mids[zero[0]]) if zero.size else None)


def cmd_compare():
    started, state = time.time(), manifest.tree_state()
    real = dict(np.load(OUT / "real.npz"))
    null = [dict(np.load(OUT / f"null-{r}.npz")) for r in NULL]
    mids = ((np.arange(int(round(REACH / RING))) + 0.5) * RING).tolist()
    by_rank = []
    for k in range(SPOTS):
        nprof = np.array([n["profiles"][k] for n in null])
        ncent = np.array([n["centre"][k] for n in null])
        nstr = np.array([n["strength"][k] for n in null])
        h, z = half_and_zero(real["profiles"][k], real["centre"][k])
        nhz = np.array([[v if v is not None else np.nan for v in half_and_zero(p, c)] for p, c in zip(nprof, ncent)])
        by_rank.append({"rank": k + 1, **h2.place(real["pix"][k]), "strength": float(real["strength"][k]),
                        "the null's strength at this rank: median, share stronger than the real": [float(np.median(nstr)), float(np.mean(nstr < real["strength"][k]))],
                        "central excess, uK": float(real["centre"][k]),
                        "the null's central excess at this rank: 5%, median, 95%": np.nanquantile(ncent, (0.05, 0.5, 0.95)).tolist(),
                        "half radius, rad": h, "the null's half radius: 5%, median, 95%": np.nanquantile(nhz[:, 0], (0.05, 0.5, 0.95)).tolist(),
                        "zero radius, rad": z, "the null's zero radius: 5%, median, 95%": np.nanquantile(nhz[:, 1], (0.05, 0.5, 0.95)).tolist(),
                        "profile, uK": real["profiles"][k].tolist(),
                        "the null's profile at this rank: 5%, median, 95%, uK": np.nanquantile(nprof, (0.05, 0.5, 0.95), axis=0).tolist()})
    # shape against null spots of nearly the same strength, pooled over every rank
    pool_str = np.concatenate([n["strength"] for n in null])
    pool_prof = np.concatenate([n["profiles"] for n in null])
    pool_cent = np.concatenate([n["centre"] for n in null])
    shapes = []
    for k in range(SPOTS):
        m = np.abs(pool_str - real["strength"][k]) <= MATCH
        shape = real["profiles"][k] / real["centre"][k]
        row = {"rank": k + 1, "strength": float(real["strength"][k]), "matched null spots": int(m.sum())}
        if m.sum() >= 5:
            ns = pool_prof[m] / pool_cent[m][:, None]
            med = np.nanmedian(ns, axis=0)
            dist = lambda s: float(np.sqrt(np.nanmean((s - med) ** 2)))
            nd = np.array([dist(s) for s in ns])
            row.update({"shape distance from the matched median": dist(shape),
                        "share of matched null spots further from it": float(np.mean(nd >= dist(shape))),
                        "matched null central excess: median, uK": float(np.median(pool_cent[m])),
                        "matched null shape: 5%, median, 95%": np.nanquantile(ns, (0.05, 0.5, 0.95), axis=0).tolist(),
                        "real shape": shape.tolist()})
        shapes.append(row)
    for row, srow in zip(by_rank, shapes):
        say(f"rank {row['rank']}: l,b {row['l, b (deg)']} strength {row['strength']:.2f} (null median {row['the null' + chr(39) + 's strength at this rank: median, share stronger than the real'][0]:.2f}, "
            f"{row['the null' + chr(39) + 's strength at this rank: median, share stronger than the real'][1]:.2f} stronger); centre {row['central excess, uK']:.0f} uK "
            f"(null {np.round(row['the null' + chr(39) + 's central excess at this rank: 5%, median, 95%'], 0).tolist()}); half {row['half radius, rad']}, zero {row['zero radius, rad']}; "
            f"matched {srow['matched null spots']}, shape further: {srow.get('share of matched null spots further from it')}")
    DOCS.mkdir(parents=True, exist_ok=True)
    out = {"what": "Hawking points H3 (D34): the profiles of the ten strongest hot-centred spots, the real sky's against 200 null skies'; a look",
           "ring, rad": RING, "background, rad": BACKGROUND, "centre, rad": CENTRE, "ring middles, rad": mids,
           "null skies": len(null), "by rank": by_rank, "shape against matched null spots": shapes,
           "state": state, "seconds": round(time.time() - started, 1)}
    (DOCS / "profiles.json").write_text(json.dumps(out, indent=1) + "\n")
    say("written:", DOCS / "profiles.json")


if __name__ == "__main__":
    {"profiles": cmd_profiles, "compare": cmd_compare}[sys.argv[1]]()
