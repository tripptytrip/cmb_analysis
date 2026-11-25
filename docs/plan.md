# The plan: finding out which methods can see a round imprint in the microwave background

**Agreed:** 2026-11-25, by the owner ("Agree with your recommendations for the others", with the repository
named), after a draft put to him the same day. The six decisions at the end are recorded in `docs/decisions.md` D1.

The owner's direction: "build a process to try multiple methods at multiple scales to see what works; multiple
methods identifying the same point will provide very useful verification."

The plan in one paragraph. We make simulated skies where the truth is known: some empty, some with a faint round
pattern planted in them. Every method is run on the same skies and scored the same way, at every pattern size. That
tells us which methods work, where, and how often several of them agree by chance. The best combination is then
frozen and run once on the real sky. The result is either a short list of places that survive independent checks, or
a statement of how strong a pattern would have had to be for us to see it. The second outcome is the likely one.

## What we already have

- The Planck 2018 data: 25 files, 14.8 GB (`data/raw`, listed in `data/SOURCES.tsv`).
- The explorer page, for looking at the real sky and at any place a method flags.
- `scripts/detectability.py`: for a pattern of known shape at a known place, the best any method could do. This is
  the yardstick every method is measured against, called **the floor** below.
- `scripts/area_stats.py`: full-resolution numbers for any round area.

## The problem, stated once

One picture of a random texture whose statistics are known. Zero or a few faint round additions of unknown place,
size, strength and sign. The texture is strong in large features and weak in fine detail, so a pattern's sharp edge
is far easier to see than its smooth body. For a 10° pattern at a known place, the floor is:

| shape | strength needed for 5 sigma | resolution that keeps 95% of the signal |
|---|---|---|
| flat disk, sharp edge | 16 µK | the full map (detail finer than 8′) |
| flat disk, edge 0.25° wide | 46 µK | Nside 512 |
| flat disk, edge 1° wide | 77 µK | Nside 128 |
| flat disk, edge 3° wide | 106 µK | Nside 64 |
| ramp falling to zero at the edge | 157 µK | Nside 64 |
| smooth bump | 208 µK | Nside 64 |

So how sharp the edge is matters more than anything else, and it also decides how much computing a search needs.

## Rules of the work

1. **Simulated skies first.** No method is tuned on the real sky. The real sky is read by three things only before
   the last stage: the explorer (looking), the measurement of the background's spectrum, noise and mask (which the
   simulated skies are built from), and the likeness check of stage 0.
2. **A floor and a ceiling before any method.** The floor is the calculation above. The ceiling is the matched filter
   told the true shape, place and size. No method can beat the ceiling; if one appears to, the harness is wrong. A
   plain disk average is the baseline every method must beat to be worth keeping.
3. **One harness.** Every method sees the same skies and is scored by the same rule.
4. **Agreement is measured, not assumed.** See the next section.
5. **The owner's usual discipline:** a first look that claims nothing, then a preregistration before every registered
   run, fresh seeds for it, a ledger of seeds already seen, a decisions log, bit-for-bit determinism, one change at a
   time, and every number set by a stated rule.

## What agreement between methods can and cannot tell us

All methods read the same sky, so they share the same chance fluctuations. A chance cold patch will be flagged by
every method that responds to cold patches. Agreement between two such methods is nearly worthless as verification.

Agreement is worth a great deal in two cases, and the plan is built around them.

- **Methods that look at different levels of detail.** The texture's large features and its fine detail are close to
  independent. A real sharp-edged pattern shows in both: a shifted average over the disk, and a step along its rim. A
  chance fluctuation usually shows in only one. So a blob method and an edge method agreeing is strong evidence.
- **Independent data.** A real pattern must appear in all four of Planck's cleaned maps, in both halves of the
  mission, at the same strength in every frequency map where the background dominates, and in the older WMAP map.

How often each kind of agreement happens by chance is measured on empty skies, and the agreement rule is treated as
one more method: it earns its place only if it finds more planted patterns than the best single method at the same
false-alarm rate.

## The ingredients

**Skies.**
- *Empty sky:* a background drawn from the best-fit spectrum, blurred as the map is, with noise that follows the
  measured noise map, and the mask applied.
- *Planted sky:* an empty sky plus one pattern of known shape, size, strength, sign and place.
- Skies are made from numbered seeds and are not stored. Only the result tables are.

**Shapes.** Six, spanning the question of how sharp the edge is: flat disk with a sharp edge; flat disk with an edge
0.25°, 1° and 3° wide; ramp falling to zero at the edge; smooth bump. The ramp with a step at the edge (the shape the
2011 search fitted) is the first two added together. *Rule: the range from the sharpest edge the map can hold to no
edge at all.*

**Sizes.** Radius 2, 3, 5, 7, 10, 15, 20, 30, 45, 60 and 90°. *Rule: steps of about one and a half from the smallest
the 2011 search fitted to half the sky.*

**Strengths.** 2, 3, 4, 5, 6, 8 and 12 times the floor's one-sigma strength for that shape and size. *Rule: every
shape and size is probed equally close to its own limit.*

**Methods.**

| | method | what it responds to | why it is in |
|---|---|---|---|
| M0 | disk average | the average inside a disk | the baseline |
| M1 | ring contrast | the disk against the ring around it | what the explorer's ranking does |
| M2 | Mexican-hat wavelet | the same, with smooth weights | the method that found the Cold Spot |
| M3 | needlets | blobs at many sizes at once | the first step of the 2011 search |
| M4 | matched filter, one per shape | the whole pattern, each level of detail weighted by how visible it is | the best possible when the shape is right |
| M5 | edge finder | a step along a circle, nothing else | built separately from M4, as a cross-check on it |
| M6 | profile fit | fits strength, edge and size at a flagged place | follow-up of candidates only; slow |
| M7 | learned detector | whatever a network trained on planted skies picks up | later, and only if a gap shows (decision 4) |
| | band check | whether a candidate shows in coarse, medium and fine detail in the proportions its shape predicts | the test that separates a pattern from a fluctuation |

Each method gives, for each size, a score at every place on the sky, in units of that method's own spread on empty
skies. Scores above a threshold become candidates: a place, a size, a sign and a score.

**Scoring.**
- *False alarms.* Each method's threshold is set so that 1 empty sky in 20 gives any candidate at all, over every
  place and size. A looser setting (one candidate per empty sky on average) is used when candidates are passed on to
  other methods for agreement. *Rule: the conventional 5%, applied to the whole search and not to one place.*
- *Found.* A planted pattern is found if a candidate of the right sign lies within half a radius of its centre (and
  never more than 5° away) with a size within a factor of 1.5.
- *The headline number* for a method, shape and size is the strength at which half of planted patterns are found,
  as a multiple of the floor. Beside it: how far off the place and size are, and the seconds per sky.
- *Wrong shape.* Every shape is also searched for with every other shape's filter, to learn what not knowing the
  shape costs.
- Patterns whose centre is less than 70% clear of the mask are counted separately.

**Checks on a real-sky candidate, fixed in advance.** The same place and strength in SMICA, NILC, SEVEM and
Commander. Present in both half-mission maps and absent from their difference. The same strength at 70, 100, 143 and
217 GHz and nothing unusual at 30 or 857 GHz. Present in WMAP. Not on a mask edge or a point source. The band check.
Each check's pass rule is set on planted skies, by how often a true pattern passes it.

## Stages (each ends with the owner's go or stop)

| stage | question | what decides it |
|---|---|---|
| 0 | The repository, tests, determinism, the seed ledger. Are our empty skies like the real one? | The likeness check: spectrum, spread at each smoothing scale and noise map agree with the real sky within stated limits (`docs/prereg/stage0.md`) |
| 1 | The harness, the baseline and the ceiling, at low resolution. Does the harness measure what the floor predicts? | The ceiling's half-found strength lands on the floor within 10%, with and without the mask |
| 2 | First look: M0 to M5, six shapes, eleven sizes, low resolution, a few hundred skies. What works where? | Nothing is claimed. It chooses what stage 3 registers |
| 3 | Registered bake-off on fresh seeds. Which method is best for each shape and size, and what does agreement add? | Registered predictions, judged held, not held or not tested. The methods and the agreement rule that go forward |
| 4 | Fine detail. Does the sharp edge's advantage survive the mask, the blur and realistic skies? | The same scoring at Nside 512 and at full resolution, for the edged shapes only |
| 5 | Optional: the learned detector | Only if stage 3 or 4 leaves a gap between the best method and the ceiling |
| 6 | Freeze. Methods, sizes, thresholds, agreement rule and checks are written down, with the false-alarm rate and the found-rates measured on fresh skies | The owner's go. After it, nothing changes |
| 7 | The real sky, once | Candidates that pass every check, or limits: no pattern of this shape and size stronger than so many µK |
| 8 | Follow-up of anything that survives, and the write-up | The profile fit, polarisation, and the owner's call |

What is already known about the real sky is stated before stage 7, so that it is not mistaken for a finding: the
blob methods are expected to flag the Cold Spot.

## Computing

- **Stages 1 to 3 run on this machine**, on one core under the governor. One transform takes 6 ms at Nside 128, so a
  full bank of 66 filters takes about 0.4 s a sky.
- **A short cut that keeps it cheap.** M0 to M5 are all linear: the score of an empty sky plus a pattern is the score
  of the empty sky plus the score of the pattern. So each empty sky and each pattern is filtered once, and every
  strength is then worked out by adding. The registered bake-off is hours, not days.
- **Stage 4 is heavier.** A transform is 0.25 s at Nside 512 and several seconds at full resolution. Nside 512 can
  run here overnight. Full resolution goes to a pod, with the cost confirmed by the owner before every launch.
- **Realistic skies.** Planck published simulated skies that went through its own processing. They are large. Whether
  a useful number fits on the disk is checked in stage 0, before decision 3 is acted on.

## What this plan does not cover

Searching the polarisation maps (they are a check only). Turning a strength limit into a statement about the
theory. More than one pattern in a sky, until stage 3 is done.

## Risks

- **The shape.** If the true edge is smooth, the search is limited by the texture's large features and no method
  can do much better than the 2011 search did. Stage 4 opens with a reading of the current theory on the edge.
- **The empty skies are too clean.** Real maps hold faint point sources and leftover Galaxy. Stage 4 uses Planck's
  own simulated skies, and the checks across maps and frequencies exist for this.
- **Many methods, many chances.** Trying more methods raises the number of false alarms. The 1-in-20 rate is
  therefore set for the frozen pipeline as a whole.
- **We have already looked.** The explorer shows the real sky. The freeze in stage 6, with everything set on
  simulated skies, is what keeps that from mattering.

## Decisions, as the owner settled them (D1)

1. **Shapes and sizes** as listed above.
2. **False-alarm rate:** 1 empty sky in 20 for the whole pipeline.
3. **Empty skies:** our own for stages 1 to 3, Planck's published ones added from stage 4 if they fit on the disk.
4. **The learned detector:** wait for stage 3 and build it only if a gap shows.
5. **The repository:** `tripptytrip/cmb_analysis`, private, with tests run on every push.
6. **Heavy runs:** stage 4's full-resolution part on a pod, cost confirmed before each launch.
