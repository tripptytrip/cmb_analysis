import cmb_analysis  # noqa: F401
import numpy as np

from cmb_analysis import likeness, skies


def table(n=10_000, seed=0):
    return np.random.default_rng(seed).standard_normal((n, len(likeness.NAMES)))


def test_there_are_28_statistics_and_an_empty_sky_gives_them_all():
    assert len(likeness.NAMES) == 28
    s = likeness.statistics(skies.empty_sky(2))
    assert s.shape == (28,) and np.all(np.isfinite(s))
    assert np.all(s[:8] > 0) and np.all(np.diff(s[:8]) < 0)       # band strengths fall with multipole
    spreads = s[8::4]
    assert np.all(np.diff(spreads) < 0)                           # more smoothing, less spread


def test_a_typical_sky_passes():
    v = likeness.judge(np.zeros(28), table())
    assert v["passes"] and v["outside"] == 0 and v["beyond_all"] == 0


def ladder(n=10_000):
    """Simulated values 1, 2, ..., n for every statistic, so counts below and above are known exactly."""
    return np.tile(np.arange(1.0, n + 1)[:, None], (1, len(likeness.NAMES)))


def test_the_edge_of_outside_is_fourteen():
    real = np.full(28, 5000.5)
    real[0] = 9986.5                                              # 14 above: still inside
    real[1] = 9987.5                                              # 13 above: outside
    real[2] = 13.5                                                # 13 below: outside
    real[3] = 14.5                                                # 14 below: still inside
    rows = likeness.judge(real, ladder())["rows"]
    assert [rows[k]["verdict"] for k in range(4)] == ["inside", "outside", "outside", "inside"]
    assert (rows[1]["below"], rows[1]["above"]) == (9987, 13)


def test_one_outside_passes_and_two_fail():
    real = np.full(28, 5000.5)
    real[3] = 9995.5                                              # 5 of 10,000 lie above
    v = likeness.judge(real, ladder())
    assert v["outside"] == 1 and v["passes"]
    real[7] = 5.5                                                 # 5 lie below
    v = likeness.judge(real, ladder())
    assert v["outside"] == 2 and not v["passes"]


def test_beyond_all_fails_alone():
    real = np.zeros(28)
    real[0] = 50.0
    v = likeness.judge(real, table())
    assert v["beyond_all"] == 1 and not v["passes"]
    assert v["rows"][0]["verdict"] == "beyond all" and v["rows"][0]["above"] == 0


def test_a_statistic_that_cannot_be_computed_is_not_tested():
    real = np.zeros(28)
    real[11] = np.nan
    v = likeness.judge(real, table())
    assert v["rows"][11]["verdict"] == "not tested" and v["passes"]


def test_a_sky_a_third_too_strong_is_beyond_all_of_forty_empty_skies():
    sims = np.array([likeness.statistics(skies.empty_sky(seed)) for seed in range(100, 140)])
    wrong = likeness.statistics(skies.empty_sky(140, strength_factor=1.3))
    v = likeness.judge(wrong, sims)
    assert v["beyond_all"] >= 2 and not v["passes"]
    fine_bands = [r["verdict"] for r in v["rows"][5:8]]           # the bands with the most waves see it
    assert fine_bands == ["beyond all"] * 3
