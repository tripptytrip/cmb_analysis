"""The floor: the best any method could do for a pattern of known shape, size and place (docs/plan.md, rule 2).

For a pattern of known shape at a known place, added to a Gaussian background of known strengths, the best possible
test is the matched filter, and its signal-to-noise for a pattern of strength 1 is

    SNR^2 = sum over l of (2l+1)/(4 pi) * t_l^2 / total_l

where t_l is the pattern's transform as the map shows it and total_l is what the map holds at multipole l. The
strength at which this equals 1 is the floor's **one-sigma strength**. Nothing can do better on a whole sky, and a
mask can only take data away.

The floor here is for one working map and for the multipoles its filters may use: 2 up to twice Nside (stage 0 found
that a grid holds the multipoles above that only roughly).
"""
import numpy as np

from . import inputs, shapes, working


def band(name):
    """The highest multipole a filter on this working map may use on a whole sky: twice Nside."""
    return 2 * working.pair(name)[0]


def shown(name):
    """What this working map's smoothing and pixels do to each multipole, 0 up to the grid's limit."""
    return working.window(*working.pair(name))


def whole_sky_strength(name):
    """What the working map holds at each multipole on a whole sky: the model's strength as the map shows it, plus
    the instrument noise brought down the same way. Multipoles 0 up to the grid's limit; 0 and 1 are zero."""
    lmax = working.lmax_of(working.pair(name)[0])
    if name in working.FINE:
        factor = working.full_to_factor(name, inputs.blur())
    else:
        factor = working.full_to_base_factor(inputs.blur())[: lmax + 1]
        if name != "base":
            factor = factor * working.base_to_coarse_factor(name)
    return inputs.model_strength(lmax) * shown(name) ** 2 + inputs.noise_strength(name)[: lmax + 1] * factor ** 2


def template(shape, radius_deg, name):
    """The pattern's transform as this working map shows it on a whole sky. Multipoles 0 and 1 are left out: the
    maps carry no average level and no dipole."""
    lmax = working.lmax_of(working.pair(name)[0])
    t = shapes.transform(shape, radius_deg, lmax) * shown(name)
    t[:2] = 0.0
    return t


def one_sigma(shape, radius_deg, name, top=None, total=None):
    """The floor's one-sigma strength, in the units of the map (µK), for filters that use multipoles 2 to `top`
    (left out: twice Nside)."""
    top = band(name) if top is None else top
    ell = np.arange(2, top + 1)
    t = template(shape, radius_deg, name)[2: top + 1]
    total = whole_sky_strength(name)[2: top + 1] if total is None else np.asarray(total)[2: top + 1]
    return float(1.0 / np.sqrt(np.sum((2 * ell + 1) / (4 * np.pi) * t ** 2 / total)))
