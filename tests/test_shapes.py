import cmb_analysis  # noqa: F401
import numpy as np
import healpy as hp
import pytest

from cmb_analysis import shapes


def quadrature(shape, radius, lmax):
    """The transform by plain quadrature on a fine grid of angles, with no use of the closed forms."""
    theta = np.linspace(0.0, np.pi, 200_001)
    return hp.beam2bl(shapes.profile(shape, radius, np.degrees(theta)), theta, lmax)


@pytest.mark.parametrize("radius", [2, 10, 45, 90])
@pytest.mark.parametrize("shape,tolerance", [("disk", 1e-3), ("ramp", 1e-6), ("bump", 1e-6)])
def test_transforms_agree_with_plain_quadrature(shape, tolerance, radius):
    # the disk's tolerance is looser only because plain quadrature is poor at a sharp edge: its error is the grid's
    # step over the radius, 5 parts in 10,000 for the smallest disk
    got, want = shapes.transform(shape, radius, 60), quadrature(shape, radius, 60)
    assert np.abs(got - want).max() < tolerance * np.abs(want).max()


def test_the_disk_at_multipole_zero_is_its_area():
    for radius in (2, 30, 90):
        assert shapes.transform("disk", radius, 0)[0] == pytest.approx(2 * np.pi * (1 - np.cos(np.radians(radius))), rel=1e-12)


def test_a_hemisphere_has_no_even_multipoles():
    s = shapes.transform("disk", 90, 40)
    assert np.abs(s[2::2]).max() < 1e-12 * abs(s[1])


def test_summing_the_transform_gives_the_shape_back():
    angles = np.array([0.0, 2.0, 5.0, 9.0, 14.0, 25.0])
    for shape in ("bump", "edge1", "edge3"):
        back = shapes.synthesis(shapes.transform(shape, 10, 3000), np.radians(angles))
        assert back == pytest.approx(shapes.profile(shape, 10, angles), abs=1e-9)


def test_blurred_disks_run_from_one_to_nothing_through_a_half_at_the_edge():
    for shape in shapes.BLUR:
        centre, edge, far = shapes.profile(shape, 30, [0.0, 30.0, 45.0])
        assert centre == pytest.approx(1.0, abs=1e-6)
        assert edge == pytest.approx(0.5, abs=0.01)
        assert far == pytest.approx(0.0, abs=1e-6)


def test_a_sharper_blur_keeps_more_fine_detail():
    fine = [abs(shapes.transform(shape, 10, 200)[200]) for shape in ("disk", "edge025", "edge1", "edge3")]
    coarse = [abs(shapes.transform(shape, 10, 200)[2]) for shape in ("disk", "edge025", "edge1", "edge3")]
    assert fine[0] > fine[1] > fine[2] > fine[3]
    assert coarse == pytest.approx([coarse[0]] * 4, rel=1e-2)


def test_unknown_shape_is_refused():
    with pytest.raises(KeyError):
        shapes.transform("square", 10, 10)
