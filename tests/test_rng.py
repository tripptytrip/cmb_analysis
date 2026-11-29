import os

import cmb_analysis  # noqa: F401  (must come before numpy: it pins the thread counts)
import numpy as np
import pytest

from cmb_analysis import rng


def test_package_pins_one_thread():
    assert os.environ["OMP_NUM_THREADS"] == "1"
    assert os.environ["DUCC0_NUM_THREADS"] == "1"


def test_same_seed_and_name_give_the_same_numbers():
    a = rng.stream(7, "sky").standard_normal(5)
    b = rng.stream(7, "sky").standard_normal(5)
    assert np.array_equal(a, b)


def test_streams_do_not_share_draws():
    sky = rng.stream(7, "sky").standard_normal(1000)
    noise = rng.stream(7, "noise").standard_normal(1000)
    other = rng.stream(8, "sky").standard_normal(1000)
    assert abs(np.corrcoef(sky, noise)[0, 1]) < 0.1
    assert abs(np.corrcoef(sky, other)[0, 1]) < 0.1


def test_first_values_are_pinned():
    # If these change, every recorded result changes with them.
    assert rng.stream(1, "sky").standard_normal(3).tolist() == pytest.approx(PINNED["sky"], abs=0, rel=0)
    assert rng.stream(1, "noise").standard_normal(3).tolist() == pytest.approx(PINNED["noise"], abs=0, rel=0)
    assert rng.stream(1, "places").standard_normal(3).tolist() == pytest.approx(PINNED["places"], abs=0, rel=0)
    assert rng.stream(1, "checks").standard_normal(3).tolist() == pytest.approx(PINNED["checks"], abs=0, rel=0)
    assert rng.stream(1, "resampling").standard_normal(3).tolist() == pytest.approx(PINNED["resampling"], abs=0, rel=0)
    for name in ("sky by multipole", "noise by multipole"):
        assert rng.stream(1, name).standard_normal(3).tolist() == pytest.approx(PINNED[name], abs=0, rel=0)


def test_unknown_stream_is_refused():
    with pytest.raises(KeyError):
        rng.stream(1, "not a stream")


PINNED = {
    "sky": [0.3113473652762874, -0.10550283467144678, -0.6243472614474366],
    "noise": [-0.08238277655515036, 2.4051824549848133, -0.5176601843040799],
    "places": [0.457553251656304, 0.021384601753519878, 0.472058032566956],
    "checks": [-0.49735495989883344, 0.18087227241858617, -0.4848436734976867],
    "resampling": [0.21111326409220033, -0.013089566746965035, -1.2570337148089716],
    "sky by multipole": [-2.3906814738592037, 0.15038323844042575, 1.3140915104522597],
    "noise by multipole": [0.9135767817796052, -0.8179657082911258, -1.185131245042671],
}
