"""The harness: plants round patterns in empty skies and measures how strong one must be for a method to find it
(docs/plan.md, "Scoring"; docs/prereg/stage1.md).

Everything a method here does to a map is linear: its score for an empty sky with a pattern added is its score for
the empty sky plus the strength times its score for the pattern alone. So each empty sky and each pattern is put
through a method once, and for every pair the harness works out the exact strength at which that pattern in that
sky would first be found. The strength at which half of the pairs are found is the median of those.

Two methods live here: the oracle (the matched filter told the true shape, size and place, which is the ceiling)
and the disk average searched over every place and size (the baseline).
"""
from functools import lru_cache
from typing import NamedTuple

import numpy as np
import healpy as hp

from . import floor, inputs, points, rng, shapes, skies, working

TWO_SIDED_1_IN_20 = 1.959963984540054      # a Gaussian score beyond this, either way, 1 time in 20
FALSE_ALARMS = 0.05                        # 1 empty sky in 20 gives any candidate at all
MATCH_SHARE_OF_RADIUS = 0.5                # a candidate matches within half a radius of the true centre,
MATCH_MOST_DEG = 5.0                       # never more than 5 degrees away,
SIZE_FACTOR = 1.5                          # with a size within a factor of 1.5
CLEAR_SHARE = 0.7                          # a disk is searched, and a pattern counted with the rest, if this much is kept
TABLE_STEP_DEG = 0.005                     # the step of the table a pattern is drawn from

PAIRS = [(shape, radius) for shape in shapes.SHAPES for radius in shapes.RADII]      # the 66 kinds of pattern
THEORY_PAIRS = [(shape, radius) for shape in shapes.THEORY for radius in shapes.RADII]  # the theory's 22 (stage 4b)


class Setting(NamedTuple):
    """Which waves the methods read, and where they give their scores."""
    source: str        # the working map whose waves are read
    top: int           # the highest multipole read
    grid: int          # the Nside of the grid on which a searching method gives its scores


# Low resolution: the masked base map's waves up to its own Nside (above that the cut at the mask's edge leaks into
# the waves), scored on the coarsest grid that samples them.
LOW = Setting(source="base", top=256, grid=128)


# ---------------------------------------------------------------- places

def places(seed, count):
    """`count` places spread evenly at random over the sphere, as unit vectors, and a sign for each (+1, -1, +1...)."""
    gen = rng.stream(seed, "places")
    z = gen.uniform(-1.0, 1.0, count)
    phi = gen.uniform(0.0, 2.0 * np.pi, count)
    s = np.sqrt(1.0 - z * z)
    return np.column_stack([s * np.cos(phi), s * np.sin(phi), z]), np.where(np.arange(count) % 2 == 0, 1.0, -1.0)


@lru_cache(maxsize=None)
def pixel_vectors(nside):
    return np.ascontiguousarray(np.array(hp.pix2vec(nside, np.arange(hp.nside2npix(nside)))).T)


# ---------------------------------------------------------------- waves of skies and of patterns

def cut(alm, lmax_in, lmax_out):
    return alm if lmax_in == lmax_out else hp.resize_alm(alm, lmax_in, lmax_in, lmax_out, lmax_out)


def map_waves(m, setting):
    """A map's waves, up to the highest multipole the methods read."""
    lmax = working.lmax_of(working.pair(setting.source)[0])
    return cut(working.waves(m, lmax), lmax, setting.top)


def sky_map(seed, name, whole):
    """The working map `name` of this seed's empty sky: whole, or masked the way a real sky is."""
    if whole:
        return skies.whole_sky(seed, name)
    if name in working.FINE:
        return mask_like_a_sky(skies.whole_sky(seed, name), name)
    base = skies.empty_sky(seed)
    return base if name == "base" else working.to_coarse(base, name, inputs.masks()[name]["keep"])


def mask_like_a_sky(whole_map, name="base"):
    """What its mask does to a whole map on the base grid, or on a finer working map's: weakened by the mask's
    share, cut, and the average of what is kept taken away. The same steps as `skies.empty_sky`."""
    m = inputs.mask(name)
    if name in working.NOT_CUT:
        # Not cut: what masking at full resolution and then smoothing gives. The average taken away is the kept
        # sky's, so that a masked pixel reads nothing whatever the level of the map.
        share = m["share"]
        return share * (whole_map - np.sum(share * whole_map) / np.sum(share))
    return working.masked(whole_map * m["share"], m["keep"])


def both_maps(seed, name="base"):
    """This seed's empty sky on the base grid (or a finer working map's), whole and masked, from one draw."""
    whole = skies.whole_sky(seed, name)
    return whole, mask_like_a_sky(whole, name)


@lru_cache(maxsize=None)
def shown_table(shape, radius_deg, name):
    """A pattern of strength 1 as the working map `name` would show it on a whole sky, as a function of the angle
    from its centre: the angles (radians) and the values."""
    theta = np.radians(np.arange(0.0, 180.0 + TABLE_STEP_DEG / 2, TABLE_STEP_DEG))
    return theta, shapes.synthesis(floor.template(shape, radius_deg, name), theta)


def draw(shape, radius_deg, centre, name):
    """The map of a pattern of strength 1 centred at the unit vector `centre`, as the working map `name` would show
    it on a whole sky."""
    theta, values = shown_table(shape, radius_deg, name)
    cosine = np.clip(pixel_vectors(working.pair(name)[0]) @ np.asarray(centre, dtype=np.float64), -1.0, 1.0)
    return np.interp(np.arccos(cosine), theta, values)


def pattern_map(shape, radius_deg, centre, name, whole):
    """The working map `name` of a pattern of strength 1 alone: whole, or masked the way a real sky is (drawn on
    the base, weakened by the mask's share, masked, brought down)."""
    if whole:
        return draw(shape, radius_deg, centre, name)
    if name in working.FINE:
        return mask_like_a_sky(draw(shape, radius_deg, centre, name), name)
    base = mask_like_a_sky(draw(shape, radius_deg, centre, "base"))
    return base if name == "base" else working.to_coarse(base, name, inputs.masks()[name]["keep"])


# ---------------------------------------------------------------- the long way down: as the real sky is brought down

def full_mask(path):
    """The common mask at full resolution, RING order: True where kept. `path` is Planck's mask file (not in the
    repository)."""
    from astropy.io import fits
    with fits.open(path, memmap=False) as h:
        order = h[1].header["ORDERING"].strip()
        keep = np.asarray(h[1].data["TMASK"], dtype=np.float64).ravel()
    keep = hp.reorder(keep, n2r=True) if order == "NESTED" else keep
    return keep > 0.5


def reduce_full(full_map, keep_full, name="w512s"):
    """A full-resolution map brought to the working map `name` exactly as the real sky is (docs/prereg/stage0.md
    §2; docs/prereg/stage4b-look.md §3): the average of the kept pixels taken away and the masked ones set to
    nothing, at full resolution; the waves to the working map's limit; each rescaled from SMICA's blur and the full
    grid's pixels to the working map's; rebuilt. A map that is cut is then cut at its own mask as well."""
    nside_in = hp.npix2nside(full_map.size)
    nside, _ = working.pair(name)
    lmax = working.lmax_of(nside)
    alm = working.waves(working.masked(full_map, keep_full), lmax)
    out = working.rebuild(alm, lmax, working.full_to_factor(name, inputs.blur(), nside_in), nside)
    if name in working.NOT_CUT:
        return out
    return working.masked(out, inputs.mask(name)["keep"])


def long_way(seed, keep_full, name="w512s"):
    """This seed's empty sky made at full resolution and brought down the long way. Its waves up to the working map's
    limit are those of the short way's sky of the same seed (`skies.full_waves`)."""
    return reduce_full(skies.full_sky(seed), keep_full, name)


def pattern_full(shape, radius_deg, centre, lmax=skies.FULL_LMAX):
    """A pattern of strength 1 centred at the unit vector `centre`, as the full map would show it (no average level
    and no dipole), on the full grid: its waves are its transform times the full map's window, times Y*_lm there."""
    t = shapes.transform(shape, radius_deg, lmax) * skies.full_window(lmax)
    t[:2] = 0.0
    theta, phi = hp.vec2ang(np.asarray(centre, dtype=np.float64)[None, :])
    lam = points.scaled_legendre(lmax, theta)[0]                        # sorted by l, then m
    ell = np.repeat(np.arange(lmax + 1), np.arange(1, lmax + 2))
    m = np.concatenate([np.arange(l + 1) for l in range(lmax + 1)])
    alm = np.zeros(hp.Alm.getsize(lmax), dtype=np.complex128)
    alm[hp.Alm.getidx(lmax, ell, m)] = t[ell] * lam * np.exp(-1j * m * phi[0])
    return hp.alm2map(alm, skies.FULL_NSIDE, lmax=lmax)


def pattern_map_long(shape, radius_deg, centre, keep_full, name="w512s", lmax=skies.FULL_LMAX):
    """A pattern of strength 1 made at full resolution and brought down the long way, as one in the real sky would
    be."""
    return reduce_full(pattern_full(shape, radius_deg, centre, lmax), keep_full, name)


# ---------------------------------------------------------------- filters

def matched_filter(shape, radius_deg, setting, total=None):
    """The matched filter for this pattern, as one number per multipole (0 to the top), scaled so that on a whole
    sky a pattern of strength 1 at the place read gives 1. `total` is what the map holds at each multipole; left
    out, it is the whole-sky strength."""
    name, top = setting.source, setting.top
    t = floor.template(shape, radius_deg, name)[: top + 1]
    total = floor.whole_sky_strength(name) if total is None else np.asarray(total)
    k = np.zeros(top + 1)
    k[2:] = t[2:] / total[2: top + 1]
    ell = np.arange(top + 1)
    return k / np.sum((2 * ell + 1) / (4 * np.pi) * t * k)


def disk_filter(radius_deg, setting):
    """The plain average over a disk of this radius, as one number per multipole (0 to the top)."""
    return shapes.disk_transform(radius_deg, setting.top) / (2 * np.pi * (1.0 - np.cos(np.radians(radius_deg))))


@lru_cache(maxsize=None)
def keep_waves(setting):
    """The waves of the mask itself (1 where kept, 0 where masked)."""
    return map_waves(inputs.mask(setting.source)["keep"].astype(np.float64), setting)


# ---------------------------------------------------------------- the oracle: the ceiling

class Oracle:
    """The matched filter told the true shape, size and place, read exactly at that place."""

    def __init__(self, setting, vectors, total=None, kinds=None):
        self.setting = setting
        self.kinds = PAIRS if kinds is None else list(kinds)
        self.rings = points.Rings(setting.top, vectors)
        self.filters = np.array([matched_filter(shape, radius, setting, total) for shape, radius in self.kinds])  # (kinds, top+1)
        self.disks = np.array([disk_filter(radius, setting) for radius in shapes.RADII])                      # (11, top+1)

    def scores(self, alm, rows=None):
        """Every filter's output at every place (or the chosen rows of places): an array (places, kinds)."""
        return self.rings.spectra(alm, rows) @ self.filters.T

    def response(self, alm, place, kind):
        """One filter's output at one place."""
        return float(self.rings.spectra(alm, rows=[place])[0] @ self.filters[kind])

    def clear(self, whole=False):
        """For every place and radius, the share of the disk there that the working mask keeps: (places, 11)."""
        if whole:
            return np.ones((self.rings.re.shape[0], len(shapes.RADII)))
        return self.rings.spectra(keep_waves(self.setting)) @ self.disks.T


def strength_to_find(threshold, sign, score, gain):
    """The strength at which a pattern is first found, where a pattern of strength A moves the score to
    score + A * sign * gain, and found means sign * score reaching the threshold. Infinite if the gain is not
    positive; zero or less if the empty sky already passes there.

    One simplification: where the gain is not positive and the empty sky already passes by chance, the pattern
    would count as found until it grew strong enough to undo that. Such a cell is treated as never finding it. At
    the thresholds used this touches about one pair in a hundred thousand."""
    gain = np.asarray(gain, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        need = (threshold - sign * score) / gain
    return np.where(gain > 0, need, np.inf)


@lru_cache(maxsize=None)
def pattern_size(shape, radius_deg):
    """The size of a pattern, in degrees: the radius at which it has fallen to half its central value. For the disk
    and its blurred versions that is the disk's radius."""
    if shape == "ramp":
        return float(np.degrees(np.arccos(0.5 * (1.0 + np.cos(np.radians(radius_deg))))))
    if shape == "bump":
        return float(radius_deg * shapes.BUMP_WIDTH * np.sqrt(2.0 * np.log(2.0)))
    if shape == "ramp2":
        c = np.cos(np.radians(radius_deg))
        return float(np.degrees(np.arccos(c + (1.0 - c) / np.sqrt(2.0))))
    if shape == "ramp1":                                   # no closed form: read off the profile
        angle = np.linspace(0.0, radius_deg + 4 * shapes.ROUNDING, 20001)
        value = shapes.profile(shape, radius_deg, angle)
        first = int(np.argmax(value < 0.5 * value[0]))     # the first angle below half; the one before is at or above
        return float(np.interp(0.5 * value[0], [value[first], value[first - 1]], [angle[first], angle[first - 1]]))
    return float(radius_deg)


def agree(scores):
    """Where several methods' standard scores at the same cells all have the same sign, the least of their sizes
    with that sign; elsewhere zero. `scores` is a list of arrays of one shape. This is the score of the rule that
    asks all of them to reach a threshold together."""
    stack = np.stack(scores)
    low, high = stack.min(axis=0), stack.max(axis=0)
    return np.where(low > 0, low, np.where(high < 0, high, 0.0))


def reached_by(values, beyond):
    """The level that `beyond` of the values reach."""
    return float(np.sort(values)[::-1][beyond - 1])


def shared_out(tops, beyond):
    """Thresholds shared out by radius, for one method or for several under one factor (docs/prereg/stage3.md §3).

    `tops` is the highest score at each radius on each empty sky: (skies, radii), or (skies, members, radii). Each
    radius's own level is the one that `beyond` skies reach there. All are raised by one factor, chosen so that
    `beyond` skies reach any of the thresholds. Returns the own levels, the factor, and the thresholds; where
    nothing is searched at a radius the threshold is infinite."""
    tops = np.asarray(tops, dtype=np.float64)
    own = np.apply_along_axis(reached_by, 0, tops, beyond)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(own > 0, tops / own, 0.0)
    raised = reached_by(ratio.reshape(len(tops), -1).max(axis=1), beyond)
    return own, raised, np.where(own > 0, raised * own, np.inf)


# ---------------------------------------------------------------- searching: a score at every place and size

class Search:
    """A method that gives a score at every pixel of the grid for every radius of the list, by multiplying each
    multipole of the map by one number per radius. The baseline, the plain disk average, is `Search.disks`.

    `sizes` says, for each of its filters, the size of pattern that filter is tuned to, in degrees. Left out, it is
    the list of radii. `tuned` says which kind of pattern that is, as (shape, radius). Left out, it is the flat disk
    of each radius."""

    def __init__(self, setting, kernels, sizes=None, name="", tuned=None):
        self.setting = setting
        self.nside = setting.grid
        self.top = setting.top
        self.kernels = list(kernels)                       # one per radius of shapes.RADII
        self.sizes = tuple(shapes.RADII) if sizes is None else tuple(float(x) for x in sizes)
        self.tuned = [("disk", r) for r in shapes.RADII] if tuned is None else list(tuned)
        self.name = name

    @classmethod
    def disks(cls, setting):
        return cls(setting, [disk_filter(radius, setting) for radius in shapes.RADII])

    def one(self, alm, size):
        return hp.alm2map(hp.almxfl(alm, self.kernels[size]), self.nside, lmax=self.top)

    def maps(self, alm):
        """The method's output for a map with these waves, at every radius: an array (11, pixels)."""
        return np.array([self.one(alm, size) for size in range(len(self.kernels))])


def searched_cells(setting, whole=False):
    """Which pixels are searched at each radius: those whose disk is at least CLEAR_SHARE kept. (11, pixels)."""
    disks = Search.disks(setting)
    if whole:
        return np.ones((len(disks.kernels), hp.nside2npix(disks.nside)), dtype=bool)
    return disks.maps(keep_waves(setting)) >= CLEAR_SHARE


@lru_cache(maxsize=None)
def _nodes(count, lmax):
    """Gauss-Legendre points and weights in the cosine of the angle, and P_0 to P_lmax at the points."""
    x, w = np.polynomial.legendre.leggauss(count)
    return x, w, shapes.legendre(lmax, x)


@lru_cache(maxsize=None)
def mask_weight_waves(setting):
    """The waves, up to the grid's limit, of what the mask does to a map on the source grid: its share where a
    pixel is kept, nothing where it is not."""
    m = inputs.mask(setting.source)
    lmax = working.lmax_of(working.pair(setting.source)[0])
    return cut(working.waves(m["share"] * m["keep"], lmax), lmax, min(lmax, working.lmax_of(setting.grid)))


def answers(search):
    """For each of a method's filters and each pixel of the grid: the filter's answer there to the pattern it is
    tuned to, centred there, with the mask, as a share of its answer on a whole sky. An array (filters, pixels).

    The answer to a pattern centred where the filter is read is the sum over the sky of filter times pattern, and
    the mask takes away the part of that sum that falls on masked sky. So the share is the mask's weight map run
    through a filter whose weights are the product of the two. Where a filter has no answer to its own pattern even
    on a whole sky, the share is put at zero everywhere."""
    setting = search.setting
    source_lmax = working.lmax_of(working.pair(setting.source)[0])
    grid_lmax = min(source_lmax, working.lmax_of(setting.grid))
    count = (setting.top + source_lmax + grid_lmax) // 2 + 2               # enough points for the sums to be exact
    x, w, table = _nodes(count, max(source_lmax, grid_lmax))
    weight = (2 * np.arange(table.shape[0]) + 1) / (4 * np.pi)
    mask = mask_weight_waves(setting)
    out = np.zeros((len(search.kernels), hp.nside2npix(setting.grid)))
    for i, (kernel, (shape, radius)) in enumerate(zip(search.kernels, search.tuned)):
        t = floor.template(shape, radius, setting.source)
        low = weight[: setting.top + 1]
        whole = float(np.sum(low * kernel * t[: setting.top + 1]))
        if abs(whole) <= 1e-9 * float(np.sqrt(np.sum(low * kernel ** 2) * np.sum(low * t[: setting.top + 1] ** 2))):
            continue                                        # the filter is blind to its own pattern: nothing to search
        k_at = (weight[: setting.top + 1] * kernel) @ table[: setting.top + 1]
        t_at = (weight[: source_lmax + 1] * t) @ table[: source_lmax + 1]
        product = 2 * np.pi * (table[: grid_lmax + 1] @ (w * k_at * t_at))
        out[i] = hp.alm2map(hp.almxfl(mask, product), setting.grid, lmax=grid_lmax) / whole
    return out


def searched_by(search):
    """The cells a method searches: those where a pattern of the kind its filter is tuned to would not be hidden
    from it, its answer with the mask being at least CLEAR_SHARE of its answer on a whole sky. (filters, pixels)."""
    return answers(search) >= CLEAR_SHARE


def match_cells(nside, centre, size_deg, sizes=shapes.RADII):
    """The cells where a candidate would count as finding a pattern of this size centred here: pixels within half
    the size of the centre (never more than 5 degrees), at filters whose own size is within a factor of 1.5 of it.
    Where no filter is within the factor, the nearest one counts. `sizes` are the sizes the method's filters are
    tuned to. Returns, for each cell, the index of the filter and the pixel."""
    reach = np.radians(min(MATCH_SHARE_OF_RADIUS * size_deg, MATCH_MOST_DEG))
    pix = hp.query_disc(nside, centre, reach, inclusive=False)
    if pix.size == 0:
        pix = np.array([hp.vec2pix(nside, *centre)])
    which = [i for i, r in enumerate(sizes) if size_deg / SIZE_FACTOR - 1e-9 <= r <= size_deg * SIZE_FACTOR + 1e-9]
    if not which:
        which = [int(np.argmin(np.abs(np.log(np.asarray(sizes) / size_deg))))]
    return np.repeat(which, pix.size), np.tile(pix, len(which))


class Planted:
    """Everything a search needs to know about a set of planted patterns: for each, the cells where a candidate
    would count, and how much a pattern of strength 1 moves the standard score there."""

    def __init__(self):
        self.size, self.pix, self.gain, self.away, self.ok, self.count = [], [], [], [], [], []

    @classmethod
    def from_arrays(cls, size, pix, gain, away, count, ok=None):
        """A closed set rebuilt from the arrays of one that was saved."""
        self = cls()
        self.size, self.pix, self.gain, self.away, self.count = [size], [pix], [gain], [away], list(count)
        self.ok = [np.ones(len(size), dtype=bool) if ok is None else np.asarray(ok, dtype=bool)]
        return self.close()

    def add(self, search, alm, centre, size_deg, sigma, searched, keep_all=False):
        """Add one pattern of this size (its waves, as a pattern of strength +1) to the set.

        Only the cells that are searched are kept, unless `keep_all`: then every cell that would count is kept with
        a mark saying whether it is searched, so that a rule joining several methods can ask for the cells that all
        of them search."""
        size, pix = match_cells(search.nside, centre, size_deg, search.sizes)
        gain = np.empty(size.size)
        for s in np.unique(size):
            here = size == s
            gain[here] = search.one(alm, s)[pix[here]] / sigma[s, pix[here]]
        ok = searched[size, pix]
        away = np.degrees(np.arccos(np.clip(pixel_vectors(search.nside)[pix] @ np.asarray(centre), -1.0, 1.0)))
        if keep_all:
            self.size.append(size); self.pix.append(pix); self.gain.append(gain); self.away.append(away)
            self.ok.append(ok); self.count.append(int(size.size))
            return
        if not ok.any():                                    # nowhere to be found: one cell that can never pass
            size, pix, gain, away, ok = size[:1], pix[:1], np.zeros(1), away[:1], np.ones(1, dtype=bool)
        self.size.append(size[ok]); self.pix.append(pix[ok]); self.gain.append(gain[ok]); self.away.append(away[ok])
        self.ok.append(np.ones(int(ok.sum()), dtype=bool)); self.count.append(int(ok.sum()))

    def close(self):
        self.size, self.pix, self.gain, self.away = (np.concatenate(x) for x in (self.size, self.pix, self.gain, self.away))
        self.ok = np.concatenate(self.ok)
        self.count = np.array(self.count)
        self.starts = np.concatenate([[0], np.cumsum(self.count)[:-1]])
        self.owner = np.repeat(np.arange(self.count.size, dtype=np.int32), self.count)
        return self

    def cell_needs(self, z, threshold, signs, ok=None):
        """For one empty sky's standard scores `z` (11, pixels): at every cell of every pattern, the strength at
        which that cell alone would find its pattern. `threshold` is one number, or one for each of the method's
        filters. A cell that is not searched (this set's own marks, or `ok` if given) never finds anything."""
        level = np.asarray(threshold, dtype=np.float64)
        level = level[self.size] if level.ndim else level
        need = strength_to_find(level, signs[self.owner], z[self.size, self.pix], self.gain)
        return np.where(self.ok if ok is None else ok, need, np.inf)

    def least(self, need):
        """The least of the cells' strengths, pattern by pattern."""
        return np.minimum.reduceat(need, self.starts)

    def strengths(self, z, threshold, signs):
        """For one empty sky's standard scores `z` (11, pixels): the strength at which each pattern is first found,
        and the cell where that happens (an index into this set's cells)."""
        need = self.cell_needs(z, threshold, signs)
        least = self.least(need)
        first = np.full(self.count.size, -1)
        hit = np.flatnonzero(need == least[self.owner])
        first[self.owner[hit][::-1]] = hit[::-1]            # the first cell of each pattern that attains the least
        return least, first
