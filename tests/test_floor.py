import cmb_analysis  # noqa: F401
import numpy as np
import pytest

from cmb_analysis import floor, inputs, shapes, working


def test_whole_sky_strength_is_the_model_as_the_map_shows_it_plus_a_little_noise():
    total = floor.whole_sky_strength("base")
    model = inputs.model_strength(767) * working.window(256, 40.0) ** 2
    assert total[0] == 0 and total[1] == 0
    assert np.all(total[2:] > model[2:])
    assert np.all(total[2:257] < 1.01 * model[2:257])            # under 1% noise up to multipole 256


def test_the_floor_is_the_sum_it_says_it_is():
    top = 256
    ell = np.arange(2, top + 1)
    s = shapes.transform("ramp", 10, top)[2:] * working.window(256, 40.0)[2: top + 1]
    want = 1 / np.sqrt(np.sum((2 * ell + 1) / (4 * np.pi) * s ** 2 / floor.whole_sky_strength("base")[2: top + 1]))
    assert floor.one_sigma("ramp", 10, "base", top) == pytest.approx(want, rel=1e-12)


def test_reading_more_multipoles_never_makes_the_floor_worse():
    for shape in shapes.SHAPES:
        assert floor.one_sigma(shape, 10, "base", 256) <= floor.one_sigma(shape, 10, "base", 128) <= floor.one_sigma(shape, 10, "base", 64)


def test_the_floor_hardly_depends_on_which_map_is_read_to_the_same_multipole():
    # the smoothing cancels between the pattern and the background; only the small noise term differs
    assert floor.one_sigma("edge1", 10, "base", 128) == pytest.approx(floor.one_sigma("edge1", 10, "w64", 128), rel=1e-3)


def test_a_sharper_edge_is_easier_to_see():
    values = [floor.one_sigma(shape, 10, "base", 256) for shape in ("disk", "edge025", "edge1", "edge3", "ramp", "bump")]
    assert values == sorted(values)
