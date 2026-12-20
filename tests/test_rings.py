import cmb_analysis  # noqa: F401

import healpy as hp
import numpy as np
from scipy import integrate, special

from cmb_analysis import rings


def _brute(m, keep, v, edges):
    """Every pixel's distance from v, its band, and the sums over each band's kept pixels, done the slow way."""
    nside = hp.npix2nside(m.size)
    vec = np.array(hp.pix2vec(nside, np.arange(m.size)))
    x = np.arccos(np.clip(vec.T @ v, -1.0, 1.0))
    nb = len(edges) - 1
    count_all, count, s, ss = np.zeros(nb, int), np.zeros(nb, int), np.zeros(nb), np.zeros(nb)
    for p in range(m.size):
        b = np.searchsorted(edges, x[p], side="right") - 1
        if 0 <= b < nb:
            count_all[b] += 1
            if keep[p]:
                count[b] += 1
                s[b] += m[p]
                ss[b] += m[p] ** 2
    return count_all, count, s, ss


def test_band_sums_are_the_pixel_sums():
    rng = np.random.default_rng(1)
    nside = 16
    maps = rng.normal(size=(hp.nside2npix(nside), 3)) * 50.0
    keep = rng.random(hp.nside2npix(nside)) > 0.2
    keep[hp.query_disc(nside, hp.ang2vec(1.0, 2.0), 0.4)] = False        # a hole as well as scattered pixels
    centres = np.array(hp.pix2vec(nside, rng.choice(maps.shape[0], 6, replace=False)))
    edges = np.array([0.05, 0.2, 0.31, 0.5, 0.71])
    got = rings.band_sums(maps, keep, centres, edges, squares=True, chunk=4)
    for c in range(centres.shape[1]):
        for k in range(maps.shape[1]):
            count_all, count, s, ss = _brute(maps[:, k], keep, centres[:, c], edges)
            assert np.array_equal(got.count_all[c], count_all) and np.array_equal(got.count[c], count)
            assert np.allclose(got.sum_t[c, :, k], s) and np.allclose(got.sum_tt[c, :, k], ss)


def test_the_circles_logic_on_made_profiles():
    sigma = np.full((1, 28, 1), 100.0)
    sigma[0, [3, 4], 0] = 80.0                    # one run of two
    sigma[0, 10, 0] = 84.0                        # not low: the mean is 96.0, so low means <= 81.0
    sigma[0, 20, 0] = 70.0                        # a second run
    sigma[0, 25, 0] = 75.0                        # a third, kept apart from the second by rings 21 to 24
    low = rings.low_rings(sigma)
    assert low[0, [3, 4, 20, 25], 0].all() and not low[0, 10, 0]
    assert rings.separate_low(low)[0, 0] == 3
    counts, _ = rings.special_counts(sigma)
    assert counts[3][0] == 1 and counts[4][0] == 0
    sigma[0, 24, 0] = np.nan                      # an unmeasured ring is not low, and the mean leaves it out
    assert not rings.low_rings(sigma)[0, 24, 0]


def test_ring_spreads_are_the_one_over_n_spread():
    rng = np.random.default_rng(2)
    nside = 32
    m = rng.normal(size=hp.nside2npix(nside)) * 30.0
    keep = np.ones(m.size, bool)
    centres = np.array(hp.pix2vec(nside, [100, 5000]))
    b = rings.band_sums(m, keep, centres, rings.CIRCLE_EDGES, squares=True)
    sig = rings.ring_spreads(b)
    vec = np.array(hp.pix2vec(nside, np.arange(m.size)))
    x = np.arccos(np.clip(vec.T @ centres[:, 1], -1.0, 1.0))
    inring = (x >= rings.CIRCLE_EDGES[20]) & (x < rings.CIRCLE_EDGES[21])
    assert inring.sum() >= 5 and np.isclose(sig[1, 20, 0], m[inring].std(ddof=0))


def test_annulus_bands_are_the_claims_annuli():
    for gamma in rings.GAMMAS:
        a, b, c = rings.annulus_bands(gamma)
        assert np.isclose(rings.AMN_EDGES[a], gamma - 0.08) and np.isclose(rings.AMN_EDGES[b], gamma)
        assert np.isclose(rings.AMN_EDGES[c], gamma + 0.08)


def test_ring_differences_are_inner_less_outer():
    nside = 64
    theta, _ = hp.pix2ang(nside, np.arange(hp.nside2npix(nside)))
    m = np.where(theta < 0.14, 10.0, 0.0)          # a warm cap of 0.14 rad about the north pole
    keep = np.ones(m.size, bool)
    b = rings.band_sums(m, keep, np.array([[0.0], [0.0], [1.0]]), rings.AMN_EDGES)
    i = rings.ring_differences(b)
    assert np.isclose(i[0, rings.GAMMAS.index(0.14), 0], 10.0)    # inner all warm, outer all cold
    assert np.isclose(i[0, rings.GAMMAS.index(0.30), 0], 0.0)


def test_twist_turns_each_ring_by_s_theta_over_90():
    nside = 32
    theta, phi = hp.pix2ang(nside, np.arange(hp.nside2npix(nside)))
    m = np.cos(phi) + 0.5 * np.sin(phi)               # azimuthal number 1 on every ring
    s = 7.0
    dphi = np.radians(s * np.degrees(theta) / 90.0)
    want = np.cos(phi - dphi) + 0.5 * np.sin(phi - dphi)
    assert np.allclose(rings.twist(m, s), want, atol=1e-12)
    assert np.allclose(rings.twist(m, 0.0), m, atol=1e-12)
    z = np.cos(theta) ** 3                             # a field of colatitude alone does not move
    assert np.allclose(rings.twist(z, 25.0), z, atol=1e-12)


def test_twist_and_its_inverse_give_back_a_band_limited_map():
    nside = 32
    lmax = 12                                          # below every ring's Nyquist term except the polar caps'
    alm = hp.synalm(np.ones(lmax + 1), lmax=lmax, new=True)
    m = hp.alm2map(alm, nside, lmax=lmax)
    back = rings.twist(rings.twist(m, 11.0), -11.0)
    start, ringpix, _, _, _ = hp.ringinfo(nside, np.arange(1, 4 * nside))
    big = np.concatenate([np.arange(s0, s0 + n) for s0, n in zip(start, ringpix) if n > 2 * lmax])
    assert np.allclose(back[big], m[big], atol=1e-9)


def test_legendre_average_against_quadrature():
    a, b = 0.06, 0.14
    w = rings.legendre_average(a, b, 40)
    area = np.cos(a) - np.cos(b)
    for ell in (0, 1, 7, 40):
        q, _ = integrate.quad(lambda t: special.eval_legendre(ell, np.cos(t)) * np.sin(t), a, b, epsabs=1e-13)
        assert np.isclose(w[ell], q / area, rtol=1e-9, atol=1e-12)
