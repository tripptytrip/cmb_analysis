"""Named streams of random numbers (docs/determinism.md, rule 2).

Every source of randomness draws from its own stream, keyed by the seed and the source's name. Switching a source
off, or adding a new one, never shifts another source's draws. A source that is switched off is not drawn from.
"""
import hashlib

import numpy as np

# Every stream in use, and what it is for. A name not listed here is refused.
STREAMS = {
    "sky": "the background's waves in an empty sky",
    "noise": "the instrument noise in an empty sky",
    "places": "where planted patterns are centred",
    "checks": "which pairs of sky and pattern are checked by planting for real",
    "resampling": "which skies and places are drawn again, to say how uncertain a number is",
    "sky by multipole": "the background's waves in a finer empty sky, drawn multipole by multipole",
    "noise by multipole": "the instrument noise in a finer empty sky, drawn multipole by multipole",
    "lensed sky": "the unlensed sky (T and E) and the lensing potential of a lensed sky, drawn together (D40)",
    "gaussian check sky": "a Gaussian sky made as a published paper made its simulated skies, to check a statistic against the paper (D45)",
}


def stream(seed: int, name: str) -> np.random.Generator:
    """The stream for one source of randomness in the sky with this seed."""
    if name not in STREAMS:
        raise KeyError(f"unknown stream {name!r}; add it to cmb_analysis.rng.STREAMS first")
    key = int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big")
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([int(seed), key])))
