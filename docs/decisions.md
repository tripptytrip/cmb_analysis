# Decisions log

One entry per decision, numbered D1, D2, ... Each says what was decided, why, what it rests on, and what it changed.
Results are reported as they came out, including failed predictions and errors; an entry is not rewritten after the
fact, it is corrected by a dated note.

## D1 — The project founded: which methods can see a round imprint in the microwave background

**Date:** 2026-11-25  
**Why:** the owner's aim is to look for evidence of a collision with another universe in the microwave background.
After the data was fetched and an explorer page built for it (2026-11-24 to 25), he asked first for the methods
others have used, then for the problem stated in neutral terms and the best-known methods for a problem of that
shape, and then: "take my usual approach and build a process to try multiple methods at multiple scales to see what
works, in fact, multiple methods identifying the same point will provide very useful verification." The plan
(`docs/plan.md`) was put to him with six decisions the same day. His answer: the repository's address, and "Agree
with your recommendations for the others."

**What it rests on.**
- The published searches (Feeney and others 2011 and 2013, McEwen and others 2012, Osborne, Senatore and Smith 2013)
  all used WMAP data. Two literature searches found no published search on Planck data.
- For a pattern of known shape at a known place in a background of known statistics, the matched filter is the best
  possible test. Its signal-to-noise can be worked out before any search (`scripts/detectability.py`). For a 10°
  pattern the strength needed for 5 sigma is 16 µK for a flat disk with a sharp edge, 77 µK when the edge is 1° wide,
  157 µK for a ramp falling to zero at the edge, and 208 µK for a smooth bump. The sharp-edged figure rests on detail
  finer than 8′; the others need only a coarse map.
- One correction to the owner's premise, which the plan is built around. Methods that read the same sky share its
  chance fluctuations, so their agreement is weak evidence. Agreement is strong between methods that look at
  different levels of detail, and between independent data.

### Decided
1. **Shapes and sizes:** six shapes from a sharp-edged disk to a smooth bump, at radii from 2° to 90°.
2. **False-alarm rate:** 1 empty sky in 20 gives any candidate, for the whole pipeline.
3. **Empty skies:** our own for stages 1 to 3; Planck's published simulated skies added from stage 4 if they fit on
   the disk.
4. **The learned detector:** not before stage 3, and only if a gap shows between the best method and the ceiling.
5. **The repository:** `tripptytrip/cmb_analysis`, private, with tests run on every push.
6. **Heavy runs:** stage 4's full-resolution part on a pod, with the cost confirmed by the owner before each launch.
7. **The build:** the owner's usual discipline. A preregistration before every build and run, fresh seeds for every
   registered run and a ledger of spent ones, this log, bit-for-bit determinism, runs from a clean tree with
   numerical warnings as errors, one change at a time.

**Impact:** `docs/plan.md`, this log, the repository's scaffolding, `docs/determinism.md`, `docs/seeds.md`.
