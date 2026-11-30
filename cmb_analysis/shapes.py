"""The round patterns the search looks for (docs/plan.md, "Shapes"; docs/prereg/stage1.md §2).

A pattern is round: its value depends only on the angle from its centre. It has a shape, a radius R and a strength.
Six shapes, from the sharpest edge to no edge at all:

    disk      flat, 1 inside R and 0 outside
    edge025   the disk seen through a Gaussian blur 0.25 degrees wide (full width at half height)
    edge1     the same with a blur 1 degree wide
    edge3     the same with a blur 3 degrees wide
    ramp      falls in a straight line in the cosine of the angle, from 1 at the centre to 0 at R
    bump      a Gaussian with standard deviation R/2, no edge anywhere

A pattern's strength multiplies its shape. For the disk and its blurred versions the strength is the height of the
unblurred disk; for the ramp and the bump it is the value at the centre.

Two more shapes, the ones the theory of a collision names (docs/theory-edge.md), are kept apart from the six so that
everything built on the six stays as it was (stage 4b):

    ramp1     the ramp seen through a Gaussian blur 1 degree wide: the rounded ramp
    ramp2     the ramp squared, ((cos angle - cos R) / (1 - cos R))^2 inside R: the squared start

Their strength is the value at the centre of the unblurred shape.

What the rest of the code uses is a shape's Legendre transform s_l, with which

    shape(angle) = sum over l of (2l+1)/(4 pi) * s_l * P_l(cos angle)

Angles are in degrees at this module's doors and in radians inside.
"""
import numpy as np

SHAPES = ("disk", "edge025", "edge1", "edge3", "ramp", "bump")
BLUR = {"edge025": 0.25, "edge1": 1.0, "edge3": 3.0}          # full width at half height, degrees
THEORY = ("ramp1", "ramp2")                                   # the theory's two shapes, kept apart from the six
ROUNDING = 1.0                                                # the rounded ramp's blur, full width at half height, degrees
RADII = (2, 3, 5, 7, 10, 15, 20, 30, 45, 60, 90)              # degrees
BUMP_WIDTH = 0.5                                              # the bump's standard deviation, as a share of R


def legendre(lmax, x):
    """P_0 to P_lmax at each x: an array of shape (lmax + 1, len(x))."""
    x = np.atleast_1d(np.asarray(x, dtype=np.float64))
    out = np.empty((lmax + 1, x.size))
    out[0] = 1.0
    if lmax >= 1:
        out[1] = x
    for ell in range(2, lmax + 1):
        out[ell] = ((2 * ell - 1) * x * out[ell - 1] - (ell - 1) * out[ell - 2]) / ell
    return out


def _cap_integrals(lmax, c):
    """I_l = the integral of P_l(x) from c to 1, for l = 0 to lmax."""
    p = legendre(lmax + 1, c)[:, 0]
    out = np.empty(lmax + 1)
    out[0] = 1.0 - c
    ell = np.arange(1, lmax + 1)
    out[1:] = (p[ell - 1] - p[ell + 1]) / (2 * ell + 1)
    return out


def disk_transform(radius_deg, lmax):
    """The flat disk's Legendre transform, in closed form."""
    return 2 * np.pi * _cap_integrals(lmax, np.cos(np.radians(radius_deg)))


def ramp_transform(radius_deg, lmax):
    """The ramp's Legendre transform, in closed form."""
    c = np.cos(np.radians(radius_deg))
    i = _cap_integrals(lmax + 1, c)                                     # I_0 .. I_{lmax+1}
    j = np.empty(lmax + 1)                                              # J_l = the integral of x P_l(x) from c to 1
    j[0] = (1.0 - c * c) / 2.0
    ell = np.arange(1, lmax + 1)
    j[1:] = ((ell + 1) * i[ell + 1] + ell * i[ell - 1]) / (2 * ell + 1)
    return 2 * np.pi * (j - c * i[: lmax + 1]) / (1.0 - c)


def bump_transform(radius_deg, lmax):
    """The bump's Legendre transform, by quadrature in the angle: 16-point Gauss-Legendre on panels each holding at
    most half a wave of P_lmax."""
    sigma = BUMP_WIDTH * np.radians(radius_deg)
    reach = min(np.pi, 9.0 * sigma)                                      # beyond 9 sigma the bump is below 1e-17
    panels = int(max(8, np.ceil(reach * (lmax + 1) / np.pi)))
    nodes, weights = np.polynomial.legendre.leggauss(16)
    edges = np.linspace(0.0, reach, panels + 1)
    half = 0.5 * (edges[1:] - edges[:-1])[:, None]
    theta = (edges[:-1, None] + half * (nodes[None, :] + 1.0)).ravel()
    f = (np.exp(-0.5 * (theta / sigma) ** 2) * np.sin(theta) * (half * weights[None, :]).ravel())
    x = np.cos(theta)
    out = np.empty(lmax + 1)
    before, now = np.ones_like(x), x.copy()
    out[0] = f.sum()
    if lmax >= 1:
        out[1] = f @ now
    for ell in range(2, lmax + 1):
        before, now = now, ((2 * ell - 1) * x * now - (ell - 1) * before) / ell
        out[ell] = f @ now
    return 2 * np.pi * out


def _panels(profile, reach, lmax):
    """2 pi times the integral of profile(angle) * P_l(cos angle) * sin(angle) from 0 to `reach`, for l = 0 to lmax:
    16-point Gauss-Legendre on panels each holding at most half a wave of P_lmax."""
    panels = int(max(8, np.ceil(reach * (lmax + 1) / np.pi)))
    nodes, weights = np.polynomial.legendre.leggauss(16)
    edges = np.linspace(0.0, reach, panels + 1)
    half = 0.5 * (edges[1:] - edges[:-1])[:, None]
    theta = (edges[:-1, None] + half * (nodes[None, :] + 1.0)).ravel()
    f = profile(theta) * np.sin(theta) * (half * weights[None, :]).ravel()
    x = np.cos(theta)
    out = np.empty(lmax + 1)
    before, now = np.ones_like(x), x.copy()
    out[0] = f.sum()
    if lmax >= 1:
        out[1] = f @ now
    for ell in range(2, lmax + 1):
        before, now = now, ((2 * ell - 1) * x * now - (ell - 1) * before) / ell
        out[ell] = f @ now
    return 2 * np.pi * out


def ramp2_transform(radius_deg, lmax):
    """The squared start's Legendre transform, by quadrature in the angle. (A closed form exists, but for small
    radii it loses three or four figures at low multipoles to cancellation.)"""
    r = np.radians(radius_deg)
    c = np.cos(r)
    return _panels(lambda theta: ((np.cos(theta) - c) / (1.0 - c)) ** 2, r, lmax)


def blur_factor(width_deg, lmax):
    """What a Gaussian blur of this full width at half height does to each multipole."""
    sigma = np.radians(width_deg) / np.sqrt(8.0 * np.log(2.0))
    ell = np.arange(lmax + 1)
    return np.exp(-0.5 * ell * (ell + 1) * sigma ** 2)


def transform(shape, radius_deg, lmax):
    """s_l for l = 0 to lmax."""
    if shape == "disk":
        return disk_transform(radius_deg, lmax)
    if shape in BLUR:
        return disk_transform(radius_deg, lmax) * blur_factor(BLUR[shape], lmax)
    if shape == "ramp":
        return ramp_transform(radius_deg, lmax)
    if shape == "bump":
        return bump_transform(radius_deg, lmax)
    if shape == "ramp1":
        return ramp_transform(radius_deg, lmax) * blur_factor(ROUNDING, lmax)
    if shape == "ramp2":
        return ramp2_transform(radius_deg, lmax)
    raise KeyError(f"unknown shape {shape!r}")


def profile(shape, radius_deg, angle_deg):
    """The shape itself at each angle from the centre (strength 1). For the blurred disks this is a sum over
    multipoles taken far enough for the blur to have removed the rest."""
    theta = np.radians(np.atleast_1d(np.asarray(angle_deg, dtype=np.float64)))
    r = np.radians(radius_deg)
    if shape == "disk":
        return (theta <= r).astype(np.float64)
    if shape == "ramp":
        return np.where(theta <= r, (np.cos(theta) - np.cos(r)) / (1.0 - np.cos(r)), 0.0)
    if shape == "bump":
        return np.exp(-0.5 * (theta / (BUMP_WIDTH * r)) ** 2)
    if shape == "ramp2":
        return np.where(theta <= r, ((np.cos(theta) - np.cos(r)) / (1.0 - np.cos(r))) ** 2, 0.0)
    if shape in BLUR or shape == "ramp1":
        sigma = np.radians(BLUR.get(shape, ROUNDING)) / np.sqrt(8.0 * np.log(2.0))
        lmax = int(np.ceil(8.5 / sigma))                                 # the blur factor is below 1e-15 there
        return synthesis(transform(shape, radius_deg, lmax), theta)
    raise KeyError(f"unknown shape {shape!r}")


def synthesis(coefficients, theta):
    """sum over l of (2l+1)/(4 pi) * coefficients_l * P_l(cos theta), at each theta (radians)."""
    coefficients = np.asarray(coefficients, dtype=np.float64)
    x = np.cos(np.atleast_1d(theta))
    lmax = coefficients.size - 1
    weight = (2 * np.arange(lmax + 1) + 1) / (4 * np.pi) * coefficients
    total = np.full(x.shape, weight[0])
    if lmax == 0:
        return total
    before, now = np.ones_like(x), x.copy()
    total = total + weight[1] * now
    for ell in range(2, lmax + 1):
        before, now = now, ((2 * ell - 1) * x * now - (ell - 1) * before) / ell
        total += weight[ell] * now
    return total
