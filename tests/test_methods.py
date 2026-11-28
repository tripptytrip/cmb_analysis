import cmb_analysis  # noqa: F401
import numpy as np
import pytest

from cmb_analysis import harness, methods, shapes, skies

SMALL = harness.Setting(source="base", top=48, grid=32)
TOP = 256


def weights(k, angles_deg):
    """A filter as weights against the angle from the centre."""
    return shapes.synthesis(k, np.radians(np.asarray(angles_deg, dtype=float)))


def test_ring_contrast_is_a_disk_less_its_equal_area_ring():
    outer = np.degrees(np.arccos(2 * np.cos(np.radians(10.0)) - 1))                # 14.2 degrees
    raw = 2 * shapes.disk_transform(10, 0) - shapes.disk_transform(outer, 0)
    assert abs(raw[0]) < 1e-12                                                     # the two areas cancel
    inside, ring, beyond = weights(methods.ring_contrast_filter(10, TOP), [5.0, 12.0, 25.0])
    assert inside > 0 and ring < 0 and ring == pytest.approx(-inside, rel=0.1)
    assert abs(beyond) < 0.02 * inside


def test_mexican_hat_is_its_formula_and_its_middle_has_the_radius():
    scale = np.radians(10.0) / np.sqrt(2.0)
    full = methods.transform_of(lambda t: methods.mexican_hat_profile(t, scale), 2 * np.arctan(4.5 * scale), 1200)
    angles = np.array([0.0, 4.0, 9.0, 11.0, 20.0])
    assert shapes.synthesis(full, np.radians(angles)) == pytest.approx(methods.mexican_hat_profile(np.radians(angles), scale), abs=1e-6)
    just_in, just_out = methods.mexican_hat_profile(np.radians([9.9, 10.1]), scale)
    assert just_in > 0 > just_out                                                  # it changes sign at 10 degrees
    assert np.all(methods.mexican_hat_filter(10, TOP)[:2] == 0)


def test_needlets_an_octave_apart_cover_the_multipoles_evenly():
    # the usual needlet's property: the squares of the windows, an octave apart, add up to one
    total = sum(methods.needlet_filter(r, TOP) ** 2 for r in (40.0, 20.0, 10.0, 5.0, 2.5))
    centre = 2.0 / np.radians(np.array([40.0, 2.5]))
    inside = np.arange(TOP + 1)
    inside = inside[(inside >= max(2, centre[0])) & (inside <= centre[1])]
    assert total[inside] == pytest.approx(np.ones(inside.size), abs=1e-6)
    k = methods.needlet_filter(10, TOP)
    assert np.flatnonzero(k).min() >= 2 / np.radians(10) / 2 - 1 and np.flatnonzero(k).max() <= 2 * 2 / np.radians(10) + 1


def test_edge_finder_reads_just_inside_against_just_outside_and_nothing_else():
    inside, outside, middle, far = weights(methods.edge_filter(20, TOP), [19.3, 20.7, 8.0, 35.0])
    assert inside > 0 > outside
    assert abs(middle) < 0.02 * inside and abs(far) < 0.02 * inside


def test_bands_cut_a_matched_filter_into_three_that_add_up_to_it():
    whole = methods.matched("edge1", harness.LOW)
    bands = [methods.matched_band("edge1", b, harness.LOW) for b in range(3)]
    for i in range(len(shapes.RADII)):
        assert sum(b.kernels[i] for b in bands) == pytest.approx(whole.kernels[i], rel=0, abs=0)
        assert all(np.count_nonzero(b.kernels[i]) >= 1 for b in bands)
    cuts = methods.band_edges("edge1", 10, harness.LOW)
    assert 2 <= cuts[0] < cuts[1] < harness.LOW.top


def test_a_matched_filter_reports_the_size_of_the_pattern_it_is_tuned_to():
    assert methods.matched("disk", SMALL).sizes == tuple(float(r) for r in shapes.RADII)
    assert methods.matched("bump", SMALL).sizes[4] == pytest.approx(harness.pattern_size("bump", 10))
    assert methods.disk_average(SMALL).sizes == tuple(shapes.RADII)


def test_the_size_of_a_pattern_is_where_it_has_fallen_to_half():
    for shape in ("ramp", "bump"):
        for radius in (5, 30, 90):
            assert shapes.profile(shape, radius, [harness.pattern_size(shape, radius)])[0] == pytest.approx(0.5, abs=1e-9)
    assert harness.pattern_size("disk", 30) == 30 and harness.pattern_size("edge3", 7) == 7


def test_the_nearest_filter_counts_when_none_is_within_the_factor():
    place = np.array([0.36, -0.48, 0.8])
    size = harness.pattern_size("bump", 2)                                         # 1.18 degrees: the list starts at 2
    which, _ = harness.match_cells(32, place, size)
    assert sorted(set(which.tolist())) == [0]
    which, _ = harness.match_cells(32, place, size, methods.matched("bump", SMALL).sizes)
    assert sorted(set(which.tolist())) == [0, 1]                                   # its own filters at 2 and 3 degrees


def test_agreeing_scores():
    out = harness.agree([np.array([3.0, -2.0, 4.0, -1.0, 0.5]), np.array([2.0, -5.0, -4.0, 1.0, 0.7])])
    assert out.tolist() == [2.0, -2.0, 0.0, 0.0, 0.5]


def test_an_agreement_rule_worked_out_agrees_with_planting_for_real():
    """Two methods must both reach the threshold at the same cell. The strength at which that first happens, worked
    out from the empty sky and the pattern apart, against really adding the pattern and searching the sum."""
    pair = [methods.disk_average(SMALL), methods.mexican_hat(SMALL)]
    cells = harness.searched_cells(SMALL)
    sigma = []
    for method in pair:
        rough = np.sqrt(np.mean([method.maps(harness.map_waves(skies.empty_sky(seed), SMALL)) ** 2 for seed in (1, 2, 3, 4)], axis=0))
        sigma.append(np.where(cells, rough, 1.0))
    threshold, sign, radius = 2.5, np.array([1.0]), 15
    vec, _ = harness.places(21, 40)
    kept = harness.Oracle(SMALL, vec).clear()[:, shapes.RADII.index(radius)]
    place = vec[int(np.argmax(kept > 0.9))]
    drawn = harness.draw("edge3", radius, place, "base")
    planted = []
    for method, s in zip(pair, sigma):
        p = harness.Planted()
        p.add(method, harness.map_waves(harness.mask_like_a_sky(drawn), SMALL), place, radius, s, cells)
        planted.append(p.close())
    whole = skies.whole_sky(9, "base")

    def scores(strength):
        alm = harness.map_waves(harness.mask_like_a_sky(whole + strength * drawn), SMALL)
        return [np.where(cells, method.maps(alm) / s, 0.0) for method, s in zip(pair, sigma)]

    empty = scores(0.0)
    need = planted[0].least(np.maximum.reduce([p.cell_needs(z, threshold, sign) for p, z in zip(planted, empty)]))[0]
    assert np.isfinite(need) and need > 0

    def found(strength):
        both = harness.agree(scores(strength))
        size, pix = harness.match_cells(SMALL.grid, place, radius)
        ok = cells[size, pix]
        return bool(np.any(both[size[ok], pix[ok]] >= threshold))

    assert not found(0.999 * need)
    assert found(1.001 * need)


def test_a_filters_answer_map_is_its_answer_to_a_real_masked_pattern():
    """The share of a filter's answer that the mask leaves, worked out for every pixel at once, against really
    drawing the pattern at a pixel centre, masking it, and reading the filter there."""
    L = harness.LOW
    method = methods.matched("edge1", L)
    index, kind = shapes.RADII.index(30), harness.PAIRS.index(("edge1", 30))
    share = harness.answers(method)[index]
    import healpy as hp
    for pix in (1000, 60000, 150000):
        v = np.array(hp.pix2vec(L.grid, pix))
        real = harness.Oracle(L, v[None, :]).response(harness.map_waves(harness.pattern_map("edge1", 30, v, L.source, False), L), 0, kind)
        assert share[pix] == pytest.approx(real, abs=0.01)


def test_the_disk_average_searches_where_the_disk_is_mostly_kept():
    # for the plain disk average the new rule is stage 1's rule, near enough: the share of the disk that is kept
    L = harness.LOW
    new, old = harness.searched_by(methods.disk_average(L)), harness.searched_cells(L)
    for radius in (2, 10, 30):
        i = shapes.RADII.index(radius)
        assert (new[i] == old[i]).mean() > 0.99


def test_a_filter_blind_to_its_own_pattern_searches_nothing():
    # the needlet at 90 degrees reads the quadrupole alone, and a hemisphere has none
    L = harness.LOW
    assert not harness.searched_by(methods.needlet(L))[shapes.RADII.index(90)].any()


def test_cells_keep_their_marks_and_take_a_threshold_for_each_filter():
    planted = harness.Planted.from_arrays(size=np.array([0, 1, 1]), pix=np.array([0, 0, 1]), gain=np.array([1.0, 1.0, 2.0]),
                                          away=np.zeros(3), count=[3], ok=np.array([True, False, True]))
    z = np.zeros((2, 4))
    sign = np.array([1.0])
    assert planted.cell_needs(z, 4.0, sign).tolist() == [4.0, np.inf, 2.0]                       # the unsearched cell never finds
    assert planted.cell_needs(z, np.array([4.0, 6.0]), sign).tolist() == [4.0, np.inf, 3.0]       # a threshold for each filter
    assert planted.cell_needs(z, 4.0, sign, ok=np.array([False, True, True])).tolist() == [np.inf, 4.0, 2.0]
    assert planted.least(planted.cell_needs(z, 4.0, sign))[0] == 2.0
