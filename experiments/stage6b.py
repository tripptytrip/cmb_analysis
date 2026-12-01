"""Stage 6b: the checks on a candidate, and their pass rules (docs/prereg/stage6b.md).

    python -W error::RuntimeWarning -m experiments.stage6b beams           the maps' beam tables, from the files fetched
    python -W error::RuntimeWarning -m experiments.stage6b leftovers A.npz checks 1 to 4: k for every check, member and
                                                                           radius, from the real maps' differences
    python -W error::RuntimeWarning -m experiments.stage6b mask            check 5: the share of random places passing
    python -W error::RuntimeWarning -m experiments.stage6b passmaps A.npz  every check's verdict at every cell, for stage 7
    python -W error::RuntimeWarning -m experiments.stage6b planted A.npz   the rule's premise, checked by planting: a
                                                                           pattern through each map's own beam

A.npz holds the frozen spreads (stage 6a's set A). Only differences of maps are scored, and the 857 GHz map, which
holds no CMB a check could use; no candidate's score in SMICA, and no statistic of SMICA alone, is read.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import gzip
import hashlib
import io
import json
import sys
import tarfile
import time
from pathlib import Path

import healpy as hp
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from cmb_analysis import harness, manifest, points, shapes, working
from experiments import stage0, stage4, stage6
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
# Written on the local disk first (so that one command's output does not make the next one's tree unclean), and
# copied into docs/data/stage6/checks/ to be committed once all have run.
OUT = ROOT / "data" / "derived" / "working" / "stage6" / "checks"
BEAMS = ROOT / "data" / "derived" / "beams_6b.npz"
FROZEN = ROOT / "docs" / "data" / "stage6" / "run1" / "result.json"       # stage 6a's result: the frozen spreads' SHA-256
FINE, BANK_OF = base.FINE, base.BANK_OF
LOW_TOP = 256                     # maps too coarse for 20' are compared through the members reading to 256
LOW_STANDIN = "M4 edge1 low"      # how a candidate of a member reading to 1024 is read there
SHARE = 0.99                      # a true pattern passes each check 99 times in 100
LOCAL_DEG = 10.0                  # the leftovers' local spread: a Gaussian of 10 degrees (or the radius, if larger)
HOLE_DEG2, RIM_DEG, CLEAR = 1.0, 1.0, 0.70
say = base.say

# name: (file, column, to the map's units, beam, the grid's Nside)
MAPS = {
    "smica": ("COM_CMB_IQU-smica_2048_R3.00_full.fits", "I_STOKES", 1e6, "smica", 2048),
    "nilc": ("COM_CMB_IQU-nilc_2048_R3.00_full.fits", "I_STOKES", 1e6, "nilc", 2048),
    "sevem": ("COM_CMB_IQU-sevem_2048_R3.01_full.fits", "I_STOKES", 1e6, "sevem", 2048),
    "commander": ("COM_CMB_IQU-commander_2048_R3.00_full.fits", "I_STOKES", 1e6, "commander", 2048),
    "hm1": ("COM_CMB_IQU-smica_2048_R3.00_hm1.fits", "I_STOKES", 1e6, "smica", 2048),
    "hm2": ("COM_CMB_IQU-smica_2048_R3.00_hm2.fits", "I_STOKES", 1e6, "smica", 2048),
    "030": ("LFI_SkyMap_030_1024_R3.00_full.fits", "I_STOKES", 1e6, "030", 1024),
    "070": ("LFI_SkyMap_070_1024_R3.00_full.fits", "I_STOKES", 1e6, "070", 1024),
    "100": ("HFI_SkyMap_100_2048_R3.01_full.fits", "I_STOKES", 1e6, "100", 2048),
    "143": ("HFI_SkyMap_143_2048_R3.01_full.fits", "I_STOKES", 1e6, "143", 2048),
    "217": ("HFI_SkyMap_217_2048_R3.01_full.fits", "I_STOKES", 1e6, "217", 2048),
    "857": ("HFI_SkyMap_857_2048_R3.01_full.fits", "I_STOKES", 1.0, "857", 2048),
    "wmapV": ("wmap_band_forered_imap_r9_9yr_V_v5.fits", "TEMPERATURE", 1e3, "wmapV", 512),
    "wmapW": ("wmap_band_forered_imap_r9_9yr_W_v5.fits", "TEMPERATURE", 1e3, "wmapW", 512),
}
# check: (the map, the map it is compared with (None: read alone), read to 1024 or only to 256)
CHECKS = {
    "1 nilc": ("nilc", "smica", True), "1 sevem": ("sevem", "smica", True), "1 commander": ("commander", "smica", True),
    "2 halves": ("hm1", "hm2", True),
    "3 070": ("070", "smica", True), "3 100": ("100", "smica", True), "3 143": ("143", "smica", True),
    "3 217": ("217", "smica", True), "3 030": ("030", "smica", False), "3 857": ("857", None, True),
    "4 wmapV": ("wmapV", "smica", False), "4 wmapW": ("wmapW", "smica", False),
}


# ---------------------------------------------------------------- beams

def cmd_beams():
    """Each map's beam, multipoles 0 to 1535 (the finer map's limit), into one file on the local disk."""
    top = working.lmax_of(working.pair(FINE)[0])
    from astropy.io import fits
    beams = {}
    for name in ("smica", "nilc", "sevem", "commander"):
        with fits.open(RAW / MAPS[name][0]) as h:
            beams[name] = np.asarray(h[2].data["INT_BEAM"], dtype=np.float64)
    with fits.open(RAW / "LFI_RIMO_R3.31.fits") as h:
        for f in ("030", "070"):
            beams[f] = np.asarray(h[f"BEAMWF_{f}X{f}"].data["BL"], dtype=np.float64)
    # Planck's HFI beam file is a tar archive compressed twice.
    raw = gzip.decompress(gzip.decompress((RAW / "HFI_RIMO_BEAMS_R3.01.tar.gz").read_bytes()))
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for f in ("100", "143", "217", "857"):
            member = tar.extractfile(f"BeamWf_HFI_R3.01/Bl_T_R3.01_fullsky_{f}x{f}.fits")
            with fits.open(io.BytesIO(member.read())) as h:
                beams[f] = np.asarray(h[1].data["TEMPERATURE"], dtype=np.float64)
    # WMAP's band maps combine their detectors; each band's beam is taken as their detectors' beams averaged.
    for band, das in (("wmapV", ("V1", "V2")), ("wmapW", ("W1", "W2", "W3", "W4"))):
        tables = [np.loadtxt(RAW / f"wmap_ampl_bl_{da}_9yr_v5.txt", usecols=1) for da in das]
        n = min(len(t) for t in tables)
        beams[band] = np.mean([t[:n] for t in tables], axis=0)
    out = {}
    for name, b in beams.items():
        b = b[: top + 1]
        out[name] = np.concatenate([b, np.zeros(top + 1 - len(b))]) if len(b) < top + 1 else b
        say(f"{name}: beam at multipoles 256, 1024: {out[name][256]:.4f}, {out[name][1024]:.4f}")
    BEAMS.parent.mkdir(parents=True, exist_ok=True)
    np.savez(BEAMS, **out)


# ---------------------------------------------------------------- bringing a map down

def bring_down(m, keep_full, blur, nside_in, whole):
    """A map brought to the finer map for comparing maps. First to one blur over the whole sky, through its own beam
    and its own grid's pixels, so that the CMB (and a pattern in it) comes out the same in every map; then masked at
    full resolution, as the real sky is; then down to the finer map's grid. (Dividing a beam out after masking, as
    `harness.reduce_full` does for SMICA alone, magnifies what the mask's edge does to a pattern differently for each
    beam: planting found it, D15.) Pixels without a value are set to nothing first. A map not read to 1024 keeps
    nothing above multipole 256."""
    nside, fwhm = working.pair(FINE)
    lmax = working.lmax_of(nside)
    top = lmax if whole else LOW_TOP
    m = np.where(np.isfinite(m) & (np.abs(m) < 1e20), m, 0.0)
    b = np.array(blur[: top + 1], dtype=np.float64)
    b[:2] = 1.0
    one_blur = hp.gauss_beam(np.radians(fwhm / 60.0), lmax=top) / (b * hp.pixwin(nside_in, lmax=top))
    full = hp.alm2map(hp.almxfl(hp.map2alm(m, lmax=top, iter=3), one_blur), 2048, lmax=top)
    factor = hp.pixwin(nside, lmax=lmax)
    factor[top + 1:] = 0.0
    return working.rebuild(working.waves(working.masked(full, keep_full), lmax), lmax, factor, nside)


def read(name, keep_full):
    path, column, unit, beam, nside_in = MAPS[name]
    with np.load(BEAMS) as z:
        blur = z[beam]
    return stage0.column(RAW / path, column) * unit, blur, nside_in


def setup(spreads):
    stage4.configure(FINE, 1024, 512)
    every = stage4.build_methods()
    names = list(BANK_OF)
    M = {name: every[name] for name in names}
    searched = {name: harness.searched_by(M[name]) for name in names}
    with np.load(spreads) as z:
        arrays = {k: z[k] for k in z.files}
    frozen = json.loads(FROZEN.read_text())["frozen"]["spreads"]["sha256"]
    if stage6.spreads_digest(arrays, names) != frozen:
        sys.exit(f"{spreads} is not the spreads stage 6a froze (their SHA-256 differs)")
    sigma = {name: np.where(searched[name], arrays[f"sig {name}"].astype(np.float64), 1.0) for name in names}
    return M, names, searched, sigma


def scores(fine_map, M, names, sigma):
    alm = base.waves_of(fine_map)
    return {name: M[name].maps(alm[stage4.tag_of(name)]) / sigma[name] for name in names}


def local_ratio(dz_i, s, radius):
    """At one radius: the leftovers' local spread at every cell, and each searched cell's leftover over it."""
    fwhm = np.radians(max(LOCAL_DEG, radius))
    num = hp.smoothing(np.where(s, dz_i ** 2, 0.0), fwhm=fwhm, iter=1)
    den = hp.smoothing(s.astype(np.float64), fwhm=fwhm, iter=1)
    local = np.sqrt(np.clip(num, 0.0, None) / np.clip(den, 1e-9, None))
    return local, np.abs(dz_i[s]) / local[s]


def k_of(dz, searched, nside):
    """For each radius: k (the share SHARE of searched cells lie within k local spreads), the median local spread,
    and the share of searched cells within 3 local spreads."""
    rows = []
    for i, radius in enumerate(shapes.RADII):
        s = searched[i]
        local, ratio = local_ratio(dz[i], s, radius)
        rows.append({"k": float(np.quantile(ratio, SHARE, method="inverted_cdf")),
                     "median local spread": float(np.median(local[s])), "within 3": float(np.mean(ratio <= 3.0))})
    return rows


def cmd_passmaps(spreads):
    """For stage 7 (docs/freeze.md): every check's verdict at every searched cell, member and radius, from the same
    leftovers and the same rule as `leftovers` (whose k each must equal, to the last bit), and the mask check's from
    its rule as computed (mask.json). A candidate's checks are then read off these maps: they hold nothing of the
    CMB, so they can be frozen before the real sky is read."""
    started, state = time.time(), manifest.tree_state()
    M, names, searched, sigma = setup(spreads)
    keep_full = harness.full_mask(RAW / stage0.MASK)
    keep_hm = keep_full & (stage0.column(RAW / stage0.MISSING, "TMASK") > 0.5)
    before = json.loads((ROOT / "docs" / "data" / "stage6" / "checks" / "leftovers.json").read_text())["checks"]
    rim_most = {row["radius"]: row["rim band masked, at most"]
                for row in json.loads((ROOT / "docs" / "data" / "stage6" / "checks" / "mask.json").read_text())["rows"]}
    brought, arrays, summary = {}, {}, {}

    def down(name, whole):
        if (name, whole) not in brought:
            m, blur, nside_in = read(name, keep_full)
            brought[(name, whole)] = bring_down(m, keep_hm if name in ("hm1", "hm2") else keep_full, blur, nside_in, whole)
        return brought[(name, whole)]

    for check, (a, b, whole) in CHECKS.items():
        d = down(a, whole) - (down(b, whole) if b is not None else 0.0)
        members = names if whole else [n for n in names if stage4.tag_of(n) == "low"]
        dz = scores(d, M, members, sigma)
        for name in members:
            verdict = np.zeros(searched[name].shape, dtype=bool)
            for i, radius in enumerate(shapes.RADII):
                s = searched[name][i]
                _, ratio = local_ratio(dz[name][i], s, radius)
                k = float(np.quantile(ratio, SHARE, method="inverted_cdf"))
                if k != before[check][name][i]["k"]:
                    sys.exit(f"check {check}, {name}, {radius} degrees: k {k!r} is not the one computed before")
                verdict[i, np.flatnonzero(s)] = ratio <= k
            arrays[f"{check}|{name}"] = verdict
            summary.setdefault(check, {})[name] = [float(verdict[i][searched[name][i]].mean()) for i in range(len(shapes.RADII))]
        say(f"pass maps, check {check}: done")
    area = lambda r: 1.0 - np.cos(np.radians(r))
    for name in names:
        nside = M[name].nside
        cells = hp.vec2pix(256, *hp.pix2vec(nside, np.arange(hp.nside2npix(nside))))
        verdict = np.zeros(searched[name].shape, dtype=bool)
        for i, radius in enumerate(shapes.RADII):
            clear = clear_share(keep_full, radius)[cells]
            lo, hi = max(radius - RIM_DEG, 0.0), radius + RIM_DEG
            c_lo = clear_share(keep_full, lo)[cells] if lo > 0 else np.ones(cells.size)
            c_hi = clear_share(keep_full, hi)[cells]
            rim = (area(hi) * (1.0 - c_hi) - area(lo) * (1.0 - c_lo)) / (area(hi) - area(lo))
            verdict[i] = (clear >= CLEAR) & (rim <= rim_most[radius]) & searched[name][i]
        arrays[f"5 mask|{name}"] = verdict
        summary.setdefault("5 mask", {})[name] = [float(verdict[i][searched[name][i]].mean()) for i in range(len(shapes.RADII))]
    say("pass maps, the mask: done")
    keys = sorted(arrays)
    h = hashlib.sha256()
    for key in keys:
        h.update(key.encode())
        h.update(np.packbits(arrays[key]).tobytes())
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "passmaps.npz", **{key: np.packbits(arrays[key], axis=-1) for key in keys},
                        **{f"shape|{key}": np.array(arrays[key].shape) for key in keys})
    out = {"what": "stage 6b: every check's verdict at every searched cell, member and radius, for stage 7",
           "file": "data/derived/working/stage6/checks/passmaps.npz", "sha256 of the verdicts": h.hexdigest(),
           "every k equals the one computed before": True, "read for members reading to 1024, where a check reads only to 256": LOW_STANDIN,
           "share of searched cells passing": summary, "state": state, "seconds": round(time.time() - started, 1)}
    (OUT / "passmaps.json").write_text(json.dumps(base.for_json(out), indent=1) + "\n")
    say("written:", OUT / "passmaps.json")


def cmd_leftovers(spreads):
    started, state = time.time(), manifest.tree_state()
    M, names, searched, sigma = setup(spreads)
    keep_full = harness.full_mask(RAW / stage0.MASK)
    keep_hm = keep_full & (stage0.column(RAW / stage0.MISSING, "TMASK") > 0.5)
    brought = {}

    def down(name, whole):
        if (name, whole) not in brought:
            m, blur, nside_in = read(name, keep_full)
            keep = keep_hm if name in ("hm1", "hm2") else keep_full
            brought[(name, whole)] = bring_down(m, keep, blur, nside_in, whole)
            say(f"{name}: brought down{'' if whole else ' (to 256)'}")
        return brought[(name, whole)]

    result = {}
    for check, (a, b, whole) in CHECKS.items():
        d = down(a, whole) - (down(b, whole) if b is not None else 0.0)
        members = names if whole else [n for n in names if stage4.tag_of(n) == "low"]
        dz = scores(d, M, members, sigma)
        result[check] = {name: k_of(dz[name], searched[name], M[name].nside) for name in members}
        if not whole:
            result[check]["read for members reading to 1024 by"] = LOW_STANDIN
        say(f"check {check}: done")
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"what": "stage 6b, checks 1 to 4: the factor k each check allows, from the real maps' differences",
           "rule": {"share": SHARE, "local Gaussian, degrees": LOCAL_DEG, "maps read to 256 only": LOW_TOP},
           "radii": list(shapes.RADII), "spreads": str(spreads), "checks": result, "state": state,
           "seconds": round(time.time() - started, 1)}
    (OUT / "leftovers.json").write_text(json.dumps(base.for_json(out), indent=1) + "\n")
    say("written:", OUT / "leftovers.json")


# ---------------------------------------------------------------- check 5: the mask

def holes(keep_full, nside=512):
    """The common mask's small holes (point sources): connected masked regions of at most HOLE_DEG2, on a grid of
    Nside 512 where a pixel is masked if any of its full-resolution pixels is. Their centres and equal-area radii."""
    masked = hp.ud_grade((~keep_full).astype(np.float64), nside) > 0.0
    where = np.flatnonzero(masked)
    index = -np.ones(masked.size, dtype=np.int64)
    index[where] = np.arange(where.size)
    nbr = hp.get_all_neighbours(nside, where)                       # (8, n)
    rows, cols = [], []
    for k in range(8):
        j = nbr[k]
        ok = (j >= 0) & masked[np.where(j >= 0, j, 0)]
        rows.append(np.arange(where.size)[ok])
        cols.append(index[j[ok]])
    rows, cols = np.concatenate(rows), np.concatenate(cols)
    graph = coo_matrix((np.ones(rows.size), (rows, cols)), shape=(where.size, where.size))
    _, label = connected_components(graph, directed=False)
    counts = np.bincount(label)
    pixel_deg2 = hp.nside2pixarea(nside, degrees=True)
    small = np.flatnonzero(counts * pixel_deg2 <= HOLE_DEG2)
    sums = np.zeros((len(counts), 3))
    np.add.at(sums, label, np.array(hp.pix2vec(nside, where)).T)
    centres = sums[small] / np.linalg.norm(sums[small], axis=1, keepdims=True)
    return centres, np.sqrt(counts[small] * pixel_deg2 / np.pi), int(len(counts))


def clear_share(keep_full, radius, nside=256):
    """The share of each place's disk that the mask keeps, for every pixel of a grid: the kept sky averaged over a
    disk, by its multipoles."""
    keep = hp.ud_grade(keep_full.astype(np.float64), nside)
    lmax = 3 * nside - 1
    x = np.cos(np.radians(radius))
    p = np.array([np.ones_like(x), x] + [0.0] * (lmax + 1))[: lmax + 2]
    for l in range(1, lmax + 1):
        p[l + 1] = ((2 * l + 1) * x * p[l] - l * p[l - 1]) / (l + 1)
    ell = np.arange(lmax + 1)
    integral = np.empty(lmax + 1)
    integral[0] = 1.0 - x
    integral[1:] = (p[: lmax][: lmax] - p[2: lmax + 2])[: lmax] / (2 * ell[1:] + 1)
    window = integral / (1.0 - x)                                    # a disk's average, multipole by multipole
    return hp.alm2map(hp.almxfl(hp.map2alm(keep, lmax=lmax, iter=1), window), nside, lmax=lmax)


def cmd_mask(places=10_000, seed=6_301):
    """Check 5, as amended (docs/prereg/stage6b.md): the candidate's disk not hidden (at least 70% clear), and the
    masked share of the band within 1 degree of its rim no more than 99% of the not-hidden places show."""
    started, state = time.time(), manifest.tree_state()
    keep_full = harness.full_mask(RAW / stage0.MASK)
    _, _, regions = holes(keep_full)
    vec, _ = harness.places(seed, places)
    pix = hp.vec2pix(256, *vec.T)
    area = lambda r: 1.0 - np.cos(np.radians(r))              # a disk's area over 2 pi
    rows = []
    for radius in shapes.RADII:
        clear = clear_share(keep_full, radius)[pix]
        lo, hi = max(radius - RIM_DEG, 0.0), radius + RIM_DEG
        c_lo = clear_share(keep_full, lo)[pix] if lo > 0 else np.ones(places)
        c_hi = clear_share(keep_full, hi)[pix]
        rim_masked = (area(hi) * (1.0 - c_hi) - area(lo) * (1.0 - c_lo)) / (area(hi) - area(lo))
        shown = clear >= CLEAR
        most = float(np.quantile(rim_masked[shown], SHARE, method="inverted_cdf"))
        ok = shown & (rim_masked <= most)
        rows.append({"radius": radius, "not hidden": float(np.mean(shown)), "rim band masked, at most": most,
                     "pass, of those not hidden": float(np.mean(ok[shown])), "pass": float(np.mean(ok))})
        say(f"mask, {radius} degrees: {rows[-1]}")
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"what": "stage 6b, check 5 as amended: the mask's rule and the share of random places that pass", "places": places,
           "seed": seed, "rule": {"rim band, degrees either side": RIM_DEG, "clear at least": CLEAR, "share": SHARE},
           "masked regions": regions, "rows": rows, "state": state, "seconds": round(time.time() - started, 1)}
    (OUT / "mask.json").write_text(json.dumps(base.for_json(out), indent=1) + "\n")
    say("written:", OUT / "mask.json")


# ---------------------------------------------------------------- the rule's premise

def pattern_with_beam(shape, radius, centre, beam, nside, lmax=1535):
    """A pattern of strength 1 as a map with this beam and this grid would show it (to the finer map's limit)."""
    t = shapes.transform(shape, radius, lmax) * beam[: lmax + 1] * hp.pixwin(nside, lmax=lmax)
    t[:2] = 0.0
    theta, phi = hp.vec2ang(np.asarray(centre, dtype=np.float64)[None, :])
    lam = points.scaled_legendre(lmax, theta)[0]
    ell = np.repeat(np.arange(lmax + 1), np.arange(1, lmax + 2))
    m = np.concatenate([np.arange(l + 1) for l in range(lmax + 1)])
    alm = np.zeros(hp.Alm.getsize(lmax), dtype=np.complex128)
    alm[hp.Alm.getidx(lmax, ell, m)] = t[ell] * lam * np.exp(-1j * m * phi[0])
    return hp.alm2map(alm, nside, lmax=lmax)


def cmd_planted(spreads, seed=6_302):
    """The pass rule rests on a true pattern coming out the same in every map once each map's own beam is divided
    out. For each map a check compares, three patterns (a sharp disk of 5 degrees, a 1 degree edge of 10, a bump of
    20) at random places are made through that map's beam and through SMICA's, both brought down, and scored: how
    much of the pattern's own score is left in their difference."""
    started, state = time.time(), manifest.tree_state()
    M, names, searched, sigma = setup(spreads)
    keep_full = harness.full_mask(RAW / stage0.MASK)
    with np.load(BEAMS) as z:
        beams = {k: z[k] for k in z.files}
    vec, _ = harness.places(seed, 3)
    kinds = [("disk", 5), ("edge1", 10), ("bump", 20)]
    rows = {}
    for check, (a, b, whole) in CHECKS.items():
        if b != "smica":
            continue
        _, _, _, beam, nside_in = MAPS[a]
        members = names if whole else [n for n in names if stage4.tag_of(n) == "low"]
        worst = 0.0
        for (shape, radius), centre in zip(kinds, vec):
            ref = bring_down(pattern_with_beam(shape, radius, centre, beams["smica"], 2048), keep_full, beams["smica"], 2048, whole)
            got = bring_down(pattern_with_beam(shape, radius, centre, beams[beam], nside_in), keep_full, beams[beam], nside_in, whole)
            z_ref, z_diff = scores(ref, M, members, sigma), scores(got - ref, M, members, sigma)
            for name in members:
                own = float(np.max(np.abs(z_ref[name])[searched[name]]))
                worst = max(worst, float(np.max(np.abs(z_diff[name])[searched[name]])) / own)
        rows[check] = worst
        say(f"planted, check {check}: the most of a pattern's own score left in the difference: {worst:.2e}")
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"what": "stage 6b: a pattern through each map's beam and through SMICA's, brought down: what is left in the difference",
           "kinds": kinds, "seed": seed, "worst share of the pattern's score left": rows, "state": state,
           "seconds": round(time.time() - started, 1)}
    (OUT / "planted.json").write_text(json.dumps(base.for_json(out), indent=1) + "\n")
    say("written:", OUT / "planted.json")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "beams":
        cmd_beams()
    elif command == "leftovers" and len(sys.argv) == 3:
        cmd_leftovers(Path(sys.argv[2]))
    elif command == "mask":
        cmd_mask()
    elif command == "passmaps" and len(sys.argv) == 3:
        cmd_passmaps(Path(sys.argv[2]))
    elif command == "planted" and len(sys.argv) == 3:
        cmd_planted(Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
