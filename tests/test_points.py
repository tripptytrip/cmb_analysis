import cmb_analysis  # noqa: F401
import numpy as np
import healpy as hp

from cmb_analysis import points


def random_waves(lmax, seed):
    gen = np.random.default_rng(seed)
    alm = gen.standard_normal(hp.Alm.getsize(lmax)) + 1j * gen.standard_normal(hp.Alm.getsize(lmax))
    _, m = hp.Alm.getlm(lmax)
    alm[m == 0] = alm[m == 0].real
    return alm


def test_reading_at_pixel_centres_agrees_with_the_map():
    lmax, nside = 96, 64
    alm, k = random_waves(lmax, 3), np.random.default_rng(4).standard_normal(lmax + 1)
    pix = np.array([0, 3, 999, 20000, 49151])
    rings = points.Rings(lmax, np.array(hp.pix2vec(nside, pix)).T)
    want = hp.alm2map(hp.almxfl(alm, k), nside, lmax=lmax)[pix]
    assert np.abs(rings.spectra(alm) @ k - want).max() < 1e-9 * np.abs(want).max()


def test_rows_pick_out_points():
    lmax = 32
    alm = random_waves(lmax, 5)
    vectors = np.array(hp.pix2vec(16, np.arange(10))).T
    rings = points.Rings(lmax, vectors)
    assert np.array_equal(rings.spectra(alm, rows=[4, 7]), rings.spectra(alm)[[4, 7]])
    assert np.array_equal(rings.spectra(alm, rows=slice(0, 3)), rings.spectra(alm)[:3])


def test_one_multipole_at_a_time():
    # a map holding a single multipole shows up in that multipole's column only
    lmax = 20
    alm = random_waves(lmax, 6)
    ell, _ = hp.Alm.getlm(lmax)
    alm[ell != 7] = 0
    c = points.Rings(lmax, np.array([[0.6, 0.0, 0.8], [0.0, 1.0, 0.0]])).spectra(alm)
    assert np.abs(np.delete(c, 7, axis=1)).max() == 0
    assert np.abs(c[:, 7]).max() > 0


def test_the_recurrence_agrees_with_scipy_where_scipy_can_be_trusted():
    from scipy.special import sph_harm_y
    lmax = 200
    theta = np.array([1e-3, 0.02, 0.3, 1.0, np.pi / 2, 2.5, 3.1])
    order = np.lexsort(hp.Alm.getlm(lmax)[::-1])
    ell, m = (x[order] for x in hp.Alm.getlm(lmax))
    want = sph_harm_y(ell[None, :], m[None, :], theta[:, None], 0.0).real
    assert np.abs(points.scaled_legendre(lmax, theta) - want).max() < 1e-12


def test_the_recurrence_keeps_the_addition_theorem_far_up():
    # the sum over m of |Y_lm|^2 is (2l+1)/(4 pi) at any point: a check that needs no other library
    lmax = 1100
    theta = np.array([0.0, 0.004, 0.3, 1.0, 1.5, 3.0])
    lam = points.scaled_legendre(lmax, theta)
    order = np.lexsort(hp.Alm.getlm(lmax)[::-1])
    ell, m = (x[order] for x in hp.Alm.getlm(lmax))
    total = np.add.reduceat(np.where(m > 0, 2.0, 1.0) * lam ** 2, (np.arange(lmax + 1) * (np.arange(lmax + 1) + 1)) // 2, axis=1)
    assert np.isfinite(lam).all()
    assert np.abs(total / ((2 * np.arange(lmax + 1) + 1) / (4 * np.pi)) - 1).max() < 1e-10


def test_reading_at_pixel_centres_agrees_with_the_map_far_up():
    lmax, nside = 1024, 512
    alm, k = random_waves(lmax, 7), np.random.default_rng(8).standard_normal(lmax + 1)
    pix = np.array([0, 5, 123456, 1500000, hp.nside2npix(nside) - 1])
    rings = points.Rings(lmax, np.array(hp.pix2vec(nside, pix)).T)
    want = hp.alm2map(hp.almxfl(alm, k), nside, lmax=lmax)[pix]
    assert np.abs(rings.spectra(alm) @ k - want).max() < 1e-9 * np.abs(want).max()

