"""The measured statistics of the real sky that every simulated sky is built from (cmb_analysis/inputs/README.md).

Made once by `experiments/stage0.py inputs` from the Planck files and kept in the repository: the model's strengths,
the cleaned map's blur, the noise's strengths and the working masks. The real sky's map is not among them.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import working

HERE = Path(__file__).resolve().parent / "inputs"
THEORY = "COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt"


@lru_cache(maxsize=None)
def model_strength(lmax=767):
    """The best-fit model's C_l for temperature, in µK², for multipoles 0 to lmax (0 and 1 are zero)."""
    rows = np.loadtxt(HERE / THEORY)
    ell = rows[:, 0].astype(int)
    cl = np.zeros(max(lmax, ell.max()) + 1)
    cl[ell] = rows[:, 1] * 2 * np.pi / (rows[:, 0] * (rows[:, 0] + 1.0))      # the file gives D_l = l(l+1)C_l/2pi
    return cl[: lmax + 1]


@lru_cache(maxsize=None)
def blur():
    """The cleaned map's own blur for temperature (the SMICA file's INT_BEAM table), multipoles 0 to 4096."""
    return np.loadtxt(HERE / "blur_smica.txt")[:, 1]


@lru_cache(maxsize=None)
def noise_strength(name="base"):
    """The instrument noise's C_l in the full map, in µK²: multipoles 0 to 767 for the base and the coarser working
    maps, and 0 to the grid's limit for a finer one (measured the same way, further up; `noise_tt_fine.txt`)."""
    if name in working.FINE:
        return np.loadtxt(HERE / "noise_tt_fine.txt")[: working.lmax_of(working.FINE[name][0]) + 1, 1]
    if name == "full":
        # For a sky made at full resolution (stage 4b): the finer map's table as far as it goes, so that such a sky's
        # waves up to there are exactly a finer sky's, and above it the same measurement taken further up.
        fine = np.loadtxt(HERE / "noise_tt_fine.txt")[:, 1]
        full = np.loadtxt(HERE / "noise_tt_full.txt")[:, 1]
        return np.concatenate([fine, full[fine.size:]])
    return np.loadtxt(HERE / "noise_tt.txt")[:, 1]


@lru_cache(maxsize=None)
def noise_unevenness():
    """How the full map's noise strength varies over the sky, relative to its average over the common mask's kept
    sky (Nside 256, RING): measured from SMICA's half-mission difference by `experiments/fresh_skies.py unevenness`
    (D40)."""
    return np.load(HERE / "noise_unevenness_256.npy").astype(np.float64)


@lru_cache(maxsize=None)
def masks():
    """Working masks. For each working map: `share` (unmasked share of each pixel's sky, 0 to 1) and `keep`.

    `base_hm` is the base mask with the half-mission missing pixels removed as well, for the noise check.
    """
    out = {}
    with np.load(HERE / "masks.npz") as z:
        for name in z.files:
            out[name] = _mask(z[name])
    return out


def _mask(stored):
    return {"share": stored / working.SHARE_STEPS,
            "keep": stored >= int(np.ceil(working.KEEP_SHARE * working.SHARE_STEPS)),
            "edge": stored < int(np.ceil(working.EDGE_SHARE * working.SHARE_STEPS))}


@lru_cache(maxsize=None)
def mask(name):
    """One working map's mask: `share` and `keep`, as in `masks()`. A finer map's is kept in its own file
    (`masks_fine.npz`), so that the file every earlier result was made from stays as it was."""
    if name in working.FINE:
        with np.load(HERE / "masks_fine.npz") as z:
            m = _mask(z[working.NOT_CUT.get(name, name)])
        if name in working.NOT_CUT:
            m["keep"] = np.ones(m["keep"].shape, dtype=bool)          # nothing is cut: every pixel keeps its share
        return m
    return masks()[name]
