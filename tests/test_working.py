import cmb_analysis  # noqa: F401
import numpy as np
import healpy as hp

from cmb_analysis import rng, skies, working


def test_pairs_follow_the_rule():
    assert working.lmax_of(256) == 767
    assert [working.lmax_of(ns) for ns, _ in working.PAIRS.values()] == [767, 383, 191, 95, 47]
    # each coarser pair halves the grid and doubles the smoothing
    pairs = list(working.PAIRS.values())
    for (n1, f1), (n2, f2) in zip(pairs, pairs[1:]):
        assert n2 * 2 == n1 and f2 == 2 * f1


def test_window_leaves_the_average_alone_and_falls_with_multipole():
    w = working.window(64, 160.0)
    assert abs(w[0] - 1) < 1e-12
    assert np.all(np.diff(w) < 0)


def test_masked_zeroes_and_centres():
    m = np.arange(12.0)
    keep = np.array([True] * 8 + [False] * 4)
    out = working.masked(m, keep)
    assert np.all(out[~keep] == 0)
    assert abs(out[keep].mean()) < 1e-12


def test_split_and_rebuild_returns_a_smooth_map():
    # a map holding only large waves survives being split into those waves and rebuilt on the same grid
    alm = skies.draw_waves(rng.stream(5, "sky"), np.ones(21))
    m = hp.alm2map(alm, 32, lmax=20)
    back = working.rebuild(working.waves(m, 20), 20, np.ones(21), 32)
    assert np.max(np.abs(back - m)) < 1e-4 * m.std()


def test_bringing_down_matches_building_coarse_directly():
    # A grid holds its top third of multipoles (above twice Nside) only roughly, so splitting a map into waves all
    # the way up to three times Nside is good to about a part in a thousand, not better (measured: 6e-4 typical).
    # base-like map at Nside 256 made from large waves, brought down to w64, against the same waves built at w64
    lmax = 191
    alm = skies.draw_waves(rng.stream(6, "sky"), np.where(np.arange(lmax + 1) <= 40, 1.0, 0.0))
    base = hp.alm2map(hp.almxfl(hp.resize_alm(alm, lmax, lmax, 767, 767), working.window(256, 40.0)), 256, lmax=767)
    down = working.rebuild(working.waves(base, 767), 767, working.base_to_coarse_factor("w64"), 64)
    direct = hp.alm2map(hp.almxfl(alm, working.window(64, 160.0)), 64, lmax=lmax)
    assert np.max(np.abs(down - direct)) < 5e-3 * direct.std()
    assert (down - direct).std() < 5e-4 * direct.std()


def test_shares_are_whole_numbers_in_range():
    s = working.to_share([-0.1, 0.0, 0.9, 1.0, 1.2])
    assert s.dtype == np.uint16
    assert s.tolist() == [0, 0, 58982, 65535, 65535]
