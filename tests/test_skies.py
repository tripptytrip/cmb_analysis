import hashlib
import platform

import cmb_analysis  # noqa: F401
import numpy as np
import healpy as hp
import pytest

from cmb_analysis import inputs, rng, skies


def test_waves_have_the_strength_asked_for():
    strength = np.concatenate([[0, 0], np.full(199, 3.0)])
    alm = skies.draw_waves(rng.stream(11, "sky"), strength)
    cl = hp.alm2cl(alm)
    assert cl[0] == 0 and cl[1] == 0
    # the average over ~40,000 waves is within 3% of the strength asked for
    ell = np.arange(201)
    assert abs(np.sum((2 * ell + 1) * cl) / np.sum((2 * ell[2:] + 1)) / 3.0 - 1) < 0.03


def test_same_seed_same_sky_and_different_seed_different_sky():
    a, b, c = skies.empty_sky(3), skies.empty_sky(3), skies.empty_sky(4)
    assert a.tobytes() == b.tobytes()
    assert not np.array_equal(a, c)


def test_masked_pixels_are_zero_and_the_rest_is_centred():
    m = skies.empty_sky(3)
    keep = inputs.masks()["base"]["keep"]
    assert np.all(m[~keep] == 0)
    assert abs(m[keep].mean()) < 1e-9
    assert 50 < m[keep].std() < 110          # µK: the texture at 40' smoothing


def test_each_source_can_be_switched_off():
    keep = inputs.masks()["base"]["keep"]
    nothing = skies.empty_sky(3, sky=False, noise=False)
    assert np.all(nothing == 0)
    noise_only = skies.empty_sky(3, sky=False)
    sky_only = skies.empty_sky(3, noise=False)
    assert 0.2 < noise_only[keep].std() < 5   # µK: the noise is tiny at this smoothing
    assert np.allclose(sky_only + noise_only, skies.empty_sky(3), atol=1e-9)


def test_strength_factor_scales_the_background():
    one = skies.empty_sky(3, noise=False)
    four = skies.empty_sky(3, noise=False, strength_factor=4.0)
    assert np.allclose(four, 2.0 * one, rtol=1e-12, atol=1e-9)


# docs/determinism.md: the same platform gives the same bits, and "platform" includes the kind of processor. The
# transforms choose their instructions by what the processor offers, and two GitHub runners with the same library
# versions have given different last digits (2026-11-26). So the recorded hash is checked only where the machine, the
# library versions and the processor's widest instructions all match the machine it was recorded on. Everywhere, the
# sky must agree with the recorded values to rounding.
PINNED = {"machine": "x86_64", "numpy": "2.5.5", "healpy": "1.20.1", "widest": "avx512f",
          "sha256": "e293eaad04379e4c",
          "first": [-85.73191226235986, -31.25675113906614, -52.35937571730016],
          "last": [-163.1305442315881, -179.0602202154246, -220.87067676520905],
          "spread": 77.06335980779522, "sum_of_sizes": 36117116.82207657}


def widest_instructions():
    """The widest vector instructions this processor offers, as Linux reports them, or "unknown"."""
    try:
        with open("/proc/cpuinfo") as f:
            flags = next(line for line in f if line.startswith("flags")).split()
    except (OSError, StopIteration):
        return "unknown"
    return next((name for name in ("avx512f", "avx2", "avx", "sse4_2") if name in flags), "other")


def test_seed_1_agrees_with_the_recorded_values_on_any_machine():
    m = skies.empty_sky(1)
    keep = inputs.masks()["base"]["keep"]
    assert np.allclose(m[:3], PINNED["first"], rtol=1e-7, atol=0)
    assert np.allclose(m[-3:], PINNED["last"], rtol=1e-7, atol=0)
    assert abs(m[keep].std() / PINNED["spread"] - 1) < 1e-7
    assert abs(np.abs(m).sum() / PINNED["sum_of_sizes"] - 1) < 1e-7


def test_seed_1_gives_the_recorded_bits():
    here = (platform.machine(), np.__version__, hp.__version__, widest_instructions())
    recorded = (PINNED["machine"], PINNED["numpy"], PINNED["healpy"], PINNED["widest"])
    if here != recorded:
        pytest.skip(f"hash recorded on {recorded}; this is {here}")
    assert hashlib.sha256(skies.empty_sky(1).tobytes()).hexdigest().startswith(PINNED["sha256"])
