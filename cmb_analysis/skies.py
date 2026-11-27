"""Empty skies: a random texture with the model's strengths, as the real map would show it (docs/prereg/stage0.md §3).

A sky is made on the base grid from one seed. Two things are random: the background's waves (stream `sky`) and the
instrument noise's (stream `noise`). Either can be switched off, and is then not drawn.
"""
import numpy as np
import healpy as hp

from . import inputs, rng, working


def draw_waves(gen, strength):
    """Random waves with the given C_l: one complex number for every multipole and m, in healpy's order."""
    lmax = len(strength) - 1
    ell, m = hp.Alm.getlm(lmax)
    size = np.sqrt(strength[ell])
    re, im = gen.standard_normal(ell.size), gen.standard_normal(ell.size)
    alm = (re + 1j * im) * (size / np.sqrt(2.0))
    alm[m == 0] = re[m == 0] * size[m == 0]
    return alm


def base_waves(seed, *, sky=True, noise=True, strength_factor=1.0, pixel_factor=True):
    """The waves of an empty sky as the base map would show them if nothing were masked."""
    nside, fwhm = working.PAIRS["base"]
    lmax = working.lmax_of(nside)
    alm = np.zeros(hp.Alm.getsize(lmax), dtype=np.complex128)
    if sky:
        shown = working.window(nside, fwhm) if pixel_factor else hp.gauss_beam(np.radians(fwhm / 60.0), lmax=lmax)
        alm += hp.almxfl(draw_waves(rng.stream(seed, "sky"), inputs.model_strength(lmax) * strength_factor), shown)
    if noise:
        alm += hp.almxfl(draw_waves(rng.stream(seed, "noise"), inputs.noise_strength()[: lmax + 1]),
                         working.full_to_base_factor(inputs.blur()))
    return alm


def empty_sky(seed, *, sky=True, noise=True, mask="base", strength_factor=1.0, pixel_factor=True):
    """The masked base map of an empty sky, in µK.

    `mask` is "base", or "base_hm" for the noise check. `strength_factor` and `pixel_factor` exist only to make
    deliberately wrong skies for stage 0's predictions P3 and P4.
    """
    nside, _ = working.PAIRS["base"]
    lmax = working.lmax_of(nside)
    alm = base_waves(seed, sky=sky, noise=noise, strength_factor=strength_factor, pixel_factor=pixel_factor)
    m = inputs.masks()[mask]
    return working.masked(hp.alm2map(alm, nside, lmax=lmax) * m["share"], m["keep"])


def whole_sky(seed, name="base"):
    """What the working map `name` would show of this seed's empty sky if nothing were masked, in µK. The same sky
    as `empty_sky(seed)`, before the mask."""
    nside, _ = working.PAIRS["base"]
    lmax = working.lmax_of(nside)
    alm = base_waves(seed)
    if name == "base":
        return hp.alm2map(alm, nside, lmax=lmax)
    return working.rebuild(alm, lmax, working.base_to_coarse_factor(name), working.PAIRS[name][0])
