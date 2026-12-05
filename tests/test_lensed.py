import cmb_analysis  # noqa: F401
import warnings

import numpy as np
import healpy as hp
import pytest

with warnings.catch_warnings():                  # lenspyx's docstrings warn on first compile; harmless
    warnings.simplefilter("ignore", SyntaxWarning)
    from cmb_analysis import lensed

LMAX_UNL, LMAX_OUT = 900, 600


def test_a_seed_gives_the_same_bits():
    a = lensed.lensed_waves(3, lmax_out=300, lmax_unl=500)
    b = lensed.lensed_waves(3, lmax_out=300, lmax_unl=500)
    assert np.array_equal(a, b)


def test_a_vanishing_potential_gives_back_the_unlensed_sky():
    keep = hp.Alm.getidx(500, *hp.Alm.getlm(300))
    t = lensed.draw(4, lmax=500)[0][keep]
    almost = lensed.lensed_waves(4, lensing=1e-12, lmax_out=300, lmax_unl=500)
    assert np.abs(almost - t).max() < 1e-6 * np.abs(t).max()
    assert np.array_equal(lensed.lensed_waves(4, lensing=0.0, lmax_out=300, lmax_unl=500), t)


def test_the_draw_has_camb_s_correlations():
    s = lensed.spectra("project", 300)
    t, e, p = lensed.draw(5, lmax=300)
    cl = hp.alm2cl([t, e, p])                     # TT, EE, PP, TE, EP, TP
    ell = np.arange(301)
    band = (ell >= 30) & (ell <= 300)
    modes = (2 * ell + 1)[band]
    for got, want in ((cl[0], s["TT"]), (cl[1], s["EE"]), (cl[2], s["PP"])):   # each multipole by its number of modes
        assert abs(np.sum(modes * got[band] / want[band]) / modes.sum() - 1) < 0.03
    assert abs(cl[3][band].sum() / s["TE"][band].sum() - 1) < 0.1


def test_lensing_moves_the_spectrum_as_camb_says():
    """Over many skies, lensed minus unlensed from the same seeds (so that most of each sky's own scatter cancels)
    against CAMB's lensed minus unlensed, in bands of multipole; and the lensed spectrum against CAMB's."""
    s = lensed.spectra("project", LMAX_UNL)
    ell = np.arange(LMAX_OUT + 1)
    diff, lens = np.zeros(LMAX_OUT + 1), np.zeros(LMAX_OUT + 1)
    n = 24
    for seed in range(100, 100 + n):
        a = hp.alm2cl(lensed.lensed_waves(seed, lmax_out=LMAX_OUT, lmax_unl=LMAX_UNL))
        u = hp.alm2cl(lensed.lensed_waves(seed, lensing=0.0, lmax_out=LMAX_OUT, lmax_unl=LMAX_UNL))
        diff += (a - u) / n
        lens += a / n
    want_diff = s["lensed TT"][: LMAX_OUT + 1] - s["TT"][: LMAX_OUT + 1]
    checked = 0
    for lo in range(250, 600, 50):
        b = (ell >= lo) & (ell < lo + 50)
        w = (2 * ell[b] + 1)
        got, want = np.sum(w * diff[b]), np.sum(w * want_diff[b])
        if abs(want) > 0.003 * np.sum(w * s["TT"][: LMAX_OUT + 1][b]):     # bands where lensing moves it by 0.3% or more
            assert np.sign(got) == np.sign(want) and abs(got / want - 1) < 0.35, (lo, got / want)
            checked += 1
        ratio = np.sum(w * lens[b]) / np.sum(w * s["lensed TT"][: LMAX_OUT + 1][b])
        assert abs(ratio - 1) < 0.02, (lo, ratio)
    assert checked >= 3


def test_uneven_noise_is_the_even_noise_times_the_unevenness():
    try:
        u = lensed.unevenness_full(64)
    except FileNotFoundError:
        pytest.skip("the unevenness map is made by experiments/fresh_skies.py unevenness")
    even = lensed.noise_map(7, "even", nside=64, lmax=128)
    uneven = lensed.noise_map(7, "uneven", nside=64, lmax=128)
    assert np.allclose(uneven, even * u)
    assert 0.5 < np.mean(u * u) < 2.0
