"""Lensed skies: fresh realistic skies made from this project's own seeds (docs/plan-fresh-skies.md, S0; D40).

Planck's FFP10 skies were made by lensing an unlensed sky with a simulated lensing potential. These are made the same
way: T, E and the potential are drawn together, correlated, from CAMB's spectra (stream "lensed sky"); the potential's
deflection lenses the sky onto a Gauss-Legendre grid with lenspyx, where its waves are read exactly; then SMICA's blur
and the full grid's pixels are applied, as for this project's other full-resolution skies (`skies.full_waves`).

A lensing amplitude scales the potential by its square root (S2 asks what more lensing does). Noise is either even (the
measured spectrum, as before) or uneven: the same field times a map of how the real noise's strength varies over the
sky (`inputs.noise_unevenness`).

Everything runs on one thread, so that a seed always gives the same bits.
"""
from functools import lru_cache

import healpy as hp
import numpy as np

from . import inputs, rng, skies

LMAX_OUT = skies.FULL_LMAX        # 4096: the waves kept, as the full map's
LMAX_UNL = 5120                   # the unlensed sky and the potential are drawn this far, so lensing moves power right
NSIDE = skies.FULL_NSIDE          # 2048

COSMOLOGIES = {
    # FFP10's, as the NPIPE paper's table 6 gives them (scalar only)
    "ffp10": dict(H0=67.01904, ombh2=0.02216571, omch2=0.1202944, tau=0.06018107, As=2.119631e-9, ns=0.9636852),
    # this project's model: Planck 2018's best fit (TT,TE,EE+lowE+lensing), as experiments/polar0.py sets it
    "project": dict(H0=67.32, ombh2=0.022383, omch2=0.12011, tau=0.0543, As=2.101e-9, ns=0.96605),
}


@lru_cache(maxsize=None)
def spectra(cosmology="project", lmax=LMAX_UNL):
    """CAMB's spectra for multipoles 0 to lmax: unlensed TT, EE, TE (µK²); the potential's PP (dimensionless), PT and
    PE (µK); and the lensed TT, EE, TE (µK²), for checking."""
    import camb
    pars = camb.CAMBparams()
    c = COSMOLOGIES[cosmology]
    pars.set_cosmology(H0=c["H0"], ombh2=c["ombh2"], omch2=c["omch2"], tau=c["tau"])
    pars.InitPower.set_params(As=c["As"], ns=c["ns"])
    pars.set_for_lmax(lmax + 500, lens_potential_accuracy=2)
    res = camb.get_results(pars)
    unl = res.get_unlensed_scalar_cls(CMB_unit="muK", raw_cl=True, lmax=lmax)
    pot = res.get_lens_potential_cls(lmax=lmax, CMB_unit="muK", raw_cl=True)
    len_ = res.get_lensed_scalar_cls(CMB_unit="muK", raw_cl=True, lmax=lmax)
    return {"TT": unl[:, 0], "EE": unl[:, 1], "TE": unl[:, 3], "PP": pot[:, 0], "PT": pot[:, 1], "PE": pot[:, 2],
            "lensed TT": len_[:, 0], "lensed EE": len_[:, 1], "lensed TE": len_[:, 3]}


def draw(seed, cosmology="project", lmax=LMAX_UNL):
    """The unlensed T, E and potential waves of one sky, drawn together with their correlations, in healpy's order."""
    s = spectra(cosmology, lmax)
    ell, m = hp.Alm.getlm(lmax)
    cov = np.zeros((lmax + 1, 3, 3))
    cov[:, 0, 0], cov[:, 1, 1], cov[:, 2, 2] = s["TT"], s["EE"], s["PP"]
    cov[:, 0, 1] = cov[:, 1, 0] = s["TE"]
    cov[:, 0, 2] = cov[:, 2, 0] = s["PT"]
    cov[:, 1, 2] = cov[:, 2, 1] = s["PE"]
    chol = np.zeros_like(cov)
    for l in range(2, lmax + 1):                       # through the correlation matrix, which is well conditioned
        d = np.sqrt(np.diag(cov[l]))
        chol[l] = d[:, None] * np.linalg.cholesky(cov[l] / np.outer(d, d))
    gen = rng.stream(seed, "lensed sky")
    re, im = gen.standard_normal((3, ell.size)), gen.standard_normal((3, ell.size))
    z = (re + 1j * im) / np.sqrt(2.0)
    z[:, m == 0] = re[:, m == 0]
    alm = np.zeros((3, ell.size), dtype=np.complex128)
    for i in range(3):                                 # lower-triangular: each field from the normals up to its own
        for j in range(i + 1):
            alm[i] += chol[:, i, j][ell] * z[j]
    return alm[0], alm[1], alm[2]


def lensed_waves(seed, cosmology="project", lensing=1.0, pol=False, lmax_out=LMAX_OUT, lmax_unl=LMAX_UNL):
    """The lensed sky's waves to lmax_out, before any blur: T alone, or (T, E, B) with `pol`. `lensing` scales the
    potential's power (A_L); 0 gives the unlensed sky."""
    return lens(*draw(seed, cosmology, lmax_unl), lensing=lensing, pol=pol, lmax_out=lmax_out, lmax_unl=lmax_unl)


def lens(t, e, p, lensing=1.0, pol=False, lmax_out=LMAX_OUT, lmax_unl=LMAX_UNL):
    """`lensed_waves` from waves already drawn, so that one draw can be lensed by more than one amplitude."""
    import lenspyx
    from lenspyx.remapping.utils_geom import Geom
    keep = hp.Alm.getidx(lmax_unl, *hp.Alm.getlm(lmax_out))
    if lensing == 0:
        return (t[keep], e[keep], np.zeros_like(e[keep])) if pol else t[keep]
    ell = np.arange(lmax_unl + 1)
    dlm = hp.almxfl(p, np.sqrt(ell * (ell + 1.0) * lensing))
    geometry = ("gl", {"lmax": lmax_unl})
    maps = lenspyx.lensing.alm2lenmap([t, e] if pol else t, dlm, geometry=geometry, epsilon=1e-7, nthreads=1, pol=pol)
    grid = Geom.get_gl_geometry(lmax_unl)
    if not pol:
        m = np.atleast_2d(maps)[0]
        return grid.map2alm(np.ascontiguousarray(m, dtype=np.float64), lmax_out, lmax_out, 1)
    tl = grid.map2alm(np.ascontiguousarray(maps[0], dtype=np.float64), lmax_out, lmax_out, 1)
    el, bl = grid.map2alm_spin(np.ascontiguousarray(np.array(maps[1:3]), dtype=np.float64), 2, lmax_out, lmax_out, 1)
    return tl, el, bl


@lru_cache(maxsize=2)
def unevenness_full(nside=NSIDE):
    """The noise's strength over the sky, relative to its average, made smooth at nside from the stored map."""
    u = inputs.noise_unevenness()
    lmax = 3 * hp.npix2nside(u.size) - 1
    return hp.alm2map(hp.map2alm(u, lmax=lmax, iter=3), nside, lmax=lmax)


def noise_map(seed, kind="even", nside=NSIDE, lmax=LMAX_OUT):
    """The full map's noise for this seed, in µK: the measured spectrum (stream "noise by multipole", as
    `skies.full_waves`), even over the sky or made uneven as the real noise is."""
    n = hp.alm2map(skies.full_waves(seed, lmax, sky=False), nside, lmax=lmax)
    if kind == "uneven":
        n = n * unevenness_full(nside)
    elif kind != "even":
        raise ValueError(kind)
    return n


def lensed_sky(seed, cosmology="project", lensing=1.0, noise="even", lmax=LMAX_OUT):
    """One fresh sky as SMICA's full map would show it, in µK at Nside 2048: lensed, blurred as SMICA is, with its
    pixels, and with noise (`noise` "even", "uneven" or None)."""
    alm = hp.almxfl(lensed_waves(seed, cosmology, lensing, lmax_out=lmax), skies.full_window(lmax))
    m = hp.alm2map(alm, NSIDE, lmax=lmax)
    if noise:
        m = m + noise_map(seed, noise, lmax=lmax)
    return m
