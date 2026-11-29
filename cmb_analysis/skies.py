"""Empty skies: a random texture with the model's strengths, as the real map would show it (docs/prereg/stage0.md §3).

A sky is made on the base grid from one seed. Two things are random: the background's waves (stream `sky`) and the
instrument noise's (stream `noise`). Either can be switched off, and is then not drawn.

A finer sky (stage 4) is made on its own grid, from its own two streams, with its waves drawn multipole by
multipole: the waves up to any multipole are then the same however far up the draw goes, so one seed gives the same
sky at every fineness. A finer sky of a seed is not the base sky of that seed.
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


def draw_waves_by_multipole(gen, strength):
    """Random waves with the given C_l, in healpy's order, drawn multipole by multipole: multipole l takes the
    2l+1 numbers from the l-squared-th on, the first for m = 0 and then a pair for each m from 1 to l."""
    lmax = len(strength) - 1
    ell, m = hp.Alm.getlm(lmax)
    normals = gen.standard_normal((lmax + 1) ** 2)
    first = ell * ell
    re = normals[first + np.where(m == 0, 0, 2 * m - 1)]
    im = normals[first + 2 * m]
    size = np.sqrt(strength[ell])
    alm = (re + 1j * im) * (size / np.sqrt(2.0))
    alm[m == 0] = re[m == 0] * size[m == 0]
    return alm


def fine_waves(seed, name="w512", *, sky=True, noise=True, lmax=None):
    """The waves of an empty sky as the finer working map `name` would show them if nothing were masked, up to the
    grid's limit (or to `lmax`, which gives the same waves as far as it goes)."""
    nside, fwhm = working.pair(name)
    lmax = working.lmax_of(nside) if lmax is None else lmax
    alm = np.zeros(hp.Alm.getsize(lmax), dtype=np.complex128)
    if sky:
        alm += hp.almxfl(draw_waves_by_multipole(rng.stream(seed, "sky by multipole"), inputs.model_strength(lmax)),
                         working.window(nside, fwhm, lmax))
    if noise:
        alm += hp.almxfl(draw_waves_by_multipole(rng.stream(seed, "noise by multipole"), inputs.noise_strength(name)[: lmax + 1]),
                         working.full_to_factor(name, inputs.blur())[: lmax + 1])
    return alm


FULL_NSIDE, FULL_LMAX = 2048, 4096           # a sky made at full resolution: the full grid, and SMICA's blur table's reach


def full_window(lmax=FULL_LMAX):
    """What the full map does to each multipole: SMICA's blur (taken as 1 at multipoles 0 and 1) and the full grid's
    pixel factor."""
    blur = np.array(inputs.blur()[: lmax + 1], dtype=np.float64)
    blur[:2] = 1.0
    return blur * hp.pixwin(FULL_NSIDE, lmax=lmax)


def full_waves(seed, lmax=FULL_LMAX, *, sky=True, noise=True):
    """The waves of an empty sky as the full map would show them, up to lmax, drawn multipole by multipole from the
    finer skies' own streams. Up to multipole 1535 they are the finer sky's of the same seed, before that map's own
    smoothing: the two differ only in what the full map holds above it."""
    alm = np.zeros(hp.Alm.getsize(lmax), dtype=np.complex128)
    if sky:
        alm += hp.almxfl(draw_waves_by_multipole(rng.stream(seed, "sky by multipole"), inputs.model_strength(lmax)), full_window(lmax))
    if noise:
        alm += draw_waves_by_multipole(rng.stream(seed, "noise by multipole"), inputs.noise_strength("full")[: lmax + 1])
    return alm


def full_sky(seed, lmax=FULL_LMAX, **kw):
    """The full map of an empty sky, in µK, on the full grid."""
    return hp.alm2map(full_waves(seed, lmax, **kw), FULL_NSIDE, lmax=lmax)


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
    if name in working.FINE:
        nside, _ = working.pair(name)
        return hp.alm2map(fine_waves(seed, name), nside, lmax=working.lmax_of(nside))
    nside, _ = working.PAIRS["base"]
    lmax = working.lmax_of(nside)
    alm = base_waves(seed)
    if name == "base":
        return hp.alm2map(alm, nside, lmax=lmax)
    return working.rebuild(alm, lmax, working.base_to_coarse_factor(name), working.PAIRS[name][0])
