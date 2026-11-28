import cmb_analysis  # noqa: F401
import numpy as np
import healpy as hp
import pytest

from cmb_analysis import floor, harness, inputs, shapes, skies, working

SMALL = harness.Setting(source="base", top=48, grid=32)       # a small setting, so that the tests are quick
PLACE = np.array([0.36, -0.48, 0.8])                          # not a pixel centre


def test_places_are_unit_vectors_with_signs_in_turn():
    vec, sign = harness.places(3, 9)
    assert np.linalg.norm(vec, axis=1) == pytest.approx(np.ones(9), abs=1e-12)
    assert sign.tolist() == [1, -1, 1, -1, 1, -1, 1, -1, 1]
    assert np.array_equal(vec, harness.places(3, 9)[0]) and not np.array_equal(vec, harness.places(4, 9)[0])


def test_masking_a_whole_sky_gives_the_empty_sky_of_stage_0():
    whole, masked = harness.both_maps(5)
    assert masked.tobytes() == skies.empty_sky(5).tobytes()
    assert np.array_equal(whole, skies.whole_sky(5, "base"))


@pytest.mark.parametrize("shape,radius", [("disk", 7), ("edge1", 15), ("ramp", 30), ("bump", 60), ("edge3", 90)])
def test_the_oracle_answers_one_to_a_pattern_of_strength_one(shape, radius):
    oracle = harness.Oracle(SMALL, PLACE[None, :])
    kind = harness.PAIRS.index((shape, radius))
    alm = harness.map_waves(harness.pattern_map(shape, radius, PLACE, "base", whole=True), SMALL)
    assert oracle.response(alm, 0, kind) == pytest.approx(1.0, abs=2e-3)


def test_a_pattern_is_drawn_where_it_is_put_and_as_the_map_shows_it():
    drawn = harness.draw("bump", 20, PLACE, "base")
    peak = pixel = int(np.argmax(drawn))
    assert np.degrees(np.arccos(harness.pixel_vectors(256)[peak] @ PLACE)) < 0.3
    # a wide smooth pattern is hardly touched by the smoothing, but it has lost its average level and its dipole
    centre_value = shapes.profile("bump", 20, [0.0])[0]
    assert drawn[pixel] < centre_value
    assert abs(hp.map2alm(drawn, lmax=1, iter=1)).max() < 1e-3


def test_the_oracle_spreads_as_the_floor_says_on_whole_skies():
    vec, _ = harness.places(8, 12)
    oracle = harness.Oracle(SMALL, vec)
    scores = np.array([oracle.scores(harness.map_waves(skies.whole_sky(seed, "base"), SMALL)) for seed in range(1, 41)])
    for shape, radius in (("edge3", 10), ("bump", 30), ("ramp", 5)):
        kind = harness.PAIRS.index((shape, radius))
        spread = np.sqrt(np.mean(scores[:, :, kind] ** 2))
        assert spread == pytest.approx(floor.one_sigma(shape, radius, "base", SMALL.top), rel=0.12)   # 480 looks: 3% a sigma


def test_strength_to_find():
    need = harness.strength_to_find(2.0, np.array([1.0, -1.0, 1.0, 1.0]), np.array([0.5, 0.5, 3.0, 0.5]), np.array([0.5, 0.5, 0.5, 0.0]))
    assert need[:3].tolist() == [3.0, 5.0, -2.0]
    assert np.isinf(need[3])


def test_which_cell_finds_a_pattern_first():
    # three patterns with 4, 2 and 1 cells; scores and gains by hand
    planted = harness.Planted.from_arrays(size=np.array([0, 0, 0, 0, 1, 1, 2]), pix=np.array([0, 1, 2, 3, 0, 1, 5]),
                                          gain=np.array([1.0, 2.0, 2.0, 1.0, 0.0, -1.0, 0.5]), away=np.zeros(7), count=[4, 2, 1])
    z = np.zeros((3, 8))
    z[0, :4] = [1.0, 2.0, 2.0, -1.0]
    z[2, 5] = -3.0
    need, first = planted.strengths(z, 4.0, np.array([1.0, 1.0, -1.0]))
    assert need[0] == 1.0 and first[0] == 1          # cells need 3, 1, 1 and 5: the first of the two that need 1
    assert np.isinf(need[1])                         # no cell with a positive gain: never found
    assert need[2] == 2.0 and first[2] == 6          # a negative pattern is found by a negative score


def test_cells_that_count_follow_the_plan():
    size, pix = harness.match_cells(32, PLACE, 10)
    assert sorted(set(size.tolist())) == [shapes.RADII.index(r) for r in (7, 10, 15)]
    away = np.degrees(np.arccos(np.clip(harness.pixel_vectors(32)[pix] @ PLACE, -1, 1)))
    assert away.max() <= 5.0                                    # half of 10 degrees
    size, pix = harness.match_cells(32, PLACE, 60)
    assert sorted(set(size.tolist())) == [shapes.RADII.index(r) for r in (45, 60, 90)]
    away = np.degrees(np.arccos(np.clip(harness.pixel_vectors(32)[pix] @ PLACE, -1, 1)))
    assert away.max() <= 5.0                                    # never more than 5 degrees
    size, pix = harness.match_cells(32, PLACE, 2)               # too small a reach to hold a pixel centre: the nearest
    assert pix.size == len(set(size.tolist())) and sorted(set(size.tolist())) == [0, 1]


def test_searched_cells_are_those_whose_disk_is_mostly_kept():
    cells = harness.searched_cells(SMALL)
    keep = hp.ud_grade(inputs.masks()["base"]["keep"].astype(float), 32)
    small = cells[shapes.RADII.index(2)]
    assert small[keep > 0.999].mean() > 0.95 and small[keep < 0.001].mean() < 0.05
    assert harness.searched_cells(SMALL, whole=True).all()


def test_the_short_cut_agrees_with_planting_for_real():
    """The strength at which the search first finds a pattern, worked out from the empty sky and the pattern apart,
    against really adding the pattern to the sky and searching the sum."""
    search = harness.Search.disks(SMALL)
    cells = harness.searched_cells(SMALL)
    rough = np.sqrt(np.mean([search.maps(harness.map_waves(skies.empty_sky(seed), SMALL)) ** 2 for seed in (1, 2, 3, 4)], axis=0))
    sigma = np.where(cells, rough, 1.0)
    threshold = 3.0
    vec, _ = harness.places(21, 40)
    kept = harness.Oracle(SMALL, vec).clear()[:, shapes.RADII.index(15)]
    place = vec[int(np.argmax(kept > 0.9))]                      # a place whose 15-degree disk is mostly kept
    for sign, (shape, radius) in ((1.0, ("edge3", 15)), (-1.0, ("ramp", 15))):
        planted = harness.Planted()
        drawn = harness.draw(shape, radius, place, "base")
        planted.add(search, harness.map_waves(harness.mask_like_a_sky(drawn), SMALL), place, radius, sigma, cells)
        planted.close()
        whole = skies.whole_sky(9, "base")
        need, first = planted.strengths(search.maps(harness.map_waves(harness.mask_like_a_sky(whole), SMALL)) / sigma,
                                        threshold, np.array([sign]))
        assert np.isfinite(need[0]) and need[0] > 0 and first[0] >= 0

        def found(strength):
            z = search.maps(harness.map_waves(harness.mask_like_a_sky(whole + sign * strength * drawn), SMALL)) / sigma
            size, pix = harness.match_cells(SMALL.grid, place, radius)
            ok = cells[size, pix]
            return bool(np.any(sign * z[size[ok], pix[ok]] >= threshold))

        assert not found(0.999 * need[0])
        assert found(1.001 * need[0])


def test_thresholds_shared_out_by_radius():
    gen = np.random.default_rng(8)
    tops = np.abs(gen.standard_normal((400, 5))) * np.array([1.0, 2.0, 3.0, 0.5, 0.0])      # nothing searched at the last
    own, raised, thresholds = harness.shared_out(tops, 20)
    for r in range(4):
        assert np.sum(tops[:, r] >= own[r]) == 20                    # each radius's own level: 20 skies reach it
    assert own[4] == 0 and np.isinf(thresholds[4])
    assert raised > 1.0
    assert thresholds[:4] == pytest.approx(raised * own[:4], rel=0, abs=0)
    assert np.sum((tops >= thresholds).any(axis=1)) == 20            # and 20 skies reach any of the thresholds


def test_a_bank_shares_one_factor():
    gen = np.random.default_rng(9)
    tops = np.abs(gen.standard_normal((300, 3, 4))) * np.array([1.0, 1.5, 2.0])[None, :, None]
    own, raised, thresholds = harness.shared_out(tops, 15)
    assert own.shape == (3, 4) and thresholds.shape == (3, 4)
    assert thresholds == pytest.approx(raised * own, rel=0, abs=0)
    assert np.sum((tops >= thresholds).any(axis=(1, 2))) == 15
