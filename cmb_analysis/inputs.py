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
def noise_strength():
    """The instrument noise's C_l in the full map, in µK², for multipoles 0 to 767."""
    return np.loadtxt(HERE / "noise_tt.txt")[:, 1]


@lru_cache(maxsize=None)
def masks():
    """Working masks. For each working map: `share` (unmasked share of each pixel's sky, 0 to 1) and `keep`.

    `base_hm` is the base mask with the half-mission missing pixels removed as well, for the noise check.
    """
    out = {}
    with np.load(HERE / "masks.npz") as z:
        for name in z.files:
            stored = z[name]
            out[name] = {"share": stored / working.SHARE_STEPS,
                         "keep": stored >= int(np.ceil(working.KEEP_SHARE * working.SHARE_STEPS)),
                         "edge": stored < int(np.ceil(working.EDGE_SHARE * working.SHARE_STEPS))}
    return out
