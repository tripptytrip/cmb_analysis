"""Polarisation, P0 and the first part of P1 (docs/plan-polarisation.md, D25). It claims nothing.

    python -W error::RuntimeWarning -m experiments.polar0

P0, the pattern. A collision imprints a curvature disturbance that depends only on the distance z along its axis:
R(z) = s (z - zc) beyond the plane z = zc = D cos(theta_c), D the distance to last scattering (the linear term of the
theory; Feeney et al. 2015). Through CAMB's transfer functions (with E's factor sqrt((l+2)!/(l-2)!), which CAMB leaves
out) each multipole about the axis is
    a_l0 = sqrt(4 pi (2l+1)) * Integral_0^inf dk/(2 pi) Delta_l(k) * 2 Re[c_l R~(k)],   c_l = i^l or (-i)^l,
R~ the disturbance's transform along the axis, tapered smoothly beyond the last-scattering sphere where the sky does
not see it. The phase convention c_l and the scale s are set by asking the temperature at the largest scales
(multipoles 2 to 20) to be this project's ramp of central amplitude z0 = 1; E then follows, per unit z0.

P1, first part: the most polarisation could add. For a pattern of known shape at a known place, the best possible
signal-to-noise on a whole sky, sum over l of a C_l^-1 a, with C_l the lensed sky's TT, EE and TE (CAMB) seen through
SMICA's beams and pixels, plus noise: the temperature noise this project measured (stage 0), and E's measured here from
SMICA's half-mission difference in Q and U under the polarisation mask (which holds no CMB; rule 1 allows measuring the
noise). For temperature alone, E alone and both, at every radius, for z0 = 1e-4.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import time
from pathlib import Path

import camb
import healpy as hp
import numpy as np

from cmb_analysis import inputs, manifest, shapes
from experiments import stage0

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "derived" / "working" / "polar0"
T_CMB_UK = 2.7255e6
LMAX = 1500
FIT = (2, 20)                                     # the multipoles where the temperature must be the ramp
TAPER_MPC = (500.0, 2500.0)                       # beyond the last-scattering sphere: the disturbance tapered to nothing
POL_MASK = "COM_Mask_CMB-common-Mask-Pol_2048_R3.00.fits"
POL_MISSING = "COM_Mask_CMB-HM-Misspix-Mask-Pol_2048_R3.00.fits"
HALVES = ("COM_CMB_IQU-smica_2048_R3.00_hm1.fits", "COM_CMB_IQU-smica_2048_R3.00_hm2.fits")


def cosmology():
    """Planck 2018's best fit (TT,TE,EE+lowE+lensing), the cosmology of this project's model spectrum."""
    pars = camb.set_params(H0=67.32, ombh2=0.022383, omch2=0.12011, tau=0.0543, As=2.101e-9, ns=0.96605,
                           lmax=LMAX + 250, WantTensors=False)
    pars.Accuracy.lSampleBoost = 50                # every multipole, not a sample of them
    return pars


def transfers(pars):
    res = camb.get_transfer_functions(pars)
    data = res.get_cmb_transfer_data("scalar")
    L = np.array(data.L)
    keep = L <= LMAX
    L, q = L[keep], np.array(data.q)
    dT = np.array(data.delta_p_l_k[0])[keep]
    factor = np.sqrt(np.array([float(np.prod(np.arange(l - 1, l + 3, dtype=np.float64))) for l in L]))   # (l+2)!/(l-2)!
    dE = np.array(data.delta_p_l_k[1])[keep] * factor[:, None]
    D = res.comoving_radial_distance(res.get_derived_params()["zstar"])
    return L, q, dT, dE, float(D)


def disturbance(q, zc, D):
    """The transform along the axis of R(z) = (z - zc) beyond zc, tapered beyond the last-scattering sphere."""
    z = np.arange(zc, D + TAPER_MPC[1], 1.0)
    x = np.clip((z - (D + TAPER_MPC[0])) / (TAPER_MPC[1] - TAPER_MPC[0]), 0.0, 1.0)
    profile = (z - zc) * 0.5 * (1.0 + np.cos(np.pi * x))
    out = np.empty(q.size, dtype=np.complex128)
    for a in range(0, q.size, 64):
        k = q[a:a + 64, None]
        out[a:a + 64] = np.trapezoid(profile[None, :] * np.exp(-1j * k * z[None, :]), z, axis=1)
    return out


def multipoles(L, q, delta, Rk, phase):
    c = (1j if phase > 0 else -1j) ** L
    integrand = delta * 2.0 * np.real(c[:, None] * Rk[None, :])
    return np.sqrt(4 * np.pi * (2 * L + 1)) * np.trapezoid(integrand, q, axis=1) / (2 * np.pi)


def e_noise(lmax):
    """E's noise in SMICA's full map, from its half-mission difference in Q and U under the polarisation mask (with the
    half-missions' missing pixels): the pseudo-spectrum over the kept share of the sky."""
    keep = stage0.column(RAW / POL_MASK, "PMASK") > 0.5
    keep &= stage0.column(RAW / POL_MISSING, "PMASK") > 0.5
    qu = []
    for col in ("Q_STOKES", "U_STOKES"):
        a, b = (stage0.column(RAW / h, col) for h in HALVES)
        qu.append(np.where(keep, 0.5 * (a - b) * 1e6, 0.0))
    zero = np.zeros_like(qu[0])
    cl = hp.anafast([zero, qu[0], qu[1]], lmax=lmax, pol=True, iter=1)
    return cl[1] / keep.mean(), float(keep.mean())


def main():
    started, state = time.time(), manifest.tree_state()
    pars = cosmology()
    L, q, dT, dE, D = transfers(pars)
    res = camb.get_results(pars)
    lensed = res.get_lensed_scalar_cls(raw_cl=True, CMB_unit="muK", lmax=LMAX)       # TT EE BB TE
    from astropy.io import fits
    with fits.open(RAW / stage0.SMICA) as h:
        beam_t = np.asarray(h[2].data["INT_BEAM"], dtype=np.float64)[: LMAX + 1]
        beam_p = np.asarray(h[2].data["POL_BEAM"], dtype=np.float64)[: LMAX + 1]
    pw_t, pw_p = hp.pixwin(2048, lmax=LMAX, pol=True)
    n_tt = inputs.noise_strength("full")[: LMAX + 1]
    n_ee, kept = e_noise(LMAX)
    ell = np.arange(LMAX + 1)
    bt, bp = beam_t * pw_t, beam_p * pw_p
    C = np.zeros((LMAX + 1, 2, 2))
    C[:, 0, 0] = lensed[:, 0] * bt ** 2 + n_tt
    C[:, 1, 1] = lensed[:, 1] * bp ** 2 + n_ee
    C[:, 0, 1] = C[:, 1, 0] = lensed[:, 3] * bt * bp
    rows = []
    phase = None
    for radius in shapes.RADII:
        zc = D * np.cos(np.radians(radius))
        Rk = disturbance(q, zc, D)
        ramp = np.sqrt((2 * L + 1) / (4 * np.pi)) * shapes.transform("ramp", radius, LMAX)[L]
        fit = (L >= FIT[0]) & (L <= FIT[1])
        if phase is None:                          # the convention under which the temperature is the ramp
            best = []
            for ph in (+1, -1):
                t = multipoles(L, q, dT, Rk, ph)
                s = np.sum(t[fit] * ramp[fit]) / np.sum(t[fit] ** 2)
                best.append((np.sum((s * t[fit] - ramp[fit]) ** 2) / np.sum(ramp[fit] ** 2), ph))
            phase = min(best)[1]
        t = multipoles(L, q, dT, Rk, phase)
        e = multipoles(L, q, dE, Rk, phase)
        s = np.sum(t[fit] * ramp[fit]) / np.sum(t[fit] ** 2)
        t, e = s * t * T_CMB_UK * 1e-4, s * e * T_CMB_UK * 1e-4                 # µK, for z0 = 1e-4
        ramp_uk = ramp * T_CMB_UK * 1e-4
        # the profile on the sky: E alone to Q along the radius (healpy's frame about the north pole)
        alm = np.zeros((3, hp.Alm.getsize(LMAX)), dtype=np.complex128)
        idx = hp.Alm.getidx(LMAX, L, 0)
        alm[0, idx], alm[1, idx] = t, e
        theta = np.radians(np.linspace(0.0, min(2.0 * radius, 179.0), 721))
        nside = 512
        maps = hp.alm2map(alm, nside, lmax=LMAX, pol=True)
        pix = hp.ang2pix(nside, theta, np.zeros_like(theta))
        qprof = maps[1][pix]
        peak = int(np.argmax(np.abs(qprof)))
        # the ceiling: signal-to-noise for a known pattern at a known place
        a = np.zeros((LMAX + 1, 2))
        a[L, 0], a[L, 1] = t * bt[L], e * bp[L]
        a_ramp = np.zeros(LMAX + 1)
        a_ramp[L] = ramp_uk * bt[L]
        ok = ell >= 2
        sn_t = np.sqrt(np.sum(a[ok, 0] ** 2 / C[ok, 0, 0]))
        sn_ramp = np.sqrt(np.sum(a_ramp[ok] ** 2 / C[ok, 0, 0]))
        sn_e = np.sqrt(np.sum(a[ok, 1] ** 2 / C[ok, 1, 1]))
        sn_te = np.sqrt(np.sum(np.einsum("li,lij,lj->l", a[ok], np.linalg.inv(C[ok]), a[ok])))
        rows.append({"radius": radius, "temperature over the ramp, multipoles 2 to 20 (fit)": float(s),
                     "temperature against the ramp, multipoles 21 to 200 (rms of the difference over the ramp's)":
                         float(np.sqrt(np.sum((t - ramp_uk)[(L > 20) & (L <= 200)] ** 2) / np.sum(ramp_uk[(L > 20) & (L <= 200)] ** 2))),
                     "Q along the radius: at the centre, uK": float(qprof[0]), "its largest, uK": float(qprof[peak]),
                     "where, degrees": float(np.degrees(theta[peak])),
                     "signal-to-noise, z0 = 1e-4": {"the ramp alone": float(sn_ramp), "temperature": float(sn_t),
                                                     "E alone": float(sn_e), "temperature and E": float(sn_te)},
                     "temperature and E over temperature": float(sn_te / sn_t)})
        r = rows[-1]
        print(f"{radius:>2} deg: Q(centre) {r['Q along the radius: at the centre, uK']:+.3f} uK, largest {r['its largest, uK']:+.3f} uK at "
              f"{r['where, degrees']:.1f} deg; S/N T {sn_t:.2f} (ramp {sn_ramp:.2f}), E {sn_e:.2f}, T+E {sn_te:.2f}, gain {sn_te / sn_t:.3f}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"what": "polarisation P0 and P1's first part: the pattern a collision makes in E, and the most E could add; claims nothing",
           "phase convention (+1: i^l, -1: (-i)^l)": phase, "distance to last scattering, Mpc": D,
           "polarisation mask's kept share, with the half-missions' missing pixels": kept,
           "E noise, uK^2, multipoles 0 to 1500 (every 100th)": n_ee[::100].tolist(),
           "rows": rows, "state": state, "seconds": round(time.time() - started, 1)}
    (OUT / "polar0.json").write_text(json.dumps(out, indent=1) + "\n")
    print("written:", OUT / "polar0.json")


if __name__ == "__main__":
    main()
