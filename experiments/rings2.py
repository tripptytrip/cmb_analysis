"""R2: the ring claims of conformal cyclic cosmology, on realistic skies, read once (docs/prereg/r2.md; D47).

R2a, the null (on a pod; seeds 87,001 to 88,000):

    python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 geometry --part I/N [--smoke]
    python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 null --part I/N [--smoke]
    python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 done [--smoke]
    python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 judge-null [--smoke]

`geometry` writes, once, which pixels fall in which ring about every centre, with no mask (each mask enters later as
a weight on the map, so every variant of a statistic shares one pass and the sums over kept pixels stay exact).
`null` makes each of its share of the skies and writes its statistics, one file per sky, so a run that stops goes on
where it stopped. `done` lists the skies made. `judge-null` (here, after the null is pulled) computes the null's A±,
each sky by F from the others, and checks N1 (§6).

Every sky's statistics come from `sky_statistics`, which the reading of the real sky (R2b) calls the same way:
- the monopole and dipole fitted on the common mask's kept pixels, taken away everywhere;
- the circles' count (N3, N4): the map zeroed outside the common mask, 20′ more and Nside 512's pixel window, read at
  Nside 512 under the common mask kept whole and |b| >= 20°, a ring read only if it keeps at least half its pixels;
- the twist (N3, N4 at S = 0, ±2, ±5, ±10, ±20): the whole map, the same smoothing, only |b| < 20° cut, every ring
  read whatever share it keeps;
- the ring-type structures (I at the seven γ): the whole map, ℓ <= 1,500, Nside 2048 brought to 1024, under GAL070
  with the 70 GHz point sources (R0's 15,897 centres);
- reported (§8): N3, N4 and I again with the multipoles up to ℓ = 7 fitted on the common mask's kept pixels and taken
  away (Bielewicz et al.'s way); and I with An et al.'s twist (S = 2°, 5°, 10°): the map zeroed outside the ring-type
  mask, map and mask twisted together, a pixel kept where the twisted mask exceeds ½.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np
from scipy import sparse

from cmb_analysis import lensed, manifest, rings
from experiments import hawking2 as h2

ROOT = Path(__file__).resolve().parent.parent
LMAX_W = 3 * rings.CIRCLE_NSIDE - 1                      # 1,535: the waves every statistic is made from
TWISTS = (0.0, 2.0, -2.0, 5.0, -5.0, 10.0, -10.0, 20.0, -20.0)
AMN_TWISTS = (2.0, 5.0, 10.0)
LOW_L = 7
FIT_NSIDE = 64
COLD_SPOT = (209.0, -57.0)                               # (l, b), degrees: §8
COLD_SPOT_RADIUS = 15.0
CENTRES_RT = ROOT / "data" / "derived" / "rings" / "amn_centres_GAL070.npy"
KEEP_RT = ROOT / "data" / "derived" / "rings" / "keep_ringtype_1024.npy"
SHA = {"amn_centres_GAL070.npy": "6fd192da74397290569fbf62180a6fd9d6b67edb794ab8bda52b598357f9c3be",
       "keep_ringtype_1024.npy": "daad848d2fb2b020f2d9e5d310bc36ca1e80dd16b11c83b354dc4f4b396caa61"}


def settings(smoke):
    if smoke:
        return {"seeds": (1, 2), "every": 25, "per": 2, "out": ROOT / "data" / "derived" / "rings" / "r2-smoke"}
    return {"seeds": (87_001, 88_000), "every": 1, "per": 5, "out": ROOT / "data" / "derived" / "rings" / "r2"}


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def stage_state():
    st = manifest.tree_state()
    lines = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout.splitlines()
    st["dirty besides the ring stages' results"] = any(not ln[3:].startswith("docs/data/rings/") for ln in lines)
    return st


def part_of(arg, items):
    i, n = (int(x) for x in arg.split("/"))
    return items[i::n]


def check_inputs():
    import hashlib
    for f in (CENTRES_RT, KEEP_RT):
        got = hashlib.sha256(f.read_bytes()).hexdigest()
        if got != SHA[f.name]:
            raise SystemExit(f"{f.name}: SHA-256 {got} is not the recorded one")


# --- masks and centres ---------------------------------------------------------------------------------------------

def masks(smoke=False):
    """The masks every sky is read under, and the two sets of centres."""
    keep = h2.common_mask()                                                  # Nside 2048
    b512 = np.abs(rings.latitude(rings.CIRCLE_NSIDE)) >= rings.CIRCLE_LEAST_B
    keep_b = (hp.ud_grade(keep.astype(np.float64), rings.CIRCLE_NSIDE) > 0.9999) & b512
    keep_rt = np.load(KEEP_RT)
    every = settings(smoke)["every"]
    circ = rings.circle_centres()[::every]
    rt = np.load(CENTRES_RT)[::every]
    tw_masks = {s: rings.twist(keep_rt.astype(np.float64), s) > 0.5 for s in AMN_TWISTS}
    return {"keep": keep, "keep_a": b512, "keep_b": keep_b, "keep_rt": keep_rt, "tw_masks": tw_masks,
            "circ_pix": circ, "rt_pix": rt,
            "circ_vec": rings.centre_vectors(rings.CIRCLE_CENTRE_NSIDE, circ), "rt_vec": rings.centre_vectors(rings.AMN_CENTRE_NSIDE, rt)}


# --- the geometry, made once ---------------------------------------------------------------------------------------

def geometry_dir(cfg, name):
    return cfg["out"] / "geometry" / name


def chunks(n, size):
    return [(a, min(a + size, n)) for a in range(0, n, size)]


GEOMETRY = {"circles": (rings.CIRCLE_NSIDE, rings.CIRCLE_EDGES, 256), "ringtype": (rings.AMN_NSIDE, rings.AMN_EDGES, 64)}


def build_geometry(cfg, name, centres, part):
    """For each chunk of centres (this part's share): the column numbers and row pointers of the sparse sum, and the
    count of pixels in each band, with no mask."""
    nside, edges, size = GEOMETRY[name]
    out = geometry_dir(cfg, name)
    out.mkdir(parents=True, exist_ok=True)
    keep = np.ones(hp.nside2npix(nside), bool)
    for k, (a, b) in part_of(part, list(enumerate(chunks(centres.shape[1], size)))):
        path = out / f"{k:05d}.npz"
        if path.exists():
            continue
        cols, counts, count_all = [], [], []
        for c in range(a, b):
            pix, band, ca = rings._band_geometry(nside, keep, centres[:, c], edges)   # noqa: SLF001
            cols.append(pix.astype(np.int32))
            counts.append(np.bincount(band, minlength=edges.size - 1))
            count_all.append(ca)
        indptr = np.concatenate([[0], np.cumsum(np.concatenate(counts))]).astype(np.int64)
        tmp = path.with_name(path.stem + ".tmp.npz")
        np.savez(tmp, cols=np.concatenate(cols), indptr=indptr, count_all=np.array(count_all), first=a, last=b)
        tmp.rename(path)


def cached_sums(cfg, name, maps, centres, squares=False):
    """Sums over each band's pixels about every centre for each map (columns of `maps`), from the cached geometry:
    (C, B, K), and of the squares if asked, and the band's pixel count (C, B). Refuses a cache that does not hold
    every centre."""
    nside, edges, size = GEOMETRY[name]
    files = sorted(geometry_dir(cfg, name).glob("[0-9]*.npz"))
    if len(files) != len(chunks(centres, size)):
        raise RuntimeError(f"the {name} geometry holds {len(files)} chunks, not {len(chunks(centres, size))}")
    nb, npix, k = edges.size - 1, maps.shape[0], maps.shape[1]
    parts, sq_parts, alls = [], [], []
    sq = maps * maps if squares else None
    for f in files:
        with np.load(f) as z:
            cols, indptr, count_all = z["cols"], z["indptr"], z["count_all"]
        n = indptr.size - 1
        m = sparse.csr_matrix((np.ones(cols.size), cols, indptr), shape=(n, npix))
        parts.append((m @ maps).reshape(n // nb, nb, k))
        if squares:
            sq_parts.append((m @ sq).reshape(n // nb, nb, k))
        alls.append(count_all)
    return np.concatenate(parts), (np.concatenate(sq_parts) if squares else None), np.concatenate(alls)


# --- one sky's statistics ------------------------------------------------------------------------------------------

def minus_dipole_everywhere(m, keep):
    nside = hp.npix2nside(m.size)
    _, mono, dip = hp.remove_dipole(np.where(keep, m, hp.UNSEEN), bad=hp.UNSEEN, fitval=True, copy=True)
    out = m - mono
    for start in range(0, m.size, 1 << 22):
        stop = min(start + (1 << 22), m.size)
        x, y, z = hp.pix2vec(nside, np.arange(start, stop))
        out[start:stop] -= dip[0] * x + dip[1] * y + dip[2] * z
    return out


_BASIS = {}


def low_multipoles(m, keep, lmax=LOW_L, nside=FIT_NSIDE):
    """The map of the multipoles 0 to lmax fitted by least squares on the kept pixels (Bielewicz et al.'s way), at
    the map's own grid. The fit is made on the map averaged to Nside 64 over the pixels kept whole there."""
    if lmax not in _BASIS:
        n = hp.Alm.getsize(lmax)
        cols = []
        for i in range(n):
            ell, mm = hp.Alm.getlm(lmax, i)
            for part in ((1.0,) if mm == 0 else (1.0, 1.0j)):
                a = np.zeros(n, complex)
                a[i] = part
                cols.append((a, hp.alm2map(a, nside, lmax=lmax)))
        _BASIS[lmax] = cols
    cols = _BASIS[lmax]
    kept = hp.ud_grade(keep.astype(np.float64), nside) > 0.9999
    low = hp.ud_grade(np.where(keep, m, 0.0), nside)
    design = np.stack([c[1][kept] for c in cols], axis=1)
    coef, *_ = np.linalg.lstsq(design, low[kept], rcond=None)
    alm = sum(c * a for c, (a, _) in zip(coef, cols))
    return hp.alm2map(alm, hp.npix2nside(m.size), lmax=lmax)


def circle_window():
    return hp.gauss_beam(np.radians(20 / 60), lmax=LMAX_W) * hp.pixwin(rings.CIRCLE_NSIDE)[: LMAX_W + 1]


def to_512(alm):
    return hp.alm2map(hp.almxfl(alm, circle_window()), rings.CIRCLE_NSIDE, lmax=LMAX_W)


def to_1024(alm):
    a = hp.resize_alm(alm, LMAX_W, LMAX_W, rings.AMN_LMAX, rings.AMN_LMAX)
    return hp.ud_grade(hp.alm2map(a, 2048, lmax=rings.AMN_LMAX), rings.AMN_NSIDE)


def prepared(m, mk):
    """The maps a sky's statistics are read from: for the circles at Nside 512 (the count's, zeroed; the twist's,
    whole; each also with the low multipoles taken away where §8 asks) and for the ring-type structures at 1024."""
    keep = mk["keep"]
    m = minus_dipole_everywhere(m, keep)
    m7 = m - low_multipoles(m, keep)
    alm_f = hp.map2alm(m, lmax=LMAX_W, iter=1)
    alm_z = hp.map2alm(np.where(keep, m, 0.0), lmax=LMAX_W, iter=1)
    alm_f7 = hp.map2alm(m7, lmax=LMAX_W, iter=1)
    alm_z7 = hp.map2alm(np.where(keep, m7, 0.0), lmax=LMAX_W, iter=1)
    del m, m7
    c_z, c_z7, c_f = to_512(alm_z), to_512(alm_z7), to_512(alm_f)
    circles = [c_z, c_z7] + [c_f if s == 0 else rings.twist(c_f, s) for s in TWISTS]
    r_f, r_f7 = to_1024(alm_f), to_1024(alm_f7)
    rz = np.where(mk["keep_rt"], r_f, 0.0)
    ringtype = [r_f, r_f7] + [rings.twist(rz, s) for s in AMN_TWISTS]
    return circles, ringtype


def circle_counts(sum_t, sum_tt, count, count_all, least):
    """N3 and N4 from the weighted sums of one map: the kept count of each ring is `count`."""
    b = rings.Bands(count_all, count, sum_t[..., None], sum_tt[..., None])
    c, _ = rings.special_counts(rings.ring_spreads(b, least))
    return int(c[3][0]), int(c[4][0])


def statistics_of_batch(cfg, mk, skies):
    """`skies`: a list of (circles maps, ring-type maps), as `prepared` gives them. Returns one dict a sky."""
    out = [dict() for _ in skies]
    ma, mb = mk["keep_a"].astype(np.float64), mk["keep_b"].astype(np.float64)
    # the circles: per sky [count zeroed, count zeroed with low multipoles taken away, the twist's nine], each times its
    # mask; then the two masks themselves, whose sums are the kept counts
    cols = []
    for circles, _ in skies:
        cols += [circles[0] * mb, circles[1] * mb] + [c * ma for c in circles[2:]]
    cols += [mb, ma]
    for j in range(len(skies)):
        skies[j] = (None, skies[j][1])                                      # the circles' maps are done with
    st, stt, call = cached_sums(cfg, "circles", np.stack(cols, axis=1), mk["circ_vec"].shape[1], squares=True)
    per = 2 + len(TWISTS)
    n_b, n_a = st[:, :, -2].round().astype(np.int64), st[:, :, -1].round().astype(np.int64)
    for j in range(len(skies)):
        base = j * per
        out[j]["count"] = circle_counts(st[:, :, base], stt[:, :, base], n_b, call, 0.5)
        out[j]["count, low multipoles taken away"] = circle_counts(st[:, :, base + 1], stt[:, :, base + 1], n_b, call, 0.5)
        out[j]["twist"] = [circle_counts(st[:, :, base + 2 + t], stt[:, :, base + 2 + t], n_a, call, 0.0) for t in range(len(TWISTS))]
    del st, stt, cols
    # the ring-type structures: per sky [whole, low multipoles taken away, three twists], each times its mask; then the
    # masks
    krt = mk["keep_rt"].astype(np.float64)
    tws = [mk["tw_masks"][s].astype(np.float64) for s in AMN_TWISTS]
    cols = []
    for _, rt in skies:
        cols += [rt[0] * krt, rt[1] * krt] + [rt[2 + t] * tws[t] for t in range(len(AMN_TWISTS))]
    cols += [krt] + tws
    st, _, _ = cached_sums(cfg, "ringtype", np.stack(cols, axis=1), mk["rt_vec"].shape[1])
    per = 2 + len(AMN_TWISTS)
    nmask = 1 + len(AMN_TWISTS)
    masks_sum = st[:, :, -nmask:]
    for j in range(len(skies)):
        base = j * per
        diffs = []
        for v in range(per):
            msum = masks_sum[:, :, 0 if v < 2 else v - 1]
            diffs.append(differences(st[:, :, base + v], msum))
        out[j]["I"] = diffs[0]
        out[j]["I, low multipoles taken away"] = diffs[1]
        out[j]["I, twisted"] = np.stack(diffs[2:])
    return out


def differences(sum_t, count):
    """I (C, 7): the inner annulus's mean less the outer's, from a map's weighted band sums and the mask's."""
    out = np.empty((sum_t.shape[0], len(rings.GAMMAS)))
    for g, gamma in enumerate(rings.GAMMAS):
        a, b, c = rings.annulus_bands(gamma)
        n_in, n_out = count[:, a:b].sum(axis=1), count[:, b:c].sum(axis=1)
        inner = np.divide(sum_t[:, a:b].sum(axis=1), n_in, out=np.full(n_in.shape, np.nan), where=n_in > 0)
        outer = np.divide(sum_t[:, b:c].sum(axis=1), n_out, out=np.full(n_out.shape, np.nan), where=n_out > 0)
        out[:, g] = inner - outer
    return out


def save_sky(path, s):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".tmp.npz")
    np.savez(tmp, count=np.array(s["count"]), count7=np.array(s["count, low multipoles taken away"]),
             twist=np.array(s["twist"]), I=s["I"].astype(np.float32), I7=s["I, low multipoles taken away"].astype(np.float32),
             Itw=s["I, twisted"].astype(np.float32))
    tmp.rename(path)


# --- commands ------------------------------------------------------------------------------------------------------

def cmd_geometry(smoke, part):
    cfg = settings(smoke)
    check_inputs()
    mk = masks(smoke)
    t0 = time.time()
    build_geometry(cfg, "circles", mk["circ_vec"], part)
    build_geometry(cfg, "ringtype", mk["rt_vec"], part)
    say(f"geometry {part}: {time.time() - t0:.0f} s")


def cmd_null(smoke, part):
    cfg = settings(smoke)
    check_inputs()
    state = stage_state()
    mk = masks(smoke)
    out = cfg["out"] / "null"
    todo = [s for s in part_of(part, list(range(cfg["seeds"][0], cfg["seeds"][1] + 1))) if not (out / f"{s}.npz").exists()]
    say(f"part {part}: {len(todo)} skies to make")
    (cfg["out"] / "states").mkdir(parents=True, exist_ok=True)
    (cfg["out"] / "states" / f"null-{part.replace('/', '-of-')}.json").write_text(json.dumps({"state": state, "started": time.time()}) + "\n")
    for i in range(0, len(todo), cfg["per"]):
        batch, t0 = todo[i:i + cfg["per"]], time.time()
        skies = [prepared(lensed.lensed_sky(s, "project", 1.0, noise="uneven"), mk) for s in batch]
        t1 = time.time()
        for s, stats in zip(batch, statistics_of_batch(cfg, mk, skies)):
            save_sky(out / f"{s}.npz", stats)
        say(f"skies {batch[0]} to {batch[-1]}: made {t1 - t0:.0f} s, read {time.time() - t1:.0f} s; "
            f"N3 {[int(np.load(out / f'{s}.npz')['count'][0]) for s in batch]}")
    say(f"part {part}: done")


def cmd_done(smoke):
    cfg = settings(smoke)
    out = cfg["out"] / "null"
    want = list(range(cfg["seeds"][0], cfg["seeds"][1] + 1))
    have = [s for s in want if (out / f"{s}.npz").exists()]
    (out / "done.json").write_text(json.dumps({"skies": len(have), "of": len(want), "missing": sorted(set(want) - set(have)),
                                              "state": stage_state()}) + "\n")
    say(f"done: {len(have)} of {len(want)} skies")
    return 0 if len(have) == len(want) else 1


def load_null(cfg):
    out = cfg["out"] / "null"
    seeds = list(range(cfg["seeds"][0], cfg["seeds"][1] + 1))
    z = [np.load(out / f"{s}.npz") for s in seeds]
    return seeds, {k: np.stack([x[k] for x in z]) for k in ("count", "count7", "twist", "I", "I7", "Itw")}


def twist_ratio(twist):
    """R: the mean over the eight S of N3(S)/N3(0); `twist` is (..., 9, 2) with S = 0 first."""
    n3 = twist[..., 0].astype(np.float64)
    return (n3[..., 1:] / np.maximum(n3[..., :1], 1.0)).mean(axis=-1)


def cmd_judge_null(smoke):
    cfg = settings(smoke)
    state = stage_state()
    seeds, d = load_null(cfg)
    ihat = rings.normalised(np.moveaxis(d["I"].astype(np.float64), 0, 2))        # (C, 7, K)
    plus, minus = rings.ring_type_statistics(ihat, ihat, leave_out=True)            # (K, 7)
    per_sky = np.concatenate([plus, minus], axis=1).mean(axis=1)
    mean, se = float(per_sky.mean()), float(per_sky.std(ddof=1) / np.sqrt(per_sky.size))
    pi2_6 = np.pi ** 2 / 6
    n1 = abs(mean - pi2_6) <= 3.3 * se
    t = np.maximum(plus.max(axis=1), minus.max(axis=1))
    q = (0.5, 0.95, 0.99)
    res = {"what": "R2a's null (docs/prereg/r2.md): the generator's skies, their statistics, and the check N1 (§6)",
           "skies": len(seeds), "seeds": [seeds[0], seeds[-1]],
           "N1": {"mean of A+ and A- over skies and the 14 cells": mean, "standard error": se, "pi^2/6": pi2_6,
                  "in standard errors": (mean - pi2_6) / se, "holds": bool(n1)},
           "N3: quantiles 50, 95, 99%": np.quantile(d["count"][:, 0], q).tolist(),
           "N4: quantiles 50, 95, 99%": np.quantile(d["count"][:, 1], q).tolist(),
           "R: quantiles 1, 5, 50%": np.quantile(twist_ratio(d["twist"]), (0.01, 0.05, 0.5)).tolist(),
           "A- at 0.14: quantiles 50, 95, 99%": np.quantile(minus[:, rings.GAMMAS.index(0.14)], q).tolist(),
           "T: quantiles 50, 95, 99%": np.quantile(t, q).tolist(),
           "state": state}
    out = (cfg["out"] if smoke else ROOT / "docs" / "data" / "rings" / "r2")
    out.mkdir(parents=True, exist_ok=True)
    np.savez(cfg["out"] / "null-statistics.npz", plus=plus, minus=minus, seeds=np.array(seeds))
    (out / "null.json").write_text(json.dumps(res, indent=1) + "\n")
    say(f"N1: mean {mean:.4f} +- {se:.4f} against {pi2_6:.4f}: {'holds' if n1 else 'DOES NOT HOLD'}")
    say("written:", out / "null.json")


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    part = next((a.split("=", 1)[1] if "=" in a else sys.argv[sys.argv.index(a) + 1] for a in sys.argv if a.startswith("--part")), "0/1")
    cmd = sys.argv[1]
    if cmd == "geometry":
        cmd_geometry(smoke, part)
    elif cmd == "null":
        cmd_null(smoke, part)
    elif cmd == "done":
        sys.exit(cmd_done(smoke))
    elif cmd == "judge-null":
        cmd_judge_null(smoke)
    else:
        sys.exit(f"unknown command {cmd}")
