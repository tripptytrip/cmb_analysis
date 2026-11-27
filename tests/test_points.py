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
