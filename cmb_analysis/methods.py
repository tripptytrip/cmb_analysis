"""The methods that are compared (docs/plan.md, "The ingredients"; docs/prereg/stage2-look.md §4).

Each method is a `harness.Search`: for each of the eleven radii, one number per multipole that the map's waves are
multiplied by. All read multipoles 2 up to the setting's top, except the plain disk average, which is the plain
average of the map.

    M0  disk average     the average over the disk
    M1  ring contrast    the disk less the ring around it of the same area
    M2  Mexican hat      the spherical Mexican-hat wavelet whose positive middle has the radius
    M3  needlet          a band of multipoles with smooth edges, centred where that Mexican hat peaks
    M4  matched filter   one for each shape: the pattern's transform over what the map holds
    M5  edge finder      a thin ring just inside the radius less one just outside
"""
import numpy as np

from . import floor, harness, shapes

EDGE_RING_WAVES = 2.0            # the edge finder's rings are this many of the finest waves wide
NEEDLET_B = 2.0                  # a needlet reads multipoles from 1/B to B times its centre
PEAK = 2.0                       # the Mexican hat matched to a disk of radius R peaks at multipole PEAK / R (radians)
BANDS = 3                        # a matched filter is split into this many bands of equal information


def _from_2(k):
    k = np.array(k, dtype=np.float64)
    k[:2] = 0.0
    return k


def _area(radius_deg):
    return 2 * np.pi * (1.0 - np.cos(np.radians(radius_deg)))


def ring_contrast_filter(radius_deg, top):
    """The average over the disk less the average over the ring around it that has the same area."""
    outer = np.degrees(np.arccos(max(-1.0, 2.0 * np.cos(np.radians(radius_deg)) - 1.0)))
    disk, both = shapes.disk_transform(radius_deg, top), shapes.disk_transform(outer, top)
    return _from_2((2.0 * disk - both) / _area(radius_deg))


def transform_of(profile, reach, lmax):
    """The Legendre transform of a round profile given as a function of the angle (radians), zero beyond `reach`:
    2 pi times the integral of profile * P_l(cos angle) * sin angle. 16-point Gauss-Legendre on panels each holding
    at most half a wave of P_lmax."""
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


def mexican_hat_profile(theta, scale):
    """The spherical Mexican-hat wavelet of this scale (radians), up to a constant: the flat Mexican hat carried
    onto the sphere by y = 2 tan(angle / 2)."""
    y = 2.0 * np.tan(0.5 * theta)
    return (1.0 + 0.25 * y * y) ** 2 * (2.0 - (y / scale) ** 2) * np.exp(-0.5 * (y / scale) ** 2)


def mexican_hat_filter(radius_deg, top):
    """The Mexican hat whose positive middle has this radius: its scale is the radius over root 2, the scale at
    which a Mexican hat answers a disk of that radius most strongly."""
    scale = np.radians(radius_deg) / np.sqrt(2.0)
    reach = min(0.999 * np.pi, 2.0 * np.arctan(0.5 * 9.0 * scale))     # beyond 9 scales the wavelet is nothing
    return _from_2(transform_of(lambda theta: mexican_hat_profile(theta, scale), reach, top))


def _needlet_step(t, b):
    """The smooth step of the usual needlet: 1 up to 1/b, 0 from 1, and between them the running integral of
    exp(-1 / (1 - u^2))."""
    u = np.linspace(-1.0, 1.0, 20_001)
    f = np.zeros_like(u)
    f[1:-1] = np.exp(-1.0 / (1.0 - u[1:-1] ** 2))
    psi = np.concatenate([[0.0], np.cumsum(0.5 * (f[1:] + f[:-1]) * np.diff(u))])
    psi /= psi[-1]
    t = np.asarray(t, dtype=np.float64)
    inner = np.interp(1.0 - 2.0 * b / (b - 1.0) * (t - 1.0 / b), u, psi)
    return np.where(t <= 1.0 / b, 1.0, np.where(t >= 1.0, 0.0, inner))


def needlet_filter(radius_deg, top):
    """A band of multipoles from 1/B to B times the centre PEAK / R, with the usual needlet's smooth edges."""
    xi = np.arange(top + 1) * np.radians(radius_deg) / PEAK
    return _from_2(np.sqrt(np.clip(_needlet_step(xi / NEEDLET_B, NEEDLET_B) - _needlet_step(xi, NEEDLET_B), 0.0, None)))


def edge_filter(radius_deg, top):
    """The average over a thin ring just inside the radius less the average over one just outside."""
    width = EDGE_RING_WAVES * 180.0 / top
    inner, at, outer = (shapes.disk_transform(r, top) for r in (radius_deg - width, radius_deg, radius_deg + width))
    return _from_2((at - inner) / (_area(radius_deg) - _area(radius_deg - width))
                   - (outer - at) / (_area(radius_deg + width) - _area(radius_deg)))


def band_edges(shape, radius_deg, setting):
    """Where a matched filter is cut into bands holding equal shares of the pattern's information: the last
    multipole of each band but the top one."""
    top = setting.top
    ell = np.arange(top + 1)
    t = floor.template(shape, radius_deg, setting.source)[: top + 1]
    info = np.zeros(top + 1)
    info[2:] = (2 * ell[2:] + 1) / (4 * np.pi) * t[2:] ** 2 / floor.whole_sky_strength(setting.source)[2: top + 1]
    share = np.cumsum(info) / info.sum()
    cuts, least = [], 2
    for b in range(1, BANDS):
        cut = int(np.searchsorted(share, b / BANDS))               # the first multipole at which the share is reached
        cut = min(max(cut, least), top - (BANDS - b))              # every band keeps at least one multipole
        cuts.append(cut)
        least = cut + 1
    return cuts


# ---------------------------------------------------------------- the methods, ready to search

def disk_average(setting):
    return harness.Search(setting, [harness.disk_filter(r, setting) for r in shapes.RADII], name="disk average")


def ring_contrast(setting):
    return harness.Search(setting, [ring_contrast_filter(r, setting.top) for r in shapes.RADII], name="ring contrast")


def mexican_hat(setting):
    return harness.Search(setting, [mexican_hat_filter(r, setting.top) for r in shapes.RADII], name="Mexican hat")


def needlet(setting):
    return harness.Search(setting, [needlet_filter(r, setting.top) for r in shapes.RADII], name="needlet")


def edge_finder(setting):
    return harness.Search(setting, [edge_filter(r, setting.top) for r in shapes.RADII], name="edge finder")


def matched(shape, setting):
    """The matched filter for one shape, at the eleven radii. It reports the size of the pattern it is tuned to."""
    return harness.Search(setting, [harness.matched_filter(shape, r, setting) for r in shapes.RADII],
                          sizes=[harness.pattern_size(shape, r) for r in shapes.RADII], name=f"matched filter, {shape}",
                          tuned=[(shape, r) for r in shapes.RADII])


def matched_band(shape, band, setting):
    """One band (0 coarse, 1 medium, 2 fine) of the matched filter for a shape."""
    kernels = []
    for r in shapes.RADII:
        cuts = [1] + band_edges(shape, r, setting) + [setting.top]
        k = harness.matched_filter(shape, r, setting).copy()
        keep = np.zeros(setting.top + 1, dtype=bool)
        keep[cuts[band] + 1: cuts[band + 1] + 1] = True
        k[~keep] = 0.0
        kernels.append(k)
    return harness.Search(setting, kernels, sizes=[harness.pattern_size(shape, r) for r in shapes.RADII],
                          name=f"matched filter, {shape}, {('coarse', 'medium', 'fine')[band]} band",
                          tuned=[(shape, r) for r in shapes.RADII])
