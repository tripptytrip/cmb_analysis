"""R2: the ring claims of conformal cyclic cosmology, on realistic skies, read once (docs/prereg/r2.md; D47).

R2a, the null (on a pod; seeds 87,001 to 88,000):

    python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 geometry --part I/N [--smoke]
    python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 null --part I/N [--smoke]
    python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 done [--smoke]
    python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 judge-null [--smoke]
    python3 -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 null-table

`geometry` writes, once, which pixels fall in which ring about every centre, with no mask (each mask enters later as
a weight on the map, so every variant of a statistic shares one pass and the sums over kept pixels stay exact).
`null` makes each of its share of the skies and writes its statistics, one file per sky, so a run that stops goes on
where it stopped. `done` lists the skies made. `judge-null` (here, after the null is pulled) computes the null's A±,
each sky by F from the others, and checks N1 (§6). `null-table` writes the null's record to docs/data/rings/r2/ (§10):
each sky's counts and R as a table, and every sky's A± beside it.

Every sky's statistics come from `prepared` and `statistics_of_batch`, which the reading of the real sky (R2b) calls
the same way:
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


FORGET_GEOMETRY = False      # R2b's commands set it: on this machine (about 30 GB) the ring-type geometry (35 GB) cannot
                             # stay cached, and reading it again through a full cache stalls the machine


def forget(path):
    """Drop a file's pages from the page cache (when FORGET_GEOMETRY is set). Changes nothing the sums compute."""
    fd = os.open(path, os.O_RDONLY)
    try:
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    finally:
        os.close(fd)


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
        if FORGET_GEOMETRY:
            forget(f)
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


KEYS = ("count", "count7", "twist", "I", "I7", "Itw")
VARIANTS = ("I", "I7", "Itw2", "Itw5", "Itw10", "I cold spot set aside")
RESULT = ROOT / "docs" / "data" / "rings" / "r2" / "result.json"
FREEZE = ROOT / "docs" / "freeze-rings.md"


def load_null(cfg):
    out = cfg["out"] / "null"
    seeds = list(range(cfg["seeds"][0], cfg["seeds"][1] + 1))
    z = [np.load(out / f"{s}.npz") for s in seeds]
    return seeds, {k: np.stack([x[k] for x in z]) for k in KEYS}


def null_digest(cfg):
    """SHA-256 of the null skies' statistics, the arrays' bytes in seed order (not the files', which carry dates)."""
    import hashlib
    h = hashlib.sha256()
    out = cfg["out"] / "null"
    for s in range(cfg["seeds"][0], cfg["seeds"][1] + 1):
        with np.load(out / f"{s}.npz") as z:
            for k in KEYS:
                h.update(np.ascontiguousarray(z[k]).tobytes())
    return h.hexdigest()


def twist_ratio(twist):
    """R: the mean over the eight S of N3(S)/N3(0); `twist` is (..., 9, 2) with S = 0 first."""
    n3 = twist[..., 0].astype(np.float64)
    return (n3[..., 1:] / np.maximum(n3[..., :1], 1.0)).mean(axis=-1)


def cold_spot_far(pix):
    """True for the ring-type centres more than 15° from the Cold Spot (§8)."""
    v = rings.centre_vectors(rings.AMN_CENTRE_NSIDE, pix)
    c = hp.ang2vec(COLD_SPOT[0], COLD_SPOT[1], lonlat=True)
    return np.degrees(np.arccos(np.clip(c @ v, -1.0, 1.0))) > COLD_SPOT_RADIUS


def ring_type_variants(d, pix):
    """Each variant's I as (skies, centres, 7): as read; with the low multipoles taken away; at An et al.'s three
    twists; and with the centres within 15° of the Cold Spot set aside."""
    out = {"I": d["I"], "I7": d["I7"]}
    for t, s in enumerate(AMN_TWISTS):
        out[f"Itw{int(s)}"] = d["Itw"][:, t]
    out["I cold spot set aside"] = d["I"][:, cold_spot_far(pix)]
    return out


def hats(i):
    """(skies, centres, 7) -> Î as (centres, 7, skies), each sky by its own spread at each γ."""
    return rings.normalised(np.moveaxis(np.asarray(i, dtype=np.float64), 0, 2))


def largest(plus, minus):
    """T: the largest of A+ and A- over the seven γ, for each sky."""
    return np.maximum(plus.max(axis=1), minus.max(axis=1))


def cmd_judge_null(smoke):
    cfg = settings(smoke)
    state = stage_state()
    seeds, d = load_null(cfg)
    pix = np.load(CENTRES_RT)[:: cfg["every"]]
    stats = {}
    for name, arr in ring_type_variants(d, pix).items():
        h = hats(arr)
        stats[name] = rings.ring_type_statistics(h, h, leave_out=True)              # (K, 7) each, each sky by the others
        say(f"null A± for {name}: done")
    plus, minus = stats["I"]
    per_sky = np.concatenate([plus, minus], axis=1).mean(axis=1)
    mean, se = float(per_sky.mean()), float(per_sky.std(ddof=1) / np.sqrt(per_sky.size))
    pi2_6 = np.pi ** 2 / 6
    n1 = abs(mean - pi2_6) <= 3.3 * se
    q = (0.5, 0.95, 0.99)
    digest = null_digest(cfg)
    res = {"what": "R2a's null (docs/prereg/r2.md): the generator's skies, their statistics, and the check N1 (§6)",
           "skies": len(seeds), "seeds": [seeds[0], seeds[-1]],
           "N1": {"mean of A+ and A- over skies and the 14 cells": mean, "standard error": se, "pi^2/6": pi2_6,
                  "in standard errors": (mean - pi2_6) / se, "holds": bool(n1)},
           "N3: quantiles 50, 95, 99%": np.quantile(d["count"][:, 0], q).tolist(),
           "N4: quantiles 50, 95, 99%": np.quantile(d["count"][:, 1], q).tolist(),
           "R: quantiles 1, 5, 50%": np.quantile(twist_ratio(d["twist"]), (0.01, 0.05, 0.5)).tolist(),
           "N3(S)/N3(0) pooled, by S": {str(s): float(d["twist"][:, t, 0].sum() / d["twist"][:, 0, 0].sum()) for t, s in enumerate(TWISTS)},
           "A- at 0.14: quantiles 50, 95, 99%": np.quantile(minus[:, rings.GAMMAS.index(0.14)], q).tolist(),
           "T: quantiles 50, 95, 99%": np.quantile(largest(plus, minus), q).tolist(),
           "the null's statistics, SHA-256": digest, "state": state}
    out = (cfg["out"] if smoke else ROOT / "docs" / "data" / "rings" / "r2")
    out.mkdir(parents=True, exist_ok=True)
    np.savez(cfg["out"] / "null-statistics.npz", seeds=np.array(seeds),
             **{f"plus {k}": v[0] for k, v in stats.items()}, **{f"minus {k}": v[1] for k, v in stats.items()})
    (out / "null.json").write_text(json.dumps(res, indent=1) + "\n")
    say(f"N1: mean {mean:.4f} +- {se:.4f} against {pi2_6:.4f}: {'holds' if n1 else 'DOES NOT HOLD'}; digest {digest}")
    say("written:", out / "null.json")


def cmd_null_table():
    """The null's record for docs/data/rings/r2/ (docs/prereg/r2.md §10): each sky's N3 and N4 (as counted; with the
    low multipoles taken away; at each S in the twist's setting) and R, as a table; beside it every sky's A+ and A- at
    every γ for every variant, `judge-null`'s file as it is."""
    import shutil
    cfg = settings(False)
    out = ROOT / "docs" / "data" / "rings" / "r2"
    head = (["seed", "N3", "N4", "N3, low multipoles taken away", "N4, low multipoles taken away"]
            + [f"N3 at S = {s:g}" for s in TWISTS] + [f"N4 at S = {s:g}" for s in TWISTS] + ["R"])
    lines = ["\t".join(head)]
    for s in range(cfg["seeds"][0], cfg["seeds"][1] + 1):
        with np.load(cfg["out"] / "null" / f"{s}.npz") as z:
            c, c7, tw = z["count"], z["count7"], z["twist"]
        ints = [s, *c, *c7, *tw[:, 0], *tw[:, 1]]
        lines.append("\t".join(str(int(x)) for x in ints) + f"\t{float(twist_ratio(tw)):.6f}")
    (out / "null-skies.tsv").write_text("\n".join(lines) + "\n")
    shutil.copyfile(cfg["out"] / "null-statistics.npz", out / "null-statistics.npz")
    say("written:", out / "null-skies.tsv", "and null-statistics.npz beside it")


# --- R2b: the reading -----------------------------------------------------------------------------------------------

def p_up(null, x):
    return float((1 + np.sum(np.asarray(null) >= x)) / (len(null) + 1))


def p_down(null, x):
    return float((1 + np.sum(np.asarray(null) <= x)) / (len(null) + 1))


def centre_detail(cfg, mk, m):
    """For one map: each circles centre's number of separate low rings (the count's settings), and each ring-type
    centre's Î at γ = 0.14 (the map's own spread)."""
    circles, ringtype = prepared(m, mk)
    mb = mk["keep_b"].astype(np.float64)
    st, stt, call = cached_sums(cfg, "circles", np.stack([circles[0] * mb, mb], axis=1), mk["circ_vec"].shape[1], squares=True)
    b = rings.Bands(call, st[:, :, 1].round().astype(np.int64), st[:, :, :1], stt[:, :, :1])
    _, runs = rings.special_counts(rings.ring_spreads(b, 0.5))
    krt = mk["keep_rt"].astype(np.float64)
    st, _, _ = cached_sums(cfg, "ringtype", np.stack([ringtype[0] * krt, krt], axis=1), mk["rt_vec"].shape[1])
    i = differences(st[:, :, 0], st[:, :, 1])
    g = rings.GAMMAS.index(0.14)
    return runs[:, 0], i[:, g] / i[:, g].std()


def null_counts(cfg):
    """The null skies' circle counts alone (`load_null`'s count, count7 and twist), without their ring-type arrays."""
    seeds = list(range(cfg["seeds"][0], cfg["seeds"][1] + 1))
    d = {k: [] for k in ("count", "count7", "twist")}
    for s in seeds:
        with np.load(cfg["out"] / "null" / f"{s}.npz") as z:
            for k in d:
                d[k].append(z[k])
    return seeds, {k: np.stack(v) for k, v in d.items()}


def null_variant(cfg, name, pix):
    """One variant's I for the null skies, (skies, centres, 7), as `ring_type_variants` gives it, read one variant at
    a time, so that the reading never holds them all (this machine has about 30 GB)."""
    if name.startswith("Itw"):
        key, t = "Itw", AMN_TWISTS.index(float(name[3:]))
    else:
        key, t = ("I7" if name == "I7" else "I"), None
    rows = []
    for s in range(cfg["seeds"][0], cfg["seeds"][1] + 1):
        with np.load(cfg["out"] / "null" / f"{s}.npz") as z:
            rows.append(z[key] if t is None else z[key][t])
    arr = np.stack(rows)
    return arr[:, cold_spot_far(pix)] if name == "I cold spot set aside" else arr


def reading(cfg, mk, m, others=None):
    """Everything R2b reads from one map against the null (docs/prereg/r2.md §5, §7, §8). `others`: {name: map, or a
    function that loads it} for the checks on the centres that carry it, loaded one at a time."""
    stats = statistics_of_batch(cfg, mk, [prepared(m, mk)])[0]
    say("the map's statistics: made")
    seeds, d = null_counts(cfg)
    z = np.load(cfg["out"] / "null-statistics.npz")
    pix = mk["rt_pix"]
    real = ring_type_variants({"I": stats["I"][None], "I7": stats["I, low multipoles taken away"][None],
                               "Itw": stats["I, twisted"][None]}, pix)
    g = rings.GAMMAS.index(0.14)
    res = {"seeds of the null": [seeds[0], seeds[-1]], "null skies": len(seeds)}
    # the circles and their twist
    n3, n4 = stats["count"]
    r_real, r_null = float(twist_ratio(np.array(stats["twist"]))), twist_ratio(d["twist"])
    res["circles"] = {"N3": n3, "p of N3 (upward)": p_up(d["count"][:, 0], n3),
                      "N4": n4, "p of N4 (upward)": p_up(d["count"][:, 1], n4),
                      "R": r_real, "p of R (downward)": p_down(r_null, r_real),
                      "N3 and N4 at each S, the twist's setting": {str(s): list(stats["twist"][t]) for t, s in enumerate(TWISTS)},
                      "the null's N3(S)/N3(0), quantiles 1, 50, 99%, by S": {
                          str(s): np.quantile(d["twist"][:, t, 0] / np.maximum(d["twist"][:, 0, 0], 1), (0.01, 0.5, 0.99)).tolist()
                          for t, s in enumerate(TWISTS) if s != 0},
                      "N3 and N4 with the low multipoles taken away": list(stats["count, low multipoles taken away"]),
                      "their p (upward)": [p_up(d["count7"][:, 0], stats["count, low multipoles taken away"][0]),
                                           p_up(d["count7"][:, 1], stats["count, low multipoles taken away"][1])]}
    # the ring-type structures, every variant: A± by F from all the null, against the null's own (each by the others)
    rt = {}
    for name in VARIANTS:
        hn, hr = hats(null_variant(cfg, name, pix)), hats(real[name])
        plus, minus = rings.ring_type_statistics(hr, hn)
        del hn
        nplus, nminus = z[f"plus {name}"], z[f"minus {name}"]
        t_real, t_null = float(largest(plus, minus)[0]), largest(nplus, nminus)
        rt[name] = {"A+ by gamma": plus[0].tolist(), "A- by gamma": minus[0].tolist(),
                    "p of A+ by gamma (upward)": [p_up(nplus[:, k], plus[0, k]) for k in range(len(rings.GAMMAS))],
                    "p of A- by gamma (upward)": [p_up(nminus[:, k], minus[0, k]) for k in range(len(rings.GAMMAS))],
                    "A- at 0.14": float(minus[0, g]), "p of A- at 0.14 (upward)": p_up(nminus[:, g], minus[0, g]),
                    "T": t_real, "p of T (upward)": p_up(t_null, t_real)}
        say(f"ring-type, {name}: read")
    res["ring-type"] = rt
    # the decision (§7)
    pc, pr, pt = res["circles"]["p of N3 (upward)"], res["circles"]["p of R (downward)"], rt["I"]["p of T (upward)"]
    res["decision"] = {
        "the circles (N3)": {"p": pc, "finds an excess": pc <= 0.05},
        "their circularity (R)": {"p": pr, "finds the circles fall with twisting more than ordinary skies'": pr <= 0.05},
        "the ring-type structures (T)": {"p": pt, "finds an excess": pt <= 0.05},
        "the claims' own readings": {"N4": res["circles"]["p of N4 (upward)"], "A- at 0.14": rt["I"]["p of A- at 0.14 (upward)"]},
        "three tests at 0.05: chance of at least one below 0.05 if the sky is ordinary": 1 - 0.95 ** 3}
    # the centres that carry it (§8)
    runs, ihat = centre_detail(cfg, mk, m)
    top_c = np.argsort(-runs, kind="stable")[:5]
    top_r = np.argsort(ihat, kind="stable")[:5]

    def lonlat(nside, p):
        lon, lat = hp.pix2ang(nside, int(p), lonlat=True)
        return [round(float(lon), 2), round(float(lat), 2)]
    detail = {"circles: the centres with the most low rings": [{"(l, b)": lonlat(rings.CIRCLE_CENTRE_NSIDE, mk["circ_pix"][k]), "low rings": int(runs[k])} for k in top_c],
              "ring-type: the centres with the most negative Î at 0.14": [{"(l, b)": lonlat(rings.AMN_CENTRE_NSIDE, pix[k]), "Î": float(ihat[k])} for k in top_r]}
    for name, om in (others or {}).items():
        oruns, oihat = centre_detail(cfg, mk, om() if callable(om) else om)
        say(f"the centres that carry it, in {name}: read")
        for row, k in zip(detail["circles: the centres with the most low rings"], top_c):
            row[f"low rings in {name}"] = int(oruns[k])
        for row, k in zip(detail["ring-type: the centres with the most negative Î at 0.14"], top_r):
            row[f"Î in {name}"] = float(oihat[k])
    res["the centres that carry it"] = detail
    return res


def frozen():
    import re
    text = FREEZE.read_text()
    commit = re.search(r"\*\*Frozen at commit\*\* `([0-9a-f]{7,40})`", text)
    digest = re.search(r"\*\*The null's statistics, SHA-256\*\* `([0-9a-f]{64})`", text)
    if not commit or not digest:
        sys.exit("docs/freeze-rings.md names no frozen commit or no digest of the null")
    return commit.group(1), digest.group(1)


def checked(name):
    """A raw file, its SHA-256 checked against data/SOURCES.tsv."""
    import hashlib
    path = ROOT / "data" / "raw" / name
    want = next((ln.split("\t")[2] for ln in (ROOT / "data" / "SOURCES.tsv").read_text().splitlines() if ln.split("\t")[0] == name), None)
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if want is None or got != want:
        sys.exit(f"{name} is not the file recorded in data/SOURCES.tsv")
    return path


def read_map(name):
    from experiments import stage0
    return stage0.column(checked(name), "I_STOKES") * 1e6


OTHERS = {"NILC": "COM_CMB_IQU-nilc_2048_R3.00_full.fits", "SEVEM": "COM_CMB_IQU-sevem_2048_R3.01_full.fits",
          "Commander": "COM_CMB_IQU-commander_2048_R3.00_full.fits", "SMICA half 1": "COM_CMB_IQU-smica_2048_R3.00_hm1.fits",
          "SMICA half 2": "COM_CMB_IQU-smica_2048_R3.00_hm2.fits"}


def cmd_read():
    """R2b step 2: the real sky, read once by the frozen code."""
    cfg = settings(False)
    commit, digest = frozen()
    if subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", commit, "--", "cmb_analysis", "experiments"]).returncode != 0:
        sys.exit("the code has changed since the freeze: refusing")
    state = stage_state()
    if state["dirty"]:
        sys.exit("the tree is not clean: refusing")
    if RESULT.exists():
        sys.exit("the real sky has been read already: refusing")
    if not REPRO.exists():
        sys.exit("the reproductions (step 1) come first: refusing")
    if null_digest(cfg) != digest:
        sys.exit("the null is not the frozen one: refusing")
    if (cfg["out"] / "null-statistics.npz").read_bytes() != (RESULT.parent / "null-statistics.npz").read_bytes():
        sys.exit("the null's A± are not the ones recorded in docs/data/rings/r2/null-statistics.npz: refusing")
    checked("COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits")
    check_inputs()
    started = time.time()
    mk = masks(False)
    res = reading(cfg, mk, read_map("COM_CMB_IQU-smica_2048_R3.00_full.fits"),
                  {k: (lambda v=v: read_map(v)) for k, v in OTHERS.items()})
    res.update({"what": "R2b: Planck 2018 SMICA, read once by the frozen code (docs/prereg/r2.md, docs/freeze-rings.md)",
                "frozen commit": commit, "the null's statistics, SHA-256": digest, "state": state,
                "seconds": round(time.time() - started, 1)})
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    RESULT.write_text(json.dumps(res, indent=1) + "\n")
    say("written:", RESULT)
    say("decision:", json.dumps(res["decision"]))


def cmd_standin(seed, smoke=False):
    """The reading's code path on a stand-in: a generator sky on a building seed in place of the real one, its
    'others' the same sky with fresh noise. Reads nothing of the real sky; writes to data/derived, not docs."""
    cfg = settings(smoke)
    mk = masks(smoke)
    m = lensed.lensed_sky(seed, "project", 1.0, noise="uneven")
    res = reading(cfg, mk, m, {"fresh noise": lambda: lensed.lensed_sky(seed, "project", 1.0, noise=None)
                                               + lensed.noise_map(seed + 1, "uneven")})
    out = cfg["out"] / f"standin-{seed}.json"
    out.write_text(json.dumps(res, indent=1) + "\n")
    say("stand-in decision:", json.dumps(res["decision"]))
    say("written:", out)


# --- R2b step 1: the claims' own numbers on their own maps (reported, deciding nothing) -----------------------------

REPRO = ROOT / "docs" / "data" / "rings" / "r2" / "reproduce.json"
PLA = "https://pla.esac.esa.int/pla/aio/product-action?MAP.MAP_ID="
IRSA2 = "https://irsa.ipac.caltech.edu/data/Planck/release_2/"
REPRO_FILES = {   # name: (file, where it is fetched from, where its size is read)
    "WMAP W, 7-year": ("wmap_band_imap_r9_7yr_W_v4.fits", "https://lambda.gsfc.nasa.gov/data/map/dr4/skymaps/7yr/raw/wmap_band_imap_r9_7yr_W_v4.fits", None),
    "Commander 2015": ("COM_CMB_IQU-commander-field-Int_2048_R2.01_full.fits", PLA, IRSA2 + "all-sky-maps/maps/component-maps/cmb/"),
    "SMICA 2015": ("COM_CMB_IQU-smica-field-Int_2048_R2.01_full.fits", PLA, IRSA2 + "all-sky-maps/maps/component-maps/cmb/"),
    "70 GHz 2015": ("LFI_SkyMap_070_1024_R2.01_full.fits", PLA, IRSA2 + "all-sky-maps/maps/"),
}
DCS_THEIRS = {"WMAP W, 7-year": 228, "Commander 2015": 166}        # DeAbreu et al. 2015, p. 3 (their WMAP map: 7-year W)
AMN_THEIRS = {   # An et al. 2018, table 2 (the theoretical spectrum): A+ and A- percentages at γ = 0.10 ... 0.34
    "70 GHz 2015": ([46.4, 2.6, 31.7, 33.4, 74.8, 45.1, 44.1], [57.7, 99.2, 73.3, 19.8, 50.6, 43.0, 94.9]),
    "SMICA 2015": ([45.4, 3.2, 33.2, 42.5, 86.5, 49.2, 54.9], [54.7, 99.1, 72.6, 13.5, 41.4, 48.4, 94.1])}
AMN_KIND = {"70 GHz 2015": (13.0, (8_201, 8_400)), "SMICA 2015": (5.0, (8_401, 8_600))}   # their beams; building seeds


def fetch(name):
    """A file for the reproductions, fetched once to data/raw and kept only at the size its server or IRSA reports."""
    f, src, sizes = REPRO_FILES[name]
    path = ROOT / "data" / "raw" / f
    url = src if src.endswith(".fits") else src + f
    head = subprocess.run(["curl", "-sI", "-L", "-m", "60", (sizes + f) if sizes else url], capture_output=True, text=True).stdout
    want = [ln.split(":")[1].strip() for ln in head.splitlines() if ln.lower().startswith("content-length")]
    want = int(want[-1]) if want else None
    if not (path.exists() and want and path.stat().st_size == want):
        subprocess.run(["curl", "-sS", "-L", "--fail", "--retry", "3", "-m", "3600", "-o", str(path) + ".part", url], check=True)
        if want is None or (path.parent / (f + ".part")).stat().st_size != want:
            raise SystemExit(f"{f}: not the size reported ({want})")
        (path.parent / (f + ".part")).rename(path)
    import hashlib
    return path, hashlib.sha256(path.read_bytes()).hexdigest(), want


def map_in_uk(path):
    from astropy.io import fits
    with fits.open(path) as h:
        unit = (h[1].header.get("TUNIT1") or "").strip().lower()
    m = hp.read_map(path, field=0, dtype=np.float64)
    scale = {"mk": 1e3, "k": 1e6, "k_cmb": 1e6, "kcmb": 1e6}.get(unit.replace(" ", ""), None)
    if scale is None:
        raise SystemExit(f"{path.name}: unit {unit!r} not known")
    return m * scale


def dcs_count(cfg, mk, m):
    """DeAbreu et al.'s count on a map as they read it: monopole and dipole of |b| >= 20° taken away, 20′ more (and
    Nside 512's pixel window if the map is finer), Nside 512, only |b| < 20° cut, every ring read."""
    nside = hp.npix2nside(m.size)
    m = minus_dipole_everywhere(m, np.abs(rings.latitude(nside)) >= rings.CIRCLE_LEAST_B)
    w = hp.gauss_beam(np.radians(20 / 60), lmax=LMAX_W)
    if nside > rings.CIRCLE_NSIDE:
        w = w * hp.pixwin(rings.CIRCLE_NSIDE)[: LMAX_W + 1]
    c = hp.alm2map(hp.almxfl(hp.map2alm(m, lmax=LMAX_W, iter=1), w), rings.CIRCLE_NSIDE, lmax=LMAX_W)
    ma = mk["keep_a"].astype(np.float64)
    st, stt, call = cached_sums(cfg, "circles", np.stack([c * ma, ma], axis=1), mk["circ_vec"].shape[1], squares=True)
    return circle_counts(st[:, :, 0], stt[:, :, 0], st[:, :, 1].round().astype(np.int64), call, 0.0)


def amn_map(m, keep2048):
    """An et al.'s map: monopole and dipole of the common mask's kept sky taken away, multipoles above 1,500 cut,
    Nside 1024 (from 2048 by averaging, as theirs; a map already at 1024 is made there)."""
    nside = hp.npix2nside(m.size)
    keep = keep2048 if nside == 2048 else hp.ud_grade(keep2048.astype(np.float64), nside) > 0.9999
    alm = hp.map2alm(minus_dipole_everywhere(m, keep), lmax=rings.AMN_LMAX, iter=1)
    return to_1024_from(alm, nside)


def to_1024_from(alm, nside):
    if nside == 2048:
        return hp.ud_grade(hp.alm2map(alm, 2048, lmax=rings.AMN_LMAX), rings.AMN_NSIDE)
    return hp.alm2map(alm, rings.AMN_NSIDE, lmax=rings.AMN_LMAX)


def ring_type_I(cfg, mk, maps, n=None):
    """I (K, C, 7) of the maps under the ring-type mask. `maps` may yield them one at a time (`n` of them): each goes
    straight into the one array the sums read, so that no second copy of them is held."""
    krt = mk["keep_rt"].astype(np.float64)
    n = len(maps) if n is None else n
    cols = np.empty((krt.size, n + 1))
    k = -1
    for k, x in enumerate(maps):
        np.multiply(x, krt, out=cols[:, k])
    if k != n - 1:
        raise RuntimeError(f"{k + 1} maps given, not {n}")
    cols[:, -1] = krt
    st, _, _ = cached_sums(cfg, "ringtype", cols, mk["rt_vec"].shape[1])
    return np.stack([differences(st[:, :, k], st[:, :, -1]) for k in range(n)])      # (K, C, 7)


def amn_kind_I(cfg, mk, beam_arcmin, seeds, per=25):
    """I of skies made An et al.'s way: the theoretical spectrum, their beam, ℓ <= 1,500, Nside 2048 brought to 1024."""
    from cmb_analysis import inputs
    from experiments import rings0
    cl = inputs.model_strength(rings.AMN_LMAX) * hp.gauss_beam(np.radians(beam_arcmin / 60), lmax=rings.AMN_LMAX) ** 2
    out = []
    for i in range(0, len(seeds), per):
        batch = seeds[i:i + per]
        out.append(ring_type_I(cfg, mk, (to_1024_from(rings0.gaussian_alm(s, cl, rings.AMN_LMAX), 2048) for s in batch),
                               len(batch)))
        say(f"An et al.'s kind at {beam_arcmin}′: skies {seeds[i]} to {seeds[min(i + per, len(seeds)) - 1]}")
    return np.concatenate(out)


def amn_ranks(i_real, i_kind):
    """An et al.'s percentages: the share of their kind of sky with A below the real map's, A+ and A- at each γ,
    every sky judged by F from their kind (their own each by the others)."""
    hk, hr = hats(i_kind), hats(i_real[None])
    plus, minus = rings.ring_type_statistics(hr, hk)
    kp, km = rings.ring_type_statistics(hk, hk, leave_out=True)
    return ([float(100 * np.mean(kp[:, g] < plus[0, g])) for g in range(len(rings.GAMMAS))],
            [float(100 * np.mean(km[:, g] < minus[0, g])) for g in range(len(rings.GAMMAS))])


def reproductions(cfg, mk, maps, kind_seeds):
    """`maps`: {name: map in µK} for the four maps; `kind_seeds`: {name: seeds} for An et al.'s kind."""
    res = {"DeAbreu et al.'s count (at least three low rings, and four)": {}, "An et al.'s percentages": {}}
    for name in DCS_THEIRS:
        n3, n4 = dcs_count(cfg, mk, maps[name])
        res["DeAbreu et al.'s count (at least three low rings, and four)"][name] = {"here": [n3, n4], "theirs (three)": DCS_THEIRS[name]}
    for name, (beam, _) in AMN_KIND.items():
        i_real = ring_type_I(cfg, mk, [amn_map(maps[name], mk["keep"])])[0]
        plus, minus = amn_ranks(i_real, amn_kind_I(cfg, mk, beam, kind_seeds[name]))
        res["An et al.'s percentages"][name] = {"gamma": list(rings.GAMMAS), "A+ here": plus, "A- here": minus,
                                               "A+ theirs": AMN_THEIRS[name][0], "A- theirs": AMN_THEIRS[name][1],
                                               "their kind's skies": len(kind_seeds[name]), "beam, arcmin": beam}
    return res


def cmd_reproduce():
    """R2b step 1: after the freeze and the owner's go, before the registered reading."""
    cfg = settings(False)
    commit, digest = frozen()
    if subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", commit, "--", "cmb_analysis", "experiments"]).returncode != 0:
        sys.exit("the code has changed since the freeze: refusing")
    state = stage_state()
    if state["dirty"]:
        sys.exit("the tree is not clean: refusing")
    if REPRO.exists():
        sys.exit("the reproductions have been made already: refusing")
    check_inputs()
    started = time.time()
    files = {name: fetch(name) for name in REPRO_FILES}
    mk = masks(False)
    maps = {name: map_in_uk(path) for name, (path, _, _) in files.items()}
    res = reproductions(cfg, mk, maps, {name: list(range(a, b + 1)) for name, (_, (a, b)) in AMN_KIND.items()})
    res.update({"what": "R2b step 1 (docs/prereg/r2.md §2): the claims' own numbers on their own maps, reported and deciding nothing",
                "files": {name: {"file": REPRO_FILES[name][0], "bytes": b, "sha256": sha} for name, (_, sha, b) in files.items()},
                "frozen commit": commit, "state": state, "seconds": round(time.time() - started, 1)})
    REPRO.parent.mkdir(parents=True, exist_ok=True)
    REPRO.write_text(json.dumps(res, indent=1) + "\n")
    say("written:", REPRO)


def cmd_reproduce_standin(smoke):
    """The reproductions' code path on stand-ins: generator skies in place of the four maps (WMAP's at Nside 512),
    four of An et al.'s kind for each blur. Reads nothing of the real sky."""
    cfg = settings(smoke)
    mk = masks(smoke)
    sky = lensed.lensed_sky(5, "project", 1.0, noise="uneven")
    maps = {"WMAP W, 7-year": hp.ud_grade(sky, 512), "Commander 2015": sky, "SMICA 2015": sky, "70 GHz 2015": hp.ud_grade(sky, 1024)}
    res = reproductions(cfg, mk, maps, {"70 GHz 2015": list(range(9_001, 9_005)), "SMICA 2015": list(range(9_005, 9_009))})
    out = cfg["out"] / "reproduce-standin.json"
    out.write_text(json.dumps(res, indent=1) + "\n")
    say("written:", out)


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    part = next((a.split("=", 1)[1] if "=" in a else sys.argv[sys.argv.index(a) + 1] for a in sys.argv if a.startswith("--part")), "0/1")
    cmd = sys.argv[1]
    FORGET_GEOMETRY = cmd in ("read", "standin", "reproduce", "reproduce-standin")
    if cmd == "geometry":
        cmd_geometry(smoke, part)
    elif cmd == "null":
        cmd_null(smoke, part)
    elif cmd == "done":
        sys.exit(cmd_done(smoke))
    elif cmd == "judge-null":
        cmd_judge_null(smoke)
    elif cmd == "null-table":
        cmd_null_table()
    elif cmd == "read":
        cmd_read()
    elif cmd == "standin":
        cmd_standin(int(sys.argv[2]), smoke)
    elif cmd == "reproduce":
        cmd_reproduce()
    elif cmd == "reproduce-standin":
        cmd_reproduce_standin(smoke)
    else:
        sys.exit(f"unknown command {cmd}")
