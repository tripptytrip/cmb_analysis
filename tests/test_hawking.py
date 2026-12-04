import cmb_analysis  # noqa: F401
import numpy as np
import healpy as hp

from cmb_analysis import hawking

NSIDE, DIR_NSIDE = 256, 8


def holed_mask(nside, seed):
    """A mask with a band and round holes, True where kept."""
    gen = np.random.default_rng(seed)
    vec = np.array(hp.pix2vec(nside, np.arange(hp.nside2npix(nside))))
    keep = np.abs(vec[2]) > 0.15
    for _ in range(300):
        c = gen.standard_normal(3)
        keep[hp.query_disc(nside, c / np.linalg.norm(c), gen.uniform(0.005, 0.05))] = False
    return keep


def brute_slope(m, keep, v, r1, eps):
    """The slope of eq. 1 written out: every pixel's distance, the annulus picked by comparison, the formula."""
    vec = np.array(hp.pix2vec(hp.npix2nside(m.size), np.arange(m.size)))
    x = np.arccos(np.clip(v @ vec, -1.0, 1.0))
    sel = keep & (x >= r1) & (x < r1 + eps)
    n, xs, ts = sel.sum(), x[sel], m[sel]
    den = n * np.sum(xs * xs) - np.sum(xs) ** 2
    return np.nan if n < 2 or den <= 0 else (n * np.sum(xs * ts) - np.sum(xs) * np.sum(ts)) / den


def test_the_52_annuli():
    radians = hawking.scale_radians()
    assert len(radians) == 52 and len(set(radians)) == 52
    assert all(r1 + eps <= 0.08 + 1e-12 for r1, eps in radians)
    assert {r1 for r1, _ in radians} == {0.0, 0.005, 0.01, 0.015, 0.02, 0.025, 0.03, 0.035, 0.04}
    assert {eps for _, eps in radians} == {0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08}
    assert radians[hawking.scale_index(0.01, 0.02)] == (0.01, 0.02)


def test_slopes_agree_with_brute_force_sums_at_every_annulus():
    gen = np.random.default_rng(1)
    m = gen.standard_normal(hp.nside2npix(NSIDE)) * 100.0 + 30.0
    keep = holed_mask(NSIDE, 2)
    dirs = np.array([0, 17, 300, 383, 500, 767])
    a, kept = hawking.slopes(hawking.ring_sums(m, keep, dirs, dir_nside=DIR_NSIDE, chunk=4))
    vec = np.array(hp.pix2vec(DIR_NSIDE, dirs))
    checked = 0
    for d in range(dirs.size):
        for s, (r1, eps) in enumerate(hawking.scale_radians()):
            want = brute_slope(m, keep, vec[:, d], r1, eps)
            if np.isnan(want):
                assert np.isnan(a[d, s, 0])
            else:
                assert abs(a[d, s, 0] - want) <= 1e-9 * max(1.0, abs(want)), (d, r1, eps)
                checked += 1
    assert checked > 250
    assert np.all((kept >= 0) & (kept <= 1)) and kept.min() < 1.0


def test_many_skies_at_once_and_any_chunking_give_the_same_sums():
    gen = np.random.default_rng(3)
    maps = gen.standard_normal((hp.nside2npix(NSIDE), 3))
    keep = holed_mask(NSIDE, 4)
    dirs = np.arange(0, 768, 37)
    together = hawking.ring_sums(maps, keep, dirs, dir_nside=DIR_NSIDE, chunk=5)
    for k in range(3):
        alone = hawking.ring_sums(maps[:, k], keep, dirs, dir_nside=DIR_NSIDE, chunk=100)
        assert np.array_equal(alone.count, together.count)
        assert np.allclose(alone.sum_t[..., 0], together.sum_t[..., k], rtol=0, atol=1e-10)
        assert np.allclose(alone.sum_xt[..., 0], together.sum_xt[..., k], rtol=0, atol=1e-12)


def test_a_linear_profile_gives_its_own_slope_and_an_offset_changes_nothing():
    vec = np.array(hp.pix2vec(NSIDE, np.arange(hp.nside2npix(NSIDE))))
    d = 123
    v = np.array(hp.pix2vec(DIR_NSIDE, d))
    x = np.arccos(np.clip(v @ vec, -1.0, 1.0))
    keep = holed_mask(NSIDE, 5)
    maps = np.stack([-250.0 * x + 7.0, -250.0 * x + 1007.0], axis=1)
    a, _ = hawking.slopes(hawking.ring_sums(maps, keep, [d], dir_nside=DIR_NSIDE))
    good = np.isfinite(a[0, :, 0])
    assert good.sum() > 40
    assert np.allclose(a[0, good, 0], -250.0, rtol=1e-9)
    assert np.allclose(a[0, good, 1], a[0, good, 0], rtol=1e-9)


def test_least_kept_drops_annuli_that_keep_too_little():
    gen = np.random.default_rng(6)
    m = gen.standard_normal(hp.nside2npix(NSIDE))
    keep = holed_mask(NSIDE, 7)
    rings = hawking.ring_sums(m, keep, np.arange(768), dir_nside=DIR_NSIDE)
    a_all, kept = hawking.slopes(rings)
    a_half, _ = hawking.slopes(rings, least_kept=0.5)
    assert np.all(np.isnan(a_half[kept < 0.5]))
    assert np.array_equal(a_half[kept >= 0.5], a_all[kept >= 0.5])


def test_the_disc_rule_measures_the_masked_share_on_the_coarser_grid():
    keep = holed_mask(512, 8)
    share = hawking.disc_masked_share(keep, nside=4, disc=0.42)
    p256 = np.arange(hp.nside2npix(256))
    children = hp.nest2ring(512, 4 * hp.ring2nest(256, p256)[:, None] + np.arange(4))
    kept256 = keep[children].mean(axis=1)
    for p in range(hp.nside2npix(4)):
        want = 1.0 - kept256[hp.query_disc(256, np.array(hp.pix2vec(4, p)), 0.42)].mean()
        assert abs(share[p] - want) < 1e-12
    assert np.array_equal(hawking.directions(keep, nside=4, most_masked=0.3), np.flatnonzero(share <= 0.3))


def test_tail_shares_count_below_and_above_with_a_half():
    ref = hawking.Reference([np.array([3.0, 1.0, np.nan, 2.0])])
    lower, upper = ref.tails(0, np.array([2.5, 0.0, 9.0, np.nan]))
    assert np.allclose(lower[:3], [2.5 / 4, 0.5 / 4, 3.5 / 4]) and np.allclose(upper[:3], [1.5 / 4, 3.5 / 4, 0.5 / 4])
    assert np.isnan(lower[3]) and np.isnan(upper[3])


def test_tail_terms_are_the_formula_and_average_pi_squared_over_six():
    t = np.geomspace(1e-7, 0.5, 200)
    assert np.allclose(hawking.tail_terms(t), -np.log(1.0 - (1.0 - t) ** hawking.EXPONENT), rtol=1e-9)
    n = 10_000_000
    grid = (np.arange(n) + 0.5) / n                       # the midpoints of n equal shares: F exactly uniform
    lower, upper = grid, 1.0 - grid
    plus, minus = hawking.tail_statistics(lower, upper)
    assert abs(plus - np.pi ** 2 / 6) < 2e-3 and abs(minus - np.pi ** 2 / 6) < 2e-3


def test_sky_statistics_are_eqs_2_and_3_written_out():
    gen = np.random.default_rng(9)
    ref_values = gen.standard_normal((5000, 2))
    reference = hawking.Reference([ref_values[:, 0], ref_values[:, 1]])
    a = gen.standard_normal((300, 2)) * 1.3
    a[5, 1] = np.nan
    plus, minus = hawking.sky_statistics(a, reference)
    b = hawking.EXPONENT
    for s in range(2):
        r, v = ref_values[:, s], a[:, s][np.isfinite(a[:, s])]
        F = np.array([(np.sum(r < x) + 0.5) / (r.size + 1) for x in v])
        G = np.array([(np.sum(r > x) + 0.5) / (r.size + 1) for x in v])   # 1 - F, without loss
        assert np.isclose(plus[s], -b / v.size * np.sum(np.log(-np.expm1(b * np.log1p(-G)))), rtol=1e-12)
        assert np.isclose(minus[s], -b / v.size * np.sum(np.log(-np.expm1(b * np.log1p(-F)))), rtol=1e-12)
    assert np.array_equal(hawking.marginalised(np.array([[1.0, 3.0], [2.0, 0.5]])), [3.0, 2.0])


def test_leaving_a_sky_out_is_the_reference_made_without_it():
    gen = np.random.default_rng(10)
    skies = gen.standard_normal((6, 400))
    skies[2, 7] = np.nan
    whole = hawking.Reference([skies.ravel()])
    for k in range(6):
        without = hawking.Reference([np.delete(skies, k, axis=0).ravel()])
        got, want = whole.tails_leaving_out(0, skies[k]), without.tails(0, skies[k])
        for g, w in zip(got, want):
            assert np.array_equal(np.isnan(g), np.isnan(w)) and np.allclose(g[np.isfinite(g)], w[np.isfinite(w)], rtol=0, atol=1e-15)
