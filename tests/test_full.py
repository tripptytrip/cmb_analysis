"""Stage 4b: skies and patterns made at full resolution and brought down the long way, and the theory's two shapes."""
import cmb_analysis  # noqa: F401
import numpy as np
import healpy as hp
import pytest

from cmb_analysis import floor, harness, inputs, shapes, skies, working

FINE = "w512s"
PLACE = np.array([0.36, -0.48, 0.8])                          # not a pixel centre
EVERYWHERE = np.ones(hp.nside2npix(skies.FULL_NSIDE), dtype=bool)


def test_the_noise_for_full_skies_is_the_finer_table_as_far_as_it_goes():
    full, fine = inputs.noise_strength("full"), inputs.noise_strength(FINE)
    assert full.size == skies.FULL_LMAX + 1
    assert np.array_equal(full[: fine.size], fine)
    assert np.all(full[2:] > 0)


def test_a_full_sky_is_the_finer_sky_below_the_finer_maps_limit():
    lmax, top = 1700, working.lmax_of(512)
    full = hp.resize_alm(skies.full_waves(3, lmax), lmax, lmax, top, top)
    factor = working.full_to_factor(FINE, inputs.blur())
    assert np.allclose(hp.almxfl(full, factor), skies.fine_waves(3, FINE), rtol=1e-12, atol=1e-12)


def test_the_long_way_with_nothing_masked_gives_the_whole_finer_map():
    whole_full = skies.full_sky(5, lmax=1700)
    long = harness.reduce_full(whole_full, EVERYWHERE, FINE)
    short = skies.whole_sky(5, FINE)
    assert np.sqrt(np.mean((long - short) ** 2)) < 2e-4 * short.std()


@pytest.mark.parametrize("shape,radius", [("disk", 10), ("bump", 5)])
def test_a_pattern_made_at_full_resolution_with_nothing_masked_is_the_pattern_the_finer_map_shows(shape, radius):
    long = harness.pattern_map_long(shape, radius, PLACE, EVERYWHERE, FINE, lmax=2000)
    short = harness.pattern_map(shape, radius, PLACE, FINE, whole=True)
    assert np.abs(long - short).max() < 1e-3 * np.abs(short).max()


def test_the_theorys_shapes():
    assert set(shapes.THEORY).isdisjoint(shapes.SHAPES) and len(harness.PAIRS) == 66 and len(harness.THEORY_PAIRS) == 22
    for radius in (3, 20):
        assert shapes.profile("ramp2", radius, [0.0])[0] == 1.0
        assert shapes.synthesis(shapes.transform("ramp2", radius, 3000), [0.0])[0] == pytest.approx(1.0, abs=2e-3)
        for shape in shapes.THEORY:
            size = harness.pattern_size(shape, radius)
            assert shapes.profile(shape, radius, [size])[0] == pytest.approx(0.5 * shapes.profile(shape, radius, [0.0])[0], abs=1e-3)
    assert harness.pattern_size("ramp2", 90) == pytest.approx(45.0)
    assert harness.pattern_size("ramp1", 45) == pytest.approx(harness.pattern_size("ramp", 45), rel=1e-3)


@pytest.mark.parametrize("shape,radius", [("ramp1", 10), ("ramp2", 5)])
def test_the_oracle_answers_one_to_a_theory_pattern(shape, radius):
    setting = harness.Setting(FINE, 256, 128)
    oracle = harness.Oracle(setting, PLACE[None, :], kinds=harness.THEORY_PAIRS)
    alm = harness.map_waves(harness.pattern_map(shape, radius, PLACE, FINE, whole=True), setting)
    assert oracle.response(alm, 0, harness.THEORY_PAIRS.index((shape, radius))) == pytest.approx(1.0, abs=2e-3)
    assert floor.one_sigma(shape, radius, FINE, 256) > 0
