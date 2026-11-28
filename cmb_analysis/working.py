"""Working maps: how any sky, real or simulated, is brought to a coarse grid (docs/prereg/stage0.md §2).

A coarse map is a full map smoothed and resampled, at Planck's fixed pairs of grid and smoothing. A map is first
masked (masked pixels at zero, the average of the kept pixels taken away), then split into waves, each wave is
rescaled from the old blur to the new one, and the map is rebuilt on the new grid. Maps here are in HEALPix RING
order and in µK.
"""
import numpy as np
import healpy as hp

# name: (Nside, smoothing FWHM in arcminutes). Planck's pairs.
PAIRS = {"base": (256, 40.0), "w128": (128, 80.0), "w64": (64, 160.0), "w32": (32, 320.0), "w16": (16, 640.0)}
# Finer than the base, and made straight from the full map as the base is. Planck's pair for this grid too.
# `w512s` is the same map not cut: weakened by the mask's share everywhere, with no pixel set to nothing. A cut
# spills large-scale strength into fine waves (stage 1); the mask's share, which is smooth, hardly does.
FINE = {"w512": (512, 20.0), "w512s": (512, 20.0)}
NOT_CUT = {"w512s": "w512"}       # a map that is not cut, and the map whose mask it shares
KEEP_SHARE = 0.9          # a coarse pixel is kept if at least this share of the sky that fed it was unmasked
EDGE_SHARE = 0.99         # kept pixels below this share are "near the mask's edge"
SHARE_STEPS = 65535       # shares are stored as whole numbers out of this, so thresholds are exact everywhere


def lmax_of(nside):
    """The highest multipole a grid can hold: three times Nside, less one."""
    return 3 * nside - 1


def pair(name):
    """The grid and the smoothing of a working map, the base, a coarser one or a finer one."""
    return PAIRS[name] if name in PAIRS else FINE[name]


def window(nside, fwhm_arcmin, lmax=None):
    """What a working map's smoothing and its grid's pixels do to each multipole."""
    lmax = lmax_of(nside) if lmax is None else lmax
    return hp.gauss_beam(np.radians(fwhm_arcmin / 60.0), lmax=lmax) * hp.pixwin(nside, lmax=lmax)


def masked(m, keep):
    """Masked pixels at zero, and the average of the kept pixels taken away."""
    out = np.where(keep, m, 0.0).astype(np.float64)
    out[keep] -= out[keep].mean()
    return out


def waves(m, lmax):
    """Split a map into waves up to multipole lmax."""
    return hp.map2alm(m, lmax=lmax, iter=1)


def rebuild(alm, lmax_in, factor, nside_out):
    """Rescale waves by `factor` (one number per multipole, up to the new grid's limit) and rebuild a map."""
    lmax_out = len(factor) - 1
    if lmax_out != lmax_in:
        alm = hp.resize_alm(alm, lmax_in, lmax_in, lmax_out, lmax_out)
    return hp.alm2map(hp.almxfl(alm, factor), nside_out, lmax=lmax_out)


def full_to_factor(name, blur_in, nside_in=2048):
    """The rescaling from a full map to a working map made straight from it (the base, or a finer one):
    (new smoothing x new pixels) / (the map's own blur x its pixels).

    The SMICA blur table is zero at multipoles 0 and 1, so there the blur is taken as 1.
    """
    nside, fwhm = pair(name)
    lmax = lmax_of(nside)
    blur = np.array(blur_in[: lmax + 1], dtype=np.float64)
    blur[:2] = 1.0
    return window(nside, fwhm) / (blur * hp.pixwin(nside_in, lmax=lmax))


def full_to_base_factor(blur_in, nside_in=2048):
    """The rescaling from a full map to the base."""
    return full_to_factor("base", blur_in, nside_in)


def base_to_coarse_factor(name):
    """The rescaling from the base to a coarser working map."""
    nside, fwhm = PAIRS[name]
    lmax = lmax_of(nside)
    return window(nside, fwhm) / window(*PAIRS["base"], lmax=lmax)


def to_coarse(masked_base_map, name, keep):
    """Bring a masked base map down to the working map `name`, and mask it there with `keep`."""
    lmax = lmax_of(PAIRS["base"][0])
    return masked(rebuild(waves(masked_base_map, lmax), lmax, base_to_coarse_factor(name), PAIRS[name][0]), keep)


def to_share(x):
    """A share of unmasked sky as a whole number out of SHARE_STEPS."""
    return np.clip(np.rint(np.asarray(x) * SHARE_STEPS), 0, SHARE_STEPS).astype(np.uint16)


def coarse_shares(keep_base):
    """For each coarser working map, the share of each pixel's sky that the base mask kept."""
    nside, _ = PAIRS["base"]
    alm = waves(keep_base.astype(np.float64), lmax_of(nside))
    return {name: to_share(rebuild(alm, lmax_of(nside), base_to_coarse_factor(name), PAIRS[name][0]))
            for name in PAIRS if name != "base"}
