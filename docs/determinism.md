# Determinism

The claim: **the same code, settings and seed on the same platform give the same bits.** Nothing is claimed across
platforms: the transforms between a map and its waves use the processor's own instructions and can differ in the last
digit from one kind of processor to another.

## Rules

1. **One thread.** Importing `cmb_analysis` sets `OMP_NUM_THREADS` and its siblings to 1 before numpy or healpy load
   (`cmb_analysis/__init__.py`), since a threaded sum can add its terms in a different order. Import `cmb_analysis`
   first in every entry point. Parallel work is done with processes.
2. **Named streams.** Every source of randomness draws from its own stream, `cmb_analysis.rng.stream(seed, name)`, so
   switching a source off or adding one never shifts another's draws. The streams in use are listed in
   `cmb_analysis/rng.py`; their first values are pinned by a test. A source that is switched off is not drawn from.
3. **Skies are made from seeds, not stored.** A sky is fully given by its seed and the settings. Only result tables
   are kept. `docs/seeds.md` records which seeds have been used for what.
4. **Provenance.** Every run that produces results writes `manifest.json` beside its data
   (`cmb_analysis/manifest.py`): the commit and whether the tree was clean, the settings, the seeds, the platform and
   library versions, the command, the wall time.
5. **Runs that produce results** are made from a clean tree with numerical warnings as errors
   (`python -W error::RuntimeWarning`), and no tracked file is edited while one is in flight.
