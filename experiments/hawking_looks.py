"""Hawking points: robustness looks after H2b (D33). Outside the registration; they claim nothing.

    python -W error::RuntimeWarning -m experiments.hawking_looks real     the real sky's slopes again, checked against D32
    python -W error::RuntimeWarning -m experiments.hawking_looks drop     R1: without the strongest spots
    python -W error::RuntimeWarning -m experiments.hawking_looks bulk     R4: the null in the bulk
    python -W error::RuntimeWarning -m experiments.hawking_looks noise    R2: Planck's own noise (slopes, then judged)
    python -W error::RuntimeWarning -m experiments.hawking_looks blur     R3: at 14 arcmin, SMICA and 70 GHz (slopes, then judged)

The real sky's slopes are kept on the local disk only (data/derived/working/hawking-looks), never in the repository.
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
from experiments import stage0
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "derived" / "working" / "hawking-looks"
DOCS = ROOT / "docs" / "data" / "hawking" / "looks"
H2 = h2.settings(False)["out"]
D32_MARGINALISED = 11.335075776031735            # docs/data/hawking/h2/result.json
KS = (0, 1, 2, 3, 5)                             # R1: spots taken away
SPOT_REACH = 0.08                                # rad: a spot takes every direction within this
R2_REALIZATIONS = range(0, 100)                  # spent; texture and Planck's noise on disk since H1
R2_SEED = 7_301                                  # our noise for realization r: building seed 7,301 + r
R3_REALIZATIONS = range(300, 500)                # 200 of the H2 null, with their own noise (seed 84,701 + r)
R3_FWHM, R3_LMAX = 14.0, 2048
BATCH = 5
say = h2.say


def save(name, result):
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / name).write_text(json.dumps(result, indent=1) + "\n")
    say("written:", DOCS / name)


def checked(name):
    got = h2.sha256_file(RAW / name)
    if got != h2.recorded_sha(name):
        sys.exit(f"{name} is not the file recorded in data/SOURCES.tsv")
    return got


def the_null():
    """The H2 null's slopes (699, D, 52), checked against the freeze's digest, and its statistics."""
    reals, a, digest = h2.load_null(h2.settings(False))
    _, frozen_digest = h2.frozen()
    if digest != frozen_digest:
        sys.exit("the null's slopes are not the ones frozen")
    with np.load(H2 / "null-statistics.npz") as z:
        return reals, a, {k: z[k] for k in z.files}


def slopes_of(maps, keep, dirs):
    a, _ = hawking.slopes(hawking.ring_sums(maps, keep, dirs, chunk=256), least_kept=h2.ANNULUS_KEPT)
    return a


def judge(null, sets, by_reference=None):
    """A+ and A- (skies, 52) of the null skies, each by F from the others, and of each other set by F from all the null.
    `null` is (n, D, 52); `sets` a list of (m, D, 52)."""
    S = null.shape[2]
    out_null = (np.empty((null.shape[0], S)), np.empty((null.shape[0], S)))
    outs = [(np.empty((x.shape[0], S)), np.empty((x.shape[0], S))) for x in sets]
    for s in range(S):
        reference = hawking.Reference([null[:, :, s].ravel()])
        for i in range(null.shape[0]):
            out_null[0][i, s], out_null[1][i, s] = hawking.tail_statistics(*reference.tails_leaving_out(0, null[i, :, s]))
        for x, (plus, minus) in zip(sets, outs):
            for i in range(x.shape[0]):
                plus[i, s], minus[i, s] = hawking.tail_statistics(*reference.tails(0, x[i, :, s]))
    return out_null, outs


def p_of(real, null):
    return float((1 + np.sum(np.asarray(null) >= real)) / (len(null) + 1))


# ---------------------------------------------------------------- the real sky's slopes, again

def real_path():
    return OUT / "real.npy"


def cmd_real():
    started, state = time.time(), manifest.tree_state()
    OUT.mkdir(parents=True, exist_ok=True)
    keep = h2.common_mask()
    checked(stage0.MASK)
    checked(stage0.SMICA)
    dirs = np.load(H2 / "directions.npy")
    sky = h2.without_dipole(stage0.column(RAW / stage0.SMICA, "I_STOKES") * 1e6, keep)
    a = slopes_of(sky, keep, dirs)[:, :, 0]
    np.save(real_path(), a)
    _, null, _ = the_null()
    minus = np.array([hawking.tail_statistics(*hawking.Reference([null[:, :, s].ravel()]).tails(0, a[:, s]))[1] for s in range(52)])
    say(f"the real sky's marginalised A- again: {minus.max():.9f} (D32: {D32_MARGINALISED:.9f})")
    if abs(minus.max() - D32_MARGINALISED) > 1e-9:
        sys.exit("the real sky's slopes do not give back D32's number")
    save("real-check.json", {"what": "the real sky's slopes made again for the looks (kept on the local disk only); they give back D32's "
                                     "marginalised A-", "marginalised A-": float(minus.max()), "D32": D32_MARGINALISED,
                             "state": state, "seconds": round(time.time() - started, 1)})


# ---------------------------------------------------------------- R1: without the strongest spots

def neighbours(dirs):
    """For each direction, the indices of the directions within SPOT_REACH of it."""
    index = np.full(hp.nside2npix(hawking.DIRECTION_NSIDE), -1)
    index[dirs] = np.arange(dirs.size)
    out = []
    for d in dirs:
        near = index[hp.query_disc(hawking.DIRECTION_NSIDE, np.array(hp.pix2vec(hawking.DIRECTION_NSIDE, int(d))), SPOT_REACH, inclusive=False)]
        out.append(near[near >= 0])
    return out


def kept_after(strength, near, k):
    """Which directions are left after taking away the k strongest spots, one at a time: the direction with the most
    negative strength, and every direction within reach of it."""
    keep = np.ones(strength.size, dtype=bool)
    spots = []
    s = np.where(np.isfinite(strength), strength, np.inf)
    for _ in range(k):
        i = int(np.argmin(np.where(keep, s, np.inf)))
        spots.append(i)
        keep[near[i]] = False
        keep[i] = False
    return keep, spots


def cmd_drop():
    started, state = time.time(), manifest.tree_state()
    dirs = np.load(H2 / "directions.npy")
    real = np.load(real_path())
    _, null, stats = the_null()
    sigma = stats["sigma"]
    near = neighbours(dirs)
    strength_real = np.nanmin(real / sigma, axis=1)
    keeps_real = {k: kept_after(strength_real, near, k) for k in KS}
    keeps_null = []
    for i in range(null.shape[0]):
        strength = np.nanmin(null[i] / sigma, axis=1)
        keeps_null.append({k: kept_after(strength, near, k)[0] for k in KS})
    minus_real = {k: np.empty(52) for k in KS}
    minus_null = {k: np.empty((null.shape[0], 52)) for k in KS}
    for s in range(52):
        reference = hawking.Reference([null[:, :, s].ravel()])
        lower, upper = reference.tails(0, real[:, s])
        for k in KS:
            m = keeps_real[k][0]
            minus_real[k][s] = hawking.tail_statistics(lower[m], upper[m])[1]
        for i in range(null.shape[0]):
            lower, upper = reference.tails_leaving_out(0, null[i, :, s])
            for k in KS:
                m = keeps_null[i][k]
                minus_null[k][i, s] = hawking.tail_statistics(lower[m], upper[m])[1]
    if not np.allclose(minus_null[0], stats["minus"], rtol=0, atol=1e-9):
        sys.exit("with nothing taken away, the null's A- are not H2a's")
    rows = []
    for k in KS:
        real_marg, null_marg = float(minus_real[k].max()), minus_null[k].max(axis=1)
        spots = [h2.place(dirs[i]) | {"strongest normalised slope": float(strength_real[i])} for i in keeps_real[k][1]]
        rows.append({"spots taken away": k, "the real sky's marginalised A-": real_marg,
                     "p, the null treated the same way": p_of(real_marg, null_marg),
                     "p, the null untouched (as the reply did; unfair)": p_of(real_marg, minus_null[0].max(axis=1)),
                     "the null's marginalised A-: quantiles 0.5, 0.95, 0.99": np.quantile(null_marg, (0.5, 0.95, 0.99)).tolist(),
                     "annulus giving the real sky's": hawking.scale_radians()[int(np.argmax(minus_real[k]))],
                     "the real sky's spots, strongest first": spots, "directions left in the real sky": int(keeps_real[k][0].sum())})
        say(f"k={k}: real marginalised A- {real_marg:.2f}, p {rows[-1]['p, the null treated the same way']:.4f} (null untouched: "
            f"{rows[-1]['p, the null untouched (as the reply did; unfair)']:.4f}); null 95% {rows[-1]['the null' + chr(39) + 's marginalised A-: quantiles 0.5, 0.95, 0.99'][1]:.2f}; "
            f"spots {[s['l, b (deg)'] for s in spots]}")
    save("r1-spots.json", {"what": "R1 (D33): the marginalised A- without the k strongest spots, in the real sky and in every null sky alike; a look",
                           "spot": f"the direction with the most negative normalised slope at any annulus, and every direction within {SPOT_REACH} rad",
                           "rows": rows, "state": state, "seconds": round(time.time() - started, 1)})


# ---------------------------------------------------------------- R4: the null in the bulk

def moments(x):
    x = x[np.isfinite(x)]
    c = x - x.mean()
    sd = np.sqrt(np.mean(c * c))
    return float(sd), float(np.mean(c ** 3) / sd ** 3), float(np.mean(c ** 4) / sd ** 4 - 3.0)


def cmd_bulk():
    started, state = time.time(), manifest.tree_state()
    real = np.load(real_path())
    _, null, _ = the_null()
    scales = hawking.scale_radians()
    rows = []
    for s in range(52):
        r = moments(real[:, s])
        n = np.array([moments(null[i, :, s].astype(np.float64)) for i in range(null.shape[0])])
        rows.append({"annulus": scales[s],
                     "spread: real, null median, share of null at least the real": [r[0], float(np.median(n[:, 0])), float(np.mean(n[:, 0] >= r[0]))],
                     "skewness: real, null median, share of null at most the real (more hot-centred)": [r[1], float(np.median(n[:, 1])), float(np.mean(n[:, 1] <= r[1]))],
                     "excess kurtosis: real, null median, share of null at least the real": [r[2], float(np.median(n[:, 2])), float(np.mean(n[:, 2] >= r[2]))]})
    for row in rows:
        if row["annulus"][0] + row["annulus"][1] <= 0.04 + 1e-9:
            k1, k2, k3 = (row[k] for k in list(row)[1:])
            say(f"{str(row['annulus']):14s} spread {k1[0]:8.0f} vs {k1[1]:8.0f} ({k1[2]:.3f} of null wider); skew {k2[0]:+.3f} vs {k2[1]:+.3f} "
                f"({k2[2]:.3f} as hot); kurt {k3[0]:+.3f} vs {k3[1]:+.3f} ({k3[2]:.3f} as heavy)")
    save("r4-bulk.json", {"what": "R4 (D33): the real sky's slopes in the bulk, annulus by annulus, among the 699 null skies'; a look",
                          "rows": rows, "state": state, "seconds": round(time.time() - started, 1)})


# ---------------------------------------------------------------- R2: Planck's own noise

def cmd_noise():
    started, state = time.time(), manifest.tree_state()
    folder = OUT / "r2"
    folder.mkdir(parents=True, exist_ok=True)
    keep = h2.common_mask()
    dirs = np.load(H2 / "directions.npy")
    todo = [r for r in R2_REALIZATIONS if not (folder / f"{r}.npz").exists()]
    for b in range(0, len(todo), BATCH):
        batch, t0 = todo[b:b + BATCH], time.time()
        maps = np.empty((keep.size, 2 * len(batch)))
        for i, r in enumerate(batch):
            texture = base.read_sim(h2.SIMS / base.sim_name("cmb", r))
            planck = base.read_sim(h2.SIMS / base.sim_name("noise", r))
            ours = hp.alm2map(skies.full_waves(R2_SEED + r, sky=False), skies.FULL_NSIDE, lmax=skies.FULL_LMAX)
            maps[:, i] = h2.without_dipole(texture + planck, keep)
            maps[:, len(batch) + i] = h2.without_dipole(texture + ours, keep)
        a = slopes_of(maps, keep, dirs)
        del maps
        for i, r in enumerate(batch):
            np.savez(folder / f"{r}.tmp.npz", planck=a[:, :, i].astype(np.float32), ours=a[:, :, len(batch) + i].astype(np.float32))
            (folder / f"{r}.tmp.npz").rename(folder / f"{r}.npz")
        say(f"R2 realizations {batch[0]} to {batch[-1]}: {time.time() - t0:.0f} s")
    sets = {}
    for kind in ("planck", "ours"):
        sets[kind] = np.stack([np.load(folder / f"{r}.npz")[kind] for r in R2_REALIZATIONS])
    real = np.load(real_path())
    _, null, stats = the_null()
    _, outs = judge(null, [sets["planck"], sets["ours"], real[None]])
    null_marg = stats["minus"].max(axis=1)
    q95, q99 = np.quantile(null_marg, (0.95, 0.99))
    real_marg = float(outs[2][1].max())
    rows = {}
    for kind, (plus, minus) in zip(("Planck's noise", "this project's noise"), outs[:2]):
        marg = minus.max(axis=1)
        rows[kind] = {"mean A+ and A-": [float(plus.mean()), float(minus.mean())],
                      "share above the H2 null's 95% and 99% points of the marginalised A-": [float(np.mean(marg > q95)), float(np.mean(marg > q99))],
                      "marginalised A-: quantiles 0.5, 0.95, 0.99": np.quantile(marg, (0.5, 0.95, 0.99)).tolist(),
                      "the real sky's p against these 100": p_of(real_marg, marg)}
        say(f"{kind}: mean A+ {plus.mean():.3f}, A- {minus.mean():.3f}; above the null's 95%/99%: {rows[kind]['share above the H2 null' + chr(39) + 's 95% and 99% points of the marginalised A-']}; "
            f"quantiles {np.round(rows[kind]['marginalised A-: quantiles 0.5, 0.95, 0.99'], 2).tolist()}; real p {rows[kind]['the real sky' + chr(39) + 's p against these 100']:.3f}")
    save("r2-noise.json", {"what": "R2 (D33): Planck's texture realizations 0 to 99 with Planck's own noise and with this project's noise, judged by F "
                                   "from the H2 null; a look", "the real sky's marginalised A- (by the same F)": real_marg,
                           "the H2 null's 95% and 99% points": [float(q95), float(q99)], "sets": rows, "state": state,
                           "seconds": round(time.time() - started, 1)})


# ---------------------------------------------------------------- R3: at 14 arcmin, SMICA and the claim's 70 GHz map

def cmd_blur():
    started, state = time.time(), manifest.tree_state()
    folder = OUT / "r3"
    folder.mkdir(parents=True, exist_ok=True)
    keep = h2.common_mask()
    dirs = np.load(H2 / "directions.npy")
    smica_beam = h2.beam("SMICA", R3_LMAX)
    todo = [r for r in R3_REALIZATIONS if not (folder / f"{r}.npy").exists()]
    for b in range(0, len(todo), BATCH):
        batch, t0 = todo[b:b + BATCH], time.time()
        maps = np.empty((keep.size, len(batch)))
        for i, r in enumerate(batch):
            sky = base.read_sim(h2.SIMS / base.sim_name("cmb", r)) + hp.alm2map(
                skies.full_waves(h2.NOISE_SEED_OFFSET + r, sky=False), skies.FULL_NSIDE, lmax=skies.FULL_LMAX)
            maps[:, i] = h2.without_dipole(h2.to_blur(sky, smica_beam, R3_FWHM, R3_LMAX), keep)
        a = slopes_of(maps, keep, dirs)
        del maps
        for i, r in enumerate(batch):
            np.save(folder / f"{r}.tmp.npy", a[:, :, i].astype(np.float32))
            (folder / f"{r}.tmp.npy").rename(folder / f"{r}.npy")
        say(f"R3 realizations {batch[0]} to {batch[-1]}: {time.time() - t0:.0f} s")
    if not (folder / "real.npz").exists():
        inputs = {stage0.SMICA: checked(stage0.SMICA), stage0.MASK: checked(stage0.MASK)}
        file70 = h2.FREQUENCY["70 GHz"][0]
        inputs[file70] = checked(file70)
        smica = h2.without_dipole(h2.to_blur(stage0.column(RAW / stage0.SMICA, "I_STOKES") * 1e6, smica_beam, R3_FWHM, R3_LMAX), keep)
        m70 = h2.without_dipole(h2.to_blur(stage0.column(RAW / file70, "I_STOKES") * 1e6, h2.beam("70 GHz", R3_LMAX), R3_FWHM, R3_LMAX), keep)
        a = slopes_of(np.stack([smica, m70], axis=1), keep, dirs)
        np.savez(folder / "real.npz", smica=a[:, :, 0], ghz70=a[:, :, 1])
        (folder / "inputs.json").write_text(json.dumps(inputs) + "\n")
    with np.load(folder / "real.npz") as z:
        reals = np.stack([z["smica"], z["ghz70"]])
    null = np.stack([np.load(folder / f"{r}.npy") for r in R3_REALIZATIONS])
    (null_plus, null_minus), [(plus, minus)] = judge(null, [reals])
    null_marg, null_marg_plus = null_minus.max(axis=1), null_plus.max(axis=1)
    scales = hawking.scale_radians()
    claim = lambda m: h2.claim_statistic(m, scales)
    rows = {}
    for j, name in enumerate(("SMICA at 14'", "70 GHz at 14'")):
        rows[name] = {"marginalised A-": float(minus[j].max()), "p": p_of(minus[j].max(), null_marg),
                      "the claim's statistic": float(claim(minus[j])), "its p": p_of(claim(minus[j]), claim(null_minus)),
                      "marginalised A+": float(plus[j].max()), "p of A+": p_of(plus[j].max(), null_marg_plus),
                      "annulus giving the marginalised A-": hawking.scale_radians()[int(np.argmax(minus[j]))]}
        say(f"{name}: marginalised A- {minus[j].max():.2f} p {rows[name]['p']:.4f}; claim's {rows[name]['the claim' + chr(39) + 's statistic']:.2f} "
            f"p {rows[name]['its p']:.4f}; A+ {plus[j].max():.2f} p {rows[name]['p of A+']:.4f}")
    save("r3-blur.json", {"what": "R3 (D33): everything at a 14' Gaussian: 200 of the H2 null skies (each by F from the other 199), SMICA and "
                                  "the 70 GHz map; a look. The null models neither the 70 GHz map's extra noise nor its foregrounds",
                          "null": {"skies": int(null.shape[0]), "mean A+ and A-": [float(null_plus.mean()), float(null_minus.mean())],
                                   "marginalised A-: quantiles 0.5, 0.95, 0.99": np.quantile(null_marg, (0.5, 0.95, 0.99)).tolist()},
                          "maps": rows, "inputs": json.loads((folder / "inputs.json").read_text()), "state": state,
                          "seconds": round(time.time() - started, 1)})


if __name__ == "__main__":
    {"real": cmd_real, "drop": cmd_drop, "bulk": cmd_bulk, "noise": cmd_noise, "blur": cmd_blur}[sys.argv[1]]()
