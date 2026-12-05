"""Hawking points: the polarisation around the strongest spots (D36). A look; it claims nothing.

    python -W error::RuntimeWarning -m experiments.hawking_pol test        the method on a made-up sky
    python -W error::RuntimeWarning -m experiments.hawking_pol profiles    the real sky's and 200 null skies' spots
    python -W error::RuntimeWarning -m experiments.hawking_pol compare     written to docs/data/hawking/pol/

The spots are H3's (data/derived/working/hawking3). Only profiles of spots go into the repository.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import healpy as hp
import numpy as np

from cmb_analysis import hawking, manifest, rng
from experiments import hawking2 as h2
from experiments import hawking_looks as looks
from experiments import stage0
from experiments import stage4b as base

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
H3 = ROOT / "data" / "derived" / "working" / "hawking3"
OUT = ROOT / "data" / "derived" / "working" / "hawking-pol"
DOCS = ROOT / "docs" / "data" / "hawking" / "pol"
POL_MASK = "COM_Mask_CMB-common-Mask-Pol_2048_R3.00.fits"
RING, REACH = 0.0025, 0.10                       # rad, as H3
TEMPLATE_REACH = 0.06                            # rad: the amplitude is fitted over the rings inside this
MATCH = 0.25                                     # as H3
NULL = range(300, 500)
DRAWS = 10_000
say = h2.say


def noise_realization(r):
    """The Planck noise realization paired with null sky r (D36): r - 300 up to 399, r - 400 above."""
    return r - 300 if r < 400 else r - 400


def read_qu(path):
    """Q and U of one of Planck's simulated skies, µK, RING order, after checking the file."""
    from astropy.io import fits
    if path.stat().st_size != base.SIM_BYTES:
        raise ValueError(f"{path.name}: {path.stat().st_size} bytes, not {base.SIM_BYTES}")
    with fits.open(path, memmap=True) as h:
        head = h[1].header
        if head["ORDERING"].strip() != "RING" or head["TTYPE2"].strip() != "Q-POLARISATION" or head["TTYPE3"].strip() != "U-POLARISATION":
            raise ValueError(f"{path.name}: not Q and U in RING order")
        q = np.asarray(h[1].data["Q-POLARISATION"], dtype=np.float64).ravel() * 1e6
        u = np.asarray(h[1].data["U-POLARISATION"], dtype=np.float64).ravel() * 1e6
    return q, u


def radial(q, u, keep, v, nside=2048):
    """Mean Q_r and U_r in rings of width RING out to REACH about the unit vector v: Q and U turned into the frame whose
    first axis runs along the great circle from v through each pixel."""
    p = hp.query_disc(nside, v, REACH)
    p = p[keep[p]]
    theta, phi = hp.pix2ang(nside, p)
    n = np.array(hp.ang2vec(theta, phi)).T                          # (3, N)
    e_theta = np.array([np.cos(theta) * np.cos(phi), np.cos(theta) * np.sin(phi), -np.sin(theta)])
    e_phi = np.array([-np.sin(phi), np.cos(phi), np.zeros_like(phi)])
    towards = v[:, None] - (v @ n)[None, :] * n                     # at each pixel, towards the centre
    away = -towards
    psi = np.arctan2(np.einsum("ij,ij->j", away, e_phi), np.einsum("ij,ij->j", away, e_theta))
    c, s = np.cos(2 * psi), np.sin(2 * psi)
    qr, ur = q[p] * c + u[p] * s, -q[p] * s + u[p] * c
    chord = n - v[:, None]
    x = 2.0 * np.arcsin(0.5 * np.sqrt(np.einsum("ij,ij->j", chord, chord)))
    ok = x < REACH
    rings = int(round(REACH / RING))
    k = np.minimum((x[ok] / RING).astype(int), rings - 1)
    count = np.bincount(k, minlength=rings)
    mean = lambda w: np.divide(np.bincount(k, weights=w, minlength=rings), count, out=np.full(rings, np.nan), where=count > 0)
    return mean(qr[ok]), mean(ur[ok])


def cmd_test():
    """A symmetric pattern in temperature and E, made about the north pole, turned to another place on the sky: its
    radial profile must come back, and U_r must be nothing."""
    lmax, nside = 1500, 2048
    ell = np.arange(lmax + 1)
    shape_t = np.exp(-0.5 * ell * (ell + 1) * 0.01 ** 2) * np.sqrt((2 * ell + 1) / (4 * np.pi))
    shape_e = np.exp(-0.5 * ell * (ell + 1) * 0.007 ** 2) * np.sqrt((2 * ell + 1) / (4 * np.pi)) * np.where(ell >= 2, 1.0, 0.0)
    alm = np.zeros((3, hp.Alm.getsize(lmax)), dtype=np.complex128)
    idx = hp.Alm.getidx(lmax, ell, 0)
    alm[0, idx], alm[1, idx] = 100.0 * shape_t, 5.0 * shape_e
    plain = hp.alm2map(alm, nside, lmax=lmax, pol=True)
    turned_alm = alm.copy()
    hp.Rotator(rot=[63.0, -38.0, 0.0], deg=True).rotate_alm(turned_alm, lmax=lmax)
    turned = hp.alm2map(turned_alm, nside, lmax=lmax, pol=True)
    v = np.array(hp.pix2vec(nside, int(np.argmax(turned[0]))))        # where the centre went
    keep = np.ones(turned[0].size, dtype=bool)
    qr, ur = radial(turned[1], turned[2], keep, v)
    mids = (np.arange(qr.size) + 0.5) * RING
    expect = hp.get_interp_val(plain[1], mids, np.zeros_like(mids))     # about the pole, Q is the radial part
    u_pole = hp.get_interp_val(plain[2], mids, np.zeros_like(mids))
    scale = np.abs(expect).max()
    err_q, err_u = float(np.abs(qr - expect).max() / scale), float(np.abs(ur).max() / scale)
    say(f"made-up sky: Q_r against the pattern, largest difference {err_q:.4f} of its peak; U_r largest {err_u:.4f}; "
        f"U about the pole {np.abs(u_pole).max() / scale:.2e}")
    if err_q > 0.03 or err_u > 0.01:
        sys.exit("the radial profile does not come back: the method is wrong")
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "test.json").write_text(json.dumps({"what": "the method on a made-up sky (D36)", "largest Q_r difference over the peak": err_q,
                                                "largest U_r over the peak": err_u}, indent=1) + "\n")


def cmd_profiles():
    started, state = time.time(), manifest.tree_state()
    OUT.mkdir(parents=True, exist_ok=True)
    looks.checked(POL_MASK)
    keep = stage0.column(RAW / POL_MASK, "PMASK") > 0.5
    if not (OUT / "real.npz").exists():
        looks.checked(stage0.SMICA)
        with np.load(H3 / "real.npz") as z:
            pix, strength = z["pix"], z["strength"]
        q, u = (stage0.column(RAW / stage0.SMICA, c) * 1e6 for c in ("Q_STOKES", "U_STOKES"))
        prof = [radial(q, u, keep, np.array(hp.pix2vec(hawking.DIRECTION_NSIDE, int(p)))) for p in pix]
        np.savez(OUT / "real.npz", pix=pix, strength=strength, qr=np.array([a for a, _ in prof]), ur=np.array([b for _, b in prof]))
        del q, u
        say("the real sky's spots: done")
    for r in NULL:
        path = OUT / f"null-{r}.npz"
        if path.exists():
            continue
        with np.load(H3 / f"null-{r}.npz") as z:
            pix, strength = z["pix"], z["strength"]
        qt, ut = read_qu(h2.SIMS / base.sim_name("cmb", r))
        qn, un = read_qu(h2.SIMS / base.sim_name("noise", noise_realization(r)))
        q, u = qt + qn, ut + un
        prof = [radial(q, u, keep, np.array(hp.pix2vec(hawking.DIRECTION_NSIDE, int(p)))) for p in pix]
        np.savez(path, pix=pix, strength=strength, qr=np.array([a for a, _ in prof]), ur=np.array([b for _, b in prof]))
        if r % 20 == 0:
            say(f"null sky {r} done")
    (OUT / "profiles-state.json").write_text(json.dumps({"state": state, "seconds": round(time.time() - started, 1)}) + "\n")
    say("profiles: done")


def amplitude(p, m):
    ok = np.isfinite(p) & np.isfinite(m)
    return float(np.sum(p[ok] * m[ok]) / np.sum(m[ok] * m[ok]))


def cmd_compare():
    started, state = time.time(), manifest.tree_state()
    real = dict(np.load(OUT / "real.npz"))
    null = [dict(np.load(OUT / f"null-{r}.npz")) for r in NULL]
    rings = int(round(TEMPLATE_REACH / RING))
    pool_s = np.concatenate([n["strength"] for n in null])
    pool_q = np.concatenate([n["qr"] for n in null])[:, :rings]
    pool_u = np.concatenate([n["ur"] for n in null])
    rows, null_amps = [], []
    for k in range(real["qr"].shape[0]):
        m = np.flatnonzero(np.abs(pool_s - real["strength"][k]) <= MATCH)
        prof = pool_q[m]
        total = np.nansum(prof, axis=0)
        count = np.sum(np.isfinite(prof), axis=0)
        template = total / count
        a_real = amplitude(real["qr"][k, :rings], template)
        a_null = np.array([amplitude(prof[i], (total - np.nan_to_num(prof[i])) / (count - np.isfinite(prof[i]))) for i in range(m.size)])
        null_amps.append(a_null)
        rows.append({"rank": k + 1, **h2.place(real["pix"][k]), "strength": float(real["strength"][k]), "matched null spots": int(m.size),
                     "amplitude on the matched template": a_real,
                     "matched null amplitudes: 5%, median, 95%": np.quantile(a_null, (0.05, 0.5, 0.95)).tolist(),
                     "share of matched null spots at or below": float(np.mean(a_null <= a_real)),
                     "real Q_r, uK": real["qr"][k].tolist(), "matched template Q_r, uK": template.tolist(),
                     "real U_r, rms over the rings, uK": float(np.sqrt(np.nanmean(real["ur"][k] ** 2))),
                     "null U_r, rms over the rings: median, uK": float(np.median(np.sqrt(np.nanmean(pool_u ** 2, axis=1))))})
        say(f"rank {k + 1}: l,b {rows[-1]['l, b (deg)']} strength {real['strength'][k]:.2f}: amplitude {a_real:+.2f} "
            f"(matched {m.size}: {np.round(rows[-1]['matched null amplitudes: 5%, median, 95%'], 2).tolist()}; {rows[-1]['share of matched null spots at or below']:.2f} at or below); "
            f"U_r rms {rows[-1]['real U_r, rms over the rings, uK']:.2f} uK")
    gen = rng.stream(36, "resampling")
    stacks = {}
    for top in (4, 10):
        real_mean = float(np.mean([r["amplitude on the matched template"] for r in rows[:top]]))
        draws = np.mean([gen.choice(null_amps[k], size=DRAWS) for k in range(top)], axis=0)
        stacks[f"the {top} strongest"] = {"mean amplitude": real_mean, "drawn from matched null spots: 5%, median, 95%": np.quantile(draws, (0.05, 0.5, 0.95)).tolist(),
                                          "share of draws at or below": float(np.mean(draws <= real_mean))}
        say(f"the {top} strongest: mean amplitude {real_mean:+.2f}; matched draws {np.round(np.quantile(draws, (0.05, 0.5, 0.95)), 2).tolist()}; "
            f"{stacks[f'the {top} strongest']['share of draws at or below']:.3f} at or below")
    DOCS.mkdir(parents=True, exist_ok=True)
    out = {"what": "Hawking points (D36): the radial polarisation about the ten strongest spots, the real sky's against null spots of nearly "
                   "the same strength in 200 null skies; a look", "ring, rad": RING, "template out to, rad": TEMPLATE_REACH,
           "null noise": "Planck's noise realizations 0 to 99, each serving two null skies", "spots": rows, "together": stacks,
           "draws": {"stream": "resampling", "seed": 36, "count": DRAWS}, "state": state, "seconds": round(time.time() - started, 1)}
    (DOCS / "profiles.json").write_text(json.dumps(out, indent=1) + "\n")
    say("written:", DOCS / "profiles.json")


if __name__ == "__main__":
    {"test": cmd_test, "profiles": cmd_profiles, "compare": cmd_compare}[sys.argv[1]]()
