#!/usr/bin/env python
"""How strong must a round pattern be before the best possible detector could see it?

    python -I scripts/detectability.py DERIVED_DIR

For a pattern of known shape at a known place, added to a Gaussian background of known
spectrum, the best possible test is the matched filter, and its signal-to-noise is

    SNR^2 = sum over l of (2l+1)/(4 pi) * (shape_l * beam_l)^2 / (C_l * beam_l^2 + N_l)

where shape_l is the pattern's Legendre transform, C_l the background's spectrum, beam_l
the map's blur and N_l the instrument noise. Nothing can beat it, so this is a floor on
what any search can find. It assumes the whole sky is usable and that the place and size
are known in advance: masking and searching both make the real threshold higher.

Uses the best-fit spectrum, the beam and the half-mission noise already reduced by
reduce_maps.py. Amplitudes are in uK at the centre of the pattern.
"""
import json
import sys
from pathlib import Path

import numpy as np
import healpy as hp

D = Path(sys.argv[1])
spec = json.loads((D / "spectra.json").read_text())
harm = json.loads((D / "harmonics.json").read_text())
smica = json.loads((D / "smica.json").read_text())

LMAX = harm["lmax"]
ell = np.arange(LMAX + 1)
th = np.array(spec["theory"]["rows"])
cl = np.zeros(LMAX + 1)
sel = th[:, 0] <= LMAX
cl[th[sel, 0].astype(int)] = th[sel, 1] * 2 * np.pi / (th[sel, 0] * (th[sel, 0] + 1))      # uK^2
beam = np.array(smica["beam"]["int"])[: LMAX + 1] * np.array(harm["pixwin_2048"])
noise = np.array(harm["noise"]["TT"]) * 1e12                                                # uK^2
total = cl * beam ** 2 + noise


def shapes(radius_deg):
    """Three round patterns of the same radius, each 1 at the centre."""
    r = np.radians(radius_deg)
    theta = np.linspace(0, min(np.pi, 4 * r), 400_001)
    inside = theta <= r
    return theta, {
        "flat disk with a sharp edge": inside.astype(float),
        "ramp falling to zero at the edge": np.where(inside, (np.cos(theta) - np.cos(r)) / (1 - np.cos(r)), 0.0),
        "smooth bump (Gaussian, same width)": np.exp(-0.5 * (theta / (r / 2)) ** 2),
    }


print(f"multipoles 2 to {LMAX}; whole sky; place and size known in advance")
print(f"{'radius':>7}  {'shape':38s} {'1-sigma':>9} {'5-sigma':>9}   half of the signal-to-noise comes from multipoles above")
for radius in (2, 5, 10, 25, 45):
    theta, family = shapes(radius)
    for name, profile in family.items():
        bl = hp.beam2bl(profile, theta, LMAX)            # 2 pi * integral of profile * P_l(cos theta) sin theta
        per_l = (2 * ell + 1) / (4 * np.pi) * (bl * beam) ** 2 / np.where(total > 0, total, np.inf)
        per_l[:2] = 0                                    # the map carries no average level and no dipole
        snr2 = per_l.sum()
        half = int(ell[np.searchsorted(np.cumsum(per_l), snr2 / 2)])
        print(f"{radius:6d}°  {name:38s} {1 / np.sqrt(snr2):8.2f}  {5 / np.sqrt(snr2):8.1f}   {half}")
