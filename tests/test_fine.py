"""The finer working map of stage 4: its skies, its mask, and the harness read from it."""
import cmb_analysis  # noqa: F401
import numpy as np
import healpy as hp
import pytest

from cmb_analysis import floor, harness, inputs, skies, working

FINE = "w512"
PLACE = np.array([0.36, -0.48, 0.8])                          # not a pixel centre


def test_the_finer_map_is_plancks_next_pair():
    assert working.pair(FINE) == (512, 20.0)
    assert working.pair("base") == working.PAIRS["base"]
    assert FINE not in working.PAIRS                           # stage 0's list of working maps stays as it was


def test_a_finer_sky_is_the_same_however_far_up_it_is_drawn():
    short = skies.fine_waves(3, lmax=300)
    long = hp.resize_alm(skies.fine_waves(3, lmax=700), 700, 700, 300, 300)
    assert np.array_equal(short, long)
    assert not np.array_equal(short, skies.fine_waves(4, lmax=300))


def test_a_finer_sky_holds_the_strengths_the_floor_says():
    total = sum(hp.alm2cl(skies.fine_waves(seed)) for seed in range(1, 7)) / 6
    want = floor.whole_sky_strength(FINE)
    for lo, hi in ((30, 200), (200, 512), (512, 800)):
        ell = np.arange(lo, hi)
        assert np.sum((2 * ell + 1) * total[lo:hi]) / np.sum((2 * ell + 1) * want[lo:hi]) == pytest.approx(1.0, abs=0.03)


def test_the_floor_is_the_same_whichever_map_is_read():
    # what there is to know below a multipole does not hang on the map it is read from
    for shape, radius in (("disk", 10), ("edge1", 5), ("bump", 30)):
        assert floor.one_sigma(shape, radius, FINE, 256) == pytest.approx(floor.one_sigma(shape, radius, "base", 256), rel=1e-3)
    assert floor.one_sigma("disk", 10, FINE, 512) < 0.75 * floor.one_sigma("disk", 10, FINE, 256)
    assert floor.one_sigma("bump", 30, FINE, 512) == pytest.approx(floor.one_sigma("bump", 30, FINE, 256), rel=1e-6)


def test_the_finer_mask():
    m = inputs.mask(FINE)
    assert m["share"].size == hp.nside2npix(512)
    assert 0.0 <= m["share"].min() and m["share"].max() <= 1.0
    assert 0.74 < m["keep"].mean() < 0.77
    assert inputs.mask("base")["keep"].tobytes() == inputs.masks()["base"]["keep"].tobytes()


def test_a_masked_finer_sky_is_zero_where_masked_and_centred():
    whole, masked = harness.both_maps(3, FINE)
    keep = inputs.mask(FINE)["keep"]
    assert whole.size == hp.nside2npix(512)
    assert np.all(masked[~keep] == 0)
    assert abs(masked[keep].mean()) < 1e-9
    assert 60 < masked[keep].std() < 120                      # µK: the texture at 20' smoothing
    assert harness.sky_map(3, FINE, whole=False).tobytes() == masked.tobytes()


@pytest.mark.parametrize("shape,radius,top", [("disk", 10, 512), ("edge025", 3, 512), ("disk", 5, 1024), ("edge025", 30, 1024)])
def test_the_oracle_answers_one_at_the_fine_setting(shape, radius, top):
    setting = harness.Setting(FINE, top, 256)
    oracle = harness.Oracle(setting, PLACE[None, :])
    kind = harness.PAIRS.index((shape, radius))
    alm = harness.map_waves(harness.pattern_map(shape, radius, PLACE, FINE, whole=True), setting)
    assert oracle.response(alm, 0, kind) == pytest.approx(1.0, abs=2e-3)


def test_the_map_that_is_not_cut_is_the_same_sky_weakened_by_the_share_and_nothing_more():
    whole = skies.whole_sky(3, FINE)
    assert np.array_equal(whole, skies.whole_sky(3, "w512s"))
    m = inputs.mask("w512s")
    assert m["keep"].all() and np.array_equal(m["share"], inputs.mask(FINE)["share"])
    soft = harness.mask_like_a_sky(whole, "w512s")
    assert np.all(soft[m["share"] == 0] == 0)
    assert abs(soft.sum()) / m["share"].sum() < 1e-9                     # the kept sky's average is taken away
    assert np.allclose(harness.mask_like_a_sky(whole + 50.0, "w512s"), soft, atol=1e-9)   # the map's level does not matter
    assert floor.one_sigma("disk", 10, "w512s", 512) == floor.one_sigma("disk", 10, FINE, 512)
