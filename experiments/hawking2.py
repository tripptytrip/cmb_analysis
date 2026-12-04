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

    python -W error::RuntimeWarning -m experiments.hawking2 read             (H2b: the real sky, once)
    python -W error::RuntimeWarning -m experiments.hawking2 read --smoke     (a spent simulated sky in its place)

`read`: the real sky's map read once by the frozen code (docs/freeze-hawking.md): it refuses to run if the tree is not
clean, if any code has changed since the frozen commit, if it has run before, or if a map is not the file recorded in
data/SOURCES.tsv. The decision (§7), and everything §8 reports. With --smoke nothing real is read: Planck's spent
realization 2, with noise, stands in for SMICA, and copies of it with fresh noise for the check maps.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import harness, hawking, manifest, skies
from experiments import hawking1, stage0
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SIMS = Path(os.environ.get("CMB_SIMS", "/media/michael/expansion/cmb-collisions-sims/raw"))
DOCS = ROOT / "docs" / "data" / "hawking" / "h2"
REALIZATIONS = (300, 999)
UNAVAILABLE = {970}                              # ESA's archive refuses this one (401); amendment 1 of the preregistration
NOISE_SEED_OFFSET = 84_701                       # realization r's noise: seed 84,701 + r (85,001 to 85,700)
DIRECTIONS = 22_002                              # §3: what the rule gives on the common mask
DISC_KEPT = 0.99                                 # the 0.08 rad disc at least this much kept
ANNULUS_KEPT = 0.90                              # an annulus counts only if at least this much kept
N1 = (1.60, 1.69)                                # §6
CLAIM = ((0.01, 0.02), (0.01, 0.03))             # the claim's two annuli
BATCH = 5
FREEZE = ROOT / "docs" / "freeze-hawking.md"
SOURCES = ROOT / "data" / "SOURCES.tsv"
P_THRESHOLD = 0.05                               # §7, the owner's choice
TOP = 5                                          # §8: the real sky's most significant points at each annulus reported
NAMED = {"(2.219, 0.012)": (2.219, 0.012), "(0.204, 2.405)": (0.204, 2.405)}   # the points both papers name, (theta, phi)
REPLY = {"A- at (0.01, 0.02)": 8.46, "A- at (0.01, 0.03)": 6.25}
SAME_BLUR = {  # §8: maps with SMICA's blur, compared with SMICA as they are: name -> (file, mask)
    "NILC": ("COM_CMB_IQU-nilc_2048_R3.00_full.fits", "common"),
    "SEVEM": ("COM_CMB_IQU-sevem_2048_R3.01_full.fits", "common"),
    "Commander": ("COM_CMB_IQU-commander_2048_R3.00_full.fits", "common"),
    "SMICA's first half": (stage0.HALVES[0], "halves"),
    "SMICA's second half": (stage0.HALVES[1], "halves"),
}
FREQUENCY = {  # §8: name -> (file, its grid, a Gaussian blur a little coarser than its own beam, arcmin, the highest multipole read)
    "70 GHz": ("LFI_SkyMap_070_1024_R3.00_full.fits", 1024, 14.0, 2048),
    "143 GHz": ("HFI_SkyMap_143_2048_R3.01_full.fits", 2048, 8.0, 4000),
    "217 GHz": ("HFI_SkyMap_217_2048_R3.01_full.fits", 2048, 6.0, 4000),
}
WAIT_HOURS = 12.0                                # how long `null` waits without a new realization arriving


def settings(smoke):
    if smoke:
        return {"realizations": (0, 1), "seed offset": 1, "directions every": 97,
                "out": ROOT / "data" / "derived" / "working" / "hawking2-smoke"}
    return {"realizations": REALIZATIONS, "seed offset": NOISE_SEED_OFFSET, "directions every": 1,
            "out": ROOT / "data" / "derived" / "working" / "hawking2"}


def realizations(cfg):
    """The null's realizations, in order: those in the range that the archive gives."""
    first, last = cfg["realizations"]
    return [r for r in range(first, last + 1) if r not in UNAVAILABLE]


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
    todo = [r for r in realizations(cfg) if not (out / "null" / f"{r}.npy").exists()]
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
    reals = realizations(cfg)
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


# ---------------------------------------------------------------- H2b: the real sky, once

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def recorded_sha(name):
    for line in SOURCES.read_text().splitlines()[1:]:
        cols = line.split("\t")
        if cols[0] == name:
            return cols[2]
    raise KeyError(name)


def frozen():
    """The frozen commit, and the null's digest, as docs/freeze-hawking.md names them."""
    text = FREEZE.read_text()
    commit = re.search(r"\*\*Frozen at commit\*\* `([0-9a-f]{7,40})`", text)
    digest = re.search(r"\*\*The null's slopes, SHA-256\*\* `([0-9a-f]{64})`", text)
    if not commit or not digest:
        sys.exit("docs/freeze-hawking.md names no frozen commit or no digest of the null")
    return commit.group(1), digest.group(1)


def beam(name, lmax):
    """A map's beam, multipoles 0 to lmax: SMICA's own table, or Planck's for a frequency."""
    from astropy.io import fits
    if name == "SMICA":
        with fits.open(RAW / stage0.SMICA) as h:
            b = np.asarray(h[2].data["INT_BEAM"], dtype=np.float64)
    elif name == "70 GHz":
        with fits.open(RAW / "LFI_RIMO_R3.31.fits") as h:
            b = np.asarray(h["BEAMWF_070X070"].data["BL"], dtype=np.float64)
    else:
        f = name.split()[0]
        raw = gzip.decompress(gzip.decompress((RAW / "HFI_RIMO_BEAMS_R3.01.tar.gz").read_bytes()))
        with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
            from astropy.io import fits as fits2
            with fits2.open(io.BytesIO(tar.extractfile(f"BeamWf_HFI_R3.01/Bl_T_R3.01_fullsky_{f}x{f}.fits").read())) as h:
                b = np.asarray(h[1].data["TEMPERATURE"], dtype=np.float64)
    if b.size < lmax + 1:
        sys.exit(f"{name}'s beam stops at multipole {b.size - 1}, below {lmax}")
    return b[: lmax + 1]


def to_blur(m, own_beam, fwhm_arcmin, lmax):
    """A map brought to a Gaussian blur over the whole sky, before any mask (D15's lesson), on the full grid: its waves
    read on its own grid, its own beam and pixels divided out, the Gaussian and the full grid's pixels put in."""
    nside_in = hp.npix2nside(m.size)
    m = np.where(np.isfinite(m) & (np.abs(m) < 1e20), m, 0.0)
    b = own_beam.copy()
    b[:2] = 1.0
    factor = hp.gauss_beam(np.radians(fwhm_arcmin / 60.0), lmax=lmax) * hp.pixwin(2048, lmax=lmax)[: lmax + 1] / (b * hp.pixwin(nside_in, lmax=lmax)[: lmax + 1])
    return hp.alm2map(hp.almxfl(hp.map2alm(m, lmax=lmax, iter=3), factor), 2048, lmax=lmax)


class Maps:
    """The real maps, or for the smoke test stand-ins that read nothing real."""

    def __init__(self, smoke, keep):
        self.smoke, self.keep, self.inputs = smoke, keep, {}
        if smoke:
            self.base = base.read_sim(SIMS / base.sim_name("cmb", 2)) + hp.alm2map(skies.full_waves(3, sky=False), 2048, lmax=skies.FULL_LMAX)

    def column(self, name, file, column="I_STOKES"):
        if self.smoke:
            k = 10 + len(self.inputs)
            self.inputs[name] = "stand-in"
            return self.base + hp.alm2map(skies.full_waves(k, sky=False), 2048, lmax=skies.FULL_LMAX) * 0.3
        got = sha256_file(RAW / file)
        if got != recorded_sha(file):
            sys.exit(f"{file} is not the file recorded in data/SOURCES.tsv")
        self.inputs[name] = got
        return stage0.column(RAW / file, column) * 1e6


def p_value(real, null):
    """(1 + the number of null skies at least the real sky's) / (their number + 1)."""
    return float((1 + np.sum(np.asarray(null) >= real)) / (len(null) + 1))


def place(pix):
    theta, phi = hp.pix2ang(hawking.DIRECTION_NSIDE, int(pix))
    return {"pixel": int(pix), "theta, phi": [round(float(theta), 4), round(float(phi), 4)],
            "l, b (deg)": [round(float(np.degrees(phi)), 2), round(90.0 - float(np.degrees(theta)), 2)]}


def cmd_read(smoke):
    cfg = settings(smoke)
    out = cfg["out"]
    started, state = time.time(), manifest.tree_state()
    result_path = (out / "read-smoke.json") if smoke else (DOCS / "result.json")
    if not smoke:
        if state["dirty"]:
            sys.exit("the tree is not clean: commit first")
        commit, digest_frozen = frozen()
        if subprocess.run(["git", "diff", "--quiet", commit, "HEAD", "--", "experiments", "cmb_analysis"], cwd=ROOT).returncode:
            sys.exit(f"code has changed since the frozen commit {commit}: H2b runs only the frozen code")
        if result_path.exists():
            sys.exit(f"H2b has been made already: {result_path}. The real sky is read once.")
    keep = common_mask()
    dirs = np.load(out / "directions.npy")
    scales = hawking.scale_radians()
    S = len(scales)
    reals, null_a, digest = load_null(cfg)
    if not smoke and digest != digest_frozen:
        sys.exit("the null's slopes are not the ones frozen")
    with np.load(out / "null-statistics.npz") as z:
        null_plus, null_minus, sigma, null_lowest = z["plus"], z["minus"], z["sigma"], z["lowest"]
    maps = Maps(smoke, keep)
    smica_raw = maps.column("SMICA", stage0.SMICA)
    if not smoke:
        mask_sha = sha256_file(RAW / stage0.MASK)
        if mask_sha != recorded_sha(stage0.MASK):
            sys.exit(f"{stage0.MASK} is not the file recorded in data/SOURCES.tsv")
        maps.inputs["the common mask"] = mask_sha
    sky = without_dipole(smica_raw, keep)
    a, _ = hawking.slopes(hawking.ring_sums(sky, keep, dirs, chunk=256), least_kept=ANNULUS_KEPT)
    a = a[:, :, 0]

    # the statistics and their probabilities (§3, §5, §7)
    plus, minus = np.empty(S), np.empty(S)
    for s in range(S):
        reference = hawking.Reference([null_a[:, :, s].ravel()])
        plus[s], minus[s] = hawking.tail_statistics(*reference.tails(0, a[:, s]))
    marg, claim = float(minus.max()), float(claim_statistic(minus, scales))
    p_marg = p_value(marg, hawking.marginalised(null_minus))
    p_claim = p_value(claim, claim_statistic(null_minus, scales))
    p_plus = p_value(float(plus.max()), hawking.marginalised(null_plus))
    verdict = lambda p: "this test finds an excess" if p <= P_THRESHOLD else "this test finds no excess"
    result = {"what": "Hawking points H2b: the real sky, read once by the frozen code (docs/prereg/hawking-h2.md, docs/freeze-hawking.md)",
              "registered": not smoke, "inputs": {**maps.inputs, "frozen commit": None if smoke else commit, "the null's slopes, SHA-256": digest},
              "null skies": len(reals), "directions": int(dirs.size),
              "the decision": {"marginalised A-": marg, "its p": p_marg, "the primary test": verdict(p_marg),
                               "the claim's statistic (the larger A- at its two annuli)": claim, "its p": p_claim, "the claim's reading": verdict(p_claim),
                               "threshold": P_THRESHOLD, "the conventional 3 sigma, for comparison": 0.0027},
              "reported": {"marginalised A+": float(plus.max()), "its p": p_plus,
                           "annulus giving the marginalised A-": scales[int(np.argmax(minus))],
                           "by annulus": [{"annulus": scales[s], "A-": float(minus[s]), "p": p_value(minus[s], null_minus[:, s]),
                                           "A+": float(plus[s]), "p of A+": p_value(plus[s], null_plus[:, s])} for s in range(S)]}}
    say(f"marginalised A- {marg:.3f}, p {p_marg:.4f}: {verdict(p_marg)}; the claim's statistic {claim:.3f}, p {p_claim:.4f}: {verdict(p_claim)}")

    # the most significant points (§8)
    focus = sorted({int(np.argmax(minus)), scales.index((0.01, 0.02)), scales.index((0.01, 0.03))})
    points = {}
    top_rows = set()
    for s in focus:
        ahat = a[:, s] / sigma[s]
        good = np.flatnonzero(np.isfinite(ahat))
        order = good[np.argsort(ahat[good])[:TOP]]
        top_rows.update(order.tolist())
        points[str(scales[s])] = {"lowest: share of null skies whose lowest is lower": float(np.mean(null_lowest[:, s] < ahat[order[0]])),
                                  "points": [{**place(dirs[i]), "normalised slope": float(ahat[i])} for i in order]}
    named_pix = [hp.ang2pix(hawking.DIRECTION_NSIDE, t, f) for t, f in NAMED.values()]
    an, kn = hawking.slopes(hawking.ring_sums(sky, keep, named_pix))
    named = {}
    for k, (name, pix) in enumerate(zip(NAMED, named_pix)):
        named[name] = {**place(pix), "among the directions": bool(pix in set(dirs.tolist())),
                       "at (0.01, 0.02)": {"normalised slope": float(an[k, scales.index((0.01, 0.02)), 0] / sigma[scales.index((0.01, 0.02))]),
                                           "kept share": float(kn[k, scales.index((0.01, 0.02))])},
                       "at (0.01, 0.03)": {"normalised slope": float(an[k, scales.index((0.01, 0.03)), 0] / sigma[scales.index((0.01, 0.03))]),
                                           "kept share": float(kn[k, scales.index((0.01, 0.03))])}}
    result["reported"]["the most significant points"] = points
    result["reported"]["the points both papers name"] = named
    for s in focus:
        say(f"at {scales[s]}: lowest normalised slopes " + ", ".join(f"{q['normalised slope']:.2f} at l,b {q['l, b (deg)']}" for q in points[str(scales[s])]["points"]))

    # the checks on those points (§8)
    rows = sorted(top_rows)
    checks = {}
    if smoke:
        keep_halves = keep
    else:
        missing_sha = sha256_file(RAW / stage0.MISSING)
        if missing_sha != recorded_sha(stage0.MISSING):
            sys.exit(f"{stage0.MISSING} is not the file recorded in data/SOURCES.tsv")
        maps.inputs["the half-missions' missing pixels"] = missing_sha
        keep_halves = keep & (stage0.column(RAW / stage0.MISSING, "TMASK") > 0.5)
    groups = {"common": keep, "halves": keep_halves}
    for group, kg in groups.items():
        names = [n for n, (_, g) in SAME_BLUR.items() if g == group]
        cols = [without_dipole(smica_raw, kg)] + [without_dipole(maps.column(n, SAME_BLUR[n][0]), kg) for n in names]
        ag, _ = hawking.slopes(hawking.ring_sums(np.stack(cols, axis=1), kg, dirs, chunk=256), least_kept=ANNULUS_KEPT)
        for j, n in enumerate(names):
            checks[n] = check_rows(ag[:, :, 0], ag[:, :, j + 1], rows, focus, dirs, scales)
        del cols, ag
    for n, (file, _, fwhm, lmax) in FREQUENCY.items():
        m = maps.column(n, file)
        own = beam("SMICA", lmax) if smoke else beam(n, lmax)          # a stand-in has SMICA's blur
        pair = [without_dipole(to_blur(smica_raw, beam("SMICA", lmax), fwhm, lmax), keep),
                without_dipole(to_blur(m, own, fwhm, lmax), keep)]
        ag, _ = hawking.slopes(hawking.ring_sums(np.stack(pair, axis=1), keep, dirs, chunk=256), least_kept=ANNULUS_KEPT)
        checks[n] = {**check_rows(ag[:, :, 0], ag[:, :, 1], rows, focus, dirs, scales), "both brought to a Gaussian of, arcmin": fwhm}
        del pair, ag, m
    result["reported"]["the checks on the points"] = checks
    result["inputs"].update(maps.inputs)                     # every map read, with its SHA-256

    # the reply's setting, repeated (§8): SMICA's own mask, all directions and the other reading, F from H1's 200 skies
    result["reported"]["the reply's setting, repeated"] = reply_setting(smica_raw, smoke)
    result["state"], result["seconds"] = state, round(time.time() - started, 1)
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(result, indent=1) + "\n")
    say("written:", result_path)


def check_rows(a_smica, a_map, rows, focus, dirs, scales):
    """For each point and focus annulus: the map's slope minus SMICA's, in units of the spread of that difference over
    all directions."""
    out = {}
    for s in focus:
        d = a_map[:, s] - a_smica[:, s]
        spread = float(np.std(d[np.isfinite(d)]))
        out[str(scales[s])] = {"spread of the difference over all directions, uK/rad": spread,
                               "points": {str(int(dirs[i])): (float(d[i] / spread) if np.isfinite(d[i]) else None) for i in rows}}
    return out


def reply_setting(smica_raw, smoke):
    """The reply's setting on the real sky (reported, deciding nothing): SMICA's own mask, the mean of its kept pixels
    taken away (as H1's skies), all directions (the rule as written) and the other reading, F from H1's 200 skies of the
    reply's kind under SMICA's mask."""
    h1 = hawking1.settings(smoke)
    keep_s = hawking1.masks()["smica"]
    with np.load(h1["out"] / "directions.npz") as z:
        dirs, share = z["dirs"], z["masked share, smica"]
    seeds = list(range(h1["seeds"][0], h1["seeds"][1] + 1))
    ref = np.empty((len(seeds), dirs.size, 52), dtype=np.float32)
    digest = hashlib.sha256()
    for i, seed in enumerate(seeds):
        with np.load(h1["out"] / "slopes" / f"{seed}.npz") as z:
            ref[i] = z["reply's kind, SMICA's mask"]
        digest.update(ref[i].tobytes())
    sky = smica_raw - smica_raw[keep_s].mean()
    a, _ = hawking.slopes(hawking.ring_sums(sky, keep_s, dirs, chunk=256))
    a = a[:, :, 0]
    scales = hawking.scale_radians()
    i12, i13 = scales.index((0.01, 0.02)), scales.index((0.01, 0.03))
    out = {"H1's skies, SHA-256 in order": digest.hexdigest(), "the reply's numbers": REPLY}
    for rule, most in (("as written: every direction", 0.99), ("the other reading: disc at most 1% masked", 0.01)):
        sel = share <= most
        minus = np.empty(52)
        for s in range(52):
            reference = hawking.Reference([ref[:, sel, s].ravel()])
            minus[s] = hawking.tail_statistics(*reference.tails(0, a[sel, s]))[1]
        sig = float(np.nanstd(ref[:, :, i12]))
        ahat = a[sel, i12] / sig
        good = np.flatnonzero(np.isfinite(ahat))
        two = good[np.argsort(ahat[good])[:2]]
        out[rule] = {"directions": int(sel.sum()), "A- at (0.01, 0.02)": float(minus[i12]), "A- at (0.01, 0.03)": float(minus[i13]),
                     "marginalised A-": float(minus.max()),
                     "two most significant points at (0.01, 0.02)": [{**place(dirs[sel][i]), "normalised slope": float(ahat[i])} for i in two]}
        say(f"reply's setting, {rule}: A-(0.01,0.02) {minus[i12]:.2f}, A-(0.01,0.03) {minus[i13]:.2f}, marginalised {minus.max():.2f}; "
            f"points " + ", ".join(f"{q['normalised slope']:.2f} at {q['theta, phi']}" for q in out[rule]["two most significant points at (0.01, 0.02)"]))
    return out


if __name__ == "__main__":
    smoke = "--smoke" in sys.argv
    {"directions": cmd_directions, "null": cmd_null, "check": cmd_check, "read": cmd_read}[sys.argv[1]](smoke)
