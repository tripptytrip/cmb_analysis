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

## D2 — Stage 0, first run: the real sky passes the check, and the check misses one of its own three tests by one sky

**Date:** 2026-11-26 (the run was made on 2026-11-25, from 22:29 to 23:13)  
**Why:** stage 0 asks whether our simulated empty skies are like the real one (`docs/prereg/stage0.md`). It was
preregistered (fe0d94d), built (16ba0ad) and run once, from a clean tree at that commit: 10,000 empty skies (seeds
10,001 to 20,000) and 300 stand-in skies (20,001 to 20,300), on one core, in 44 minutes. The results are in
`docs/data/stage0/run1/`.

### The four predictions, as they came out

| | prediction | came out | |
|---|---|---|---|
| P1 | the real sky passes | none of the 28 statistics outside, none beyond all; noise ratio 0.999 (limits 0.85 to 1.15) | held |
| P2 | of 100 stand-in skies drawn from the model, at least 96 pass | 97 pass | held |
| P3 | of 100 stand-ins made 5% too strong, at least 95 fail | 94 fail | **not held** |
| P4 | of 100 stand-ins built without the base grid's pixel factor, at least 95 fail | 100 fail | held |

The preregistration says what a miss on P3 means (§10): "If P2, P3 or P4 fails, the check itself is at fault and
P1's result is not relied on until it is mended." **So stage 0 has not passed.** The real sky's result is set down
below as it came out, and is not relied on yet.

### The real sky against the 10,000 empty skies

Band strengths are in µK², spreads in µK; the rest are plain numbers. A value is "outside" if fewer than 14 of the
10,000 lie below it, or fewer than 14 above. None is.

| statistic | real sky | empty skies, average | their spread | real sky, in spreads from the average | empty skies below the real value |
|---|---|---|---|---|---|
| band 2–4 | 130.4 | 334.0 | 130.2 | −1.56 | 155 |
| band 5–9 | 66.01 | 71.74 | 13.59 | −0.42 | 3,575 |
| band 10–19 | 17.23 | 18.13 | 1.753 | −0.51 | 3,154 |
| band 20–39 | 5.131 | 5.437 | 0.2622 | −1.16 | 1,198 |
| band 40–79 | 1.941 | 1.964 | 0.04847 | −0.48 | 3,188 |
| band 80–149 | 0.7998 | 0.7961 | 0.01074 | +0.34 | 6,337 |
| band 150–249 | 0.2398 | 0.2400 | 0.00228 | −0.06 | 4,842 |
| band 250–399 | 0.02014 | 0.02045 | 0.00026 | −1.20 | 1,032 |
| spread base | 75.28 | 79.05 | 2.261 | −1.67 | 221 |
| skewness base | −0.00922 | 0.00001 | 0.03688 | −0.25 | 3,973 |
| kurtosis base | −0.00652 | −0.00674 | 0.04175 | +0.01 | 5,241 |
| edge base | 0.9893 | 0.9633 | 0.01501 | +1.73 | 9,540 |
| spread w128 | 58.10 | 63.02 | 2.811 | −1.75 | 174 |
| skewness w128 | −0.01554 | −0.00005 | 0.06896 | −0.22 | 4,081 |
| kurtosis w128 | 0.03286 | −0.01605 | 0.08823 | +0.55 | 7,408 |
| edge w128 | 0.9496 | 0.9579 | 0.01925 | −0.43 | 3,354 |
| spread w64 | 45.61 | 51.87 | 3.359 | −1.86 | 121 |
| skewness w64 | −0.04934 | −0.00025 | 0.1150 | −0.43 | 3,278 |
| kurtosis w64 | 0.06021 | −0.03696 | 0.1628 | +0.60 | 7,585 |
| edge w64 | 0.9531 | 0.9689 | 0.03193 | −0.49 | 3,148 |
| spread w32 | 35.88 | 43.66 | 3.895 | −2.00 | 89 |
| skewness w32 | −0.1122 | −0.00058 | 0.1729 | −0.65 | 2,521 |
| kurtosis w32 | 0.04256 | −0.07290 | 0.2577 | +0.45 | 7,202 |
| edge w32 | 0.9963 | 0.9836 | 0.06289 | +0.20 | 5,869 |
| spread w16 | 26.48 | 35.94 | 4.419 | −2.14 | 46 |
| skewness w16 | −0.1203 | −0.00084 | 0.2444 | −0.49 | 3,078 |
| kurtosis w16 | −0.1917 | −0.1366 | 0.3659 | −0.15 | 5,014 |
| edge w16 | 0.9502 | 1.042 | 0.1582 | −0.58 | 3,005 |

- **Known in advance (§9), and it came out so:** the real sky has less large-scale strength than the model's
  average. Its spread is 1.7 of the empty skies' spreads low on the base map and 2.1 low on the coarsest (46 of the
  10,000 empty skies are lower still), and the band 2–4 is 1.6 low. All inside the limits.
- Skewness and kurtosis are within 0.7 spreads of the average on every working map.
- The edge statistic of the base map is 1.7 high (0.989 against 0.963; 460 of the 10,000 are higher): next to the
  mask, the real sky is a little stronger against the rest of the sky than our empty skies are. Leftover emission
  from the Galaxy would push it that way, and the empty skies leave that out (§4). Inside the limits; worth
  remembering when a method flags something beside the mask.
- **Noise:** real 1.034 µK, simulated 1.035 µK, ratio 0.999.
- **Sky kept:** base 74.7%, w128 68.7%, w64 66.0%, w32 62.8%, w16 59.3%; the base under the half-mission mask 69.0%.

### Why P3 missed: the diagnosis

Not a registered run, and it claims nothing: `experiments/stage0.py diagnose`, at de94fe5, results in
`docs/data/stage0/diagnosis1.json`. It reads run 1's table of spent skies and makes 2,000 new skies on building
seeds (1 to 2,000). Its question: how often does the pass rule really fail a sky drawn from the model, and a sky
made 5% too strong? Run 1 measured each on 100 skies.

| | run 1's 10,000 skies | 1,000 new skies | run 1's 100 stand-ins |
|---|---|---|---|
| a sky drawn from the model fails | 160 (1.6%) | 15 (1.5%) | 3 |
| a sky 5% too strong fails | 9,731 (97.3%) | 979 (97.9%) | 94 |

(First column: each of the table's skies is judged against the others. For the second row its band strengths are
first multiplied by 1.05 and its spreads by the square root of that, which is what 5% more squared strength at
every multipole does to them.)

- **The check is as sharp as the prediction took it to be.** It catches a 5% excess 97 times in 100. P3 asked for 95.
- **The test of it was too small.** At that rate, 100 stand-ins give 94 or fewer one time in twenty (4.9%), and that
  is what happened. The same test would also have passed a much blunter check: one catching only 93% clears "95 of
  100" 29 times in 100. So 100 stand-ins could not tell a sound check from a blunt one, in either direction. P2 had
  the same weakness and came through it: a true pass rate of 98.4% misses "96 of 100" one time in 45.
- **The error is mine, in the preregistration.** §8's bars (96, 95 and 95 of 100) were set by judgment before
  anything was built. No rule was stated for them, against D1's "every number set by a stated rule", and no step
  was laid down to measure the rates they rest on, on building seeds, between the build and the run. The rehearsal
  tested the plumbing only. For later stages: a prediction that is a count gets its number of skies from a stated
  rule about what it must tell apart, and the rate it rests on is measured on building seeds before the run.
- **How faint an excess the rule sees,** from the same table: 3% is caught 35 times in 100, 2% is caught 8 times in
  100. The rule as registered notices an overall excess of 5% and mostly misses one of 3%.

**One more thing was looked at, and is recorded because it was looked at.** A 29th statistic: all eight bands
together (each band's strength over the empty skies' average, weighted by how sharply the table knows that band).
With it the rule would catch a 5% excess 99.6% of the time and a 3% excess 52%, and would fail a model sky 1.7% of
the time in place of 1.6%. The real sky's value on it is 0.9948: half a percent under the model's average, where
the empty skies scatter by 0.8%. 2,651 of the 10,000 lie below it. It is **not** added to the check, for the
reasons below.

### The mend: amendment 1

Written into `docs/prereg/stage0.md` with this entry, before the repeat is built or run.

- **One change.** P2, P3 and P4 are each tested on 1,000 stand-ins in place of 100, against the same bars as shares:
  at least 96% pass, at least 95% fail, at least 95% fail. *Rule for 1,000: enough that a check two points under its
  bar clears it less than one time in 100. 500 are too few (4 times in 100); 1,000 do (6 times in 1,000).* A check
  at the rates measured above misses its bar on 1,000 about one time in 100,000.
- **Nothing else changes:** not the working maps, the empty sky, the 28 statistics or the pass rule.
- **The whole run is repeated on fresh seeds:** a new table of 10,000 empty skies (30,001 to 40,000) and 3,000
  stand-ins (40,001 to 43,000). About 55 minutes on one core.
- **P1 in the repeat is not a second test of the real sky.** The real sky's 28 values are the same numbers as in
  run 1. The repeat shows only whether run 1's verdict hung on its particular 10,000 skies.
- **Why the 29th statistic is left out.** One change at a time. The diagnosis says the check is as sharp as it was
  designed to be. And the real sky's value on that statistic has been seen, so adding it now would be choosing a
  test knowing its answer. It stays on record as the first thing to try if the repeat shows the check's reach is
  really under its bar.
- **If a prediction misses again, nothing further is run** and the stage stops for the owner.

**Impact:** `docs/data/stage0/run1/` (run 1 as it came out), `docs/data/stage0/diagnosis1.json`, amendment 1 in
`docs/prereg/stage0.md`, `docs/seeds.md` (10,001 to 20,300 spent; 30,001 to 43,000 claimed). Also mended at de94fe5:
the tests on GitHub, which had never started (a punctuation error of mine in the workflow file), and the run's
manifest, which now names the code the run began with and not the tree as the run left it.

## D3 — Stage 0 passes on the repeat: the empty skies are like the real one, as far as the check can see

**Date:** 2026-11-26  
**Why:** amendment 1 (D2) laid down one repeat of stage 0's run, with the check's own tests on 1,000 stand-ins each.
It was registered at d47cbdc, built at 63f6ea3 and pushed to GitHub before the run began. The run was made once,
from a clean tree at 63f6ea3: 10,000 new empty skies (seeds 30,001 to 40,000) and 3,000 stand-ins (40,001 to
43,000), on one core. It took 76 minutes by the clock, 54 of them computing; the governor held it back while other
work had the machine. The results are in `docs/data/stage0/run2/`.

**Correction, 2026-11-26, later the same day.** The paragraph above has the order wrong. The run was started at
08:49:17 and the push reached GitHub at 08:50:30: a minute after the run began, not before it. What holds is that
the amendment and the build were on GitHub more than an hour before the run gave its first result (09:56).

### The four predictions, as they came out

| | prediction | came out | |
|---|---|---|---|
| P1 | the real sky passes | none of the 28 statistics outside, none beyond all; noise ratio 0.999 | held |
| P2 | of 1,000 stand-ins drawn from the model, at least 960 pass | 976 pass | held |
| P3 | of 1,000 stand-ins made 5% too strong, at least 950 fail | 987 fail | held |
| P4 | of 1,000 stand-ins built without the base grid's pixel factor, at least 950 fail | 1,000 fail | held |

**Stage 0 passes**, by amendment 1's rule: all four hold in run 2.

### What that says, and what it does not

- Our empty skies agree with the real sky on all 28 statistics, within three-sigma limits, against two separate
  tables of 10,000 empty skies. The noise agrees to a part in a thousand.
- The check that says so has itself been tested. It passes a sky drawn from the model 98 or 99 times in 100, it
  catches a sky 5% too strong 97 to 99 times in 100, and it caught every sky built without the pixel factor. It
  mostly misses an excess of 3% (D2). So the agreement is good to about 5% in squared strength, and not finer.
- P1 in run 2 is not a second test of the real sky (amendment 1). The real sky's 28 numbers are those of D2's
  table. Against the new table the counts moved a little and no verdict changed.
- **The real sky's large-scale spread is low, as known in advance (§9).** Among all 20,000 empty skies of the two
  runs, 79 have a lower spread than the real sky on the coarsest map (w16), 163 on w32 and 248 on w64: about 1 in
  250, 1 in 120 and 1 in 80. The rule's limit is 14 in 10,000, so this is inside, and it is nearer the limit than
  anything else. It matters later: thresholds for the largest patterns will be set on skies that vary more at large
  scales than ours does, so they come out cautious. The model's strengths are kept (§10's first choice), and the
  question comes back at the freeze (stage 6).
- What the empty skies leave out is unchanged (§4): leftover emission from the Galaxy and from point sources, and
  the unevenness of the noise. The one sign of it here is the base map's edge statistic, 1.7 spreads high in both
  runs.

### My expectation was off, and why

Amendment 1 said what I expected: about 984 passes in P2, give or take 4, and about 974 fails in P3, give or take 5.
They came out at 976 and 987, each two or more of my "give or take" away, and both on the side of a stricter rule.
Both predictions held with room to spare. It is the expectation that was wrong, and this is why (not a registered
run: `experiments/stage0.py tables`, at 6903bbe, results in `docs/data/stage0/tables_compared.json`; every sky in
it is spent and no new sky is made).

The rule's limits are not fixed numbers. They are the extremes of whatever table the rule is given: for each
statistic the 14th lowest and 14th highest of 10,000, and the lowest and highest of all. Those move from one table
to the next, and the rule's rates move with them.

| | against run 1's table | against run 2's table |
|---|---|---|
| run 1's 10,000 skies that fail | 160 | 195 |
| run 2's 10,000 skies that fail | 103 | 155 |
| run 1's skies, made 5% too strong, that fail | 9,731 | 9,890 |
| run 2's skies, made 5% too strong, that fail | 9,742 | 9,887 |
| run 2's P2 stand-ins that fail (of 1,000) | 20 | 24 |
| run 2's P3 stand-ins that fail (of 1,000) | 965 | 987 |

(A table's own skies are each judged against the others. "Made 5% too strong" is by scaling, as in D2.)

Run 2's table is the stricter yardstick. Its highest value of the band 150–249, for one, sits 3.4 spreads above the
average where run 1's sits 4.0. So the rule fails a model sky between 1.0% and 2.0% of the time, and catches a 5%
excess between 97.3% and 98.9% of the time, depending on the table. My "give or take" counted the luck of the
stand-ins and left out the luck of the table.

**For later stages:** a limit that rests on a table's 14 most extreme skies is itself uncertain: the share of skies
beyond it is known to about a quarter (one over the square root of 14). The searches' thresholds will rest on far
more skies (1 empty sky in 20 is 500 of 10,000, known to about 4%), but every threshold gets its uncertainty
stated, and a rate measured against one table is quoted with the table's share of the luck.

### What stage 0 hands on

- `cmb_analysis/inputs/`: the model's strengths, the map's blur, the measured noise strengths and the working
  masks. `cmb_analysis/skies.py` makes an empty sky from a seed in a quarter of a second, and
  `cmb_analysis/working.py` brings any sky to the five working maps.
- **A limit of the grids, found while building** (16ba0ad, `tests/test_working.py`). A grid holds multipoles above
  twice its Nside only roughly. Splitting a map into waves all the way up to three times Nside is good to about a
  part in a thousand when the map's own content stops at twice Nside, and was 14% off in one trial where it did
  not. Later stages keep their filters at or below twice Nside.
- **Planck's own simulated skies.** The plan asked stage 0 to check that a useful number fits on the disk before
  decision 3 is acted on. The ESA archive serves 1,000 simulated backgrounds and 300 simulated noise maps that went
  through SMICA (`dx12_v3_smica_cmb_mc_00000` to `00999`, `dx12_v3_smica_noise_mc_00000` to `00299`). Each is a
  604 MB file holding temperature and polarisation at full resolution: 785 GB in all. The data disk has 127 GB
  free. As delivered, about 100 pairs would fill it. Reduced as it arrives to what the search reads (temperature
  only, background and noise added into one map, the fetched files deleted), a sky is 201 MB at full resolution and
  13 MB at Nside 512: 300 skies take 60 GB at full resolution, or 4 GB at Nside 512. So they fit if they are reduced
  as they arrive, and not otherwise. One file came down in under 40 seconds.

  **Note, 2026-11-26, afternoon: there is more room than I found.** The owner pointed out an 8 TB external drive
  on this machine (`/media/michael/expansion`; 5.6 TB free today). I had looked only at the disk the project's data
  is on. Planck's simulated skies as delivered, all 785 GB, take a seventh of that free space, so decision 3's
  condition is met without reducing anything on arrival. Nothing has been fetched. Which skies and how many is for
  stage 4's preregistration to say.

### Also found

- **The tests on GitHub.** They had never started (D2). Once the workflow was mended every test passed there, and
  then the job hung: after the last explorer test had printed PASS, its Node process never exited. I cancelled it
  after three hours. That is about 180 minutes of the account's monthly allowance for private repositories, spent on
  nothing. The job now has a ten-minute limit, Node pinned to the version the tests are run with here (22), and a
  two-minute limit on every Node command. I did not find why the runner's Node hung; the same script exits cleanly
  here.

**Note, 2026-11-26, later the same day.** With the limits in place the job on GitHub ran in a minute, and one test
failed: the one that checks seed 1's sky against its recorded bits. On that machine the sky differed in its last
digits (the ten digits printed agreed), though the library versions were the same and the earlier job, on another of
GitHub's machines, had matched. That is the limit `docs/determinism.md` already states (nothing is claimed across
kinds of processor), now seen. The test was at fault for treating any machine with the same libraries as the same
platform. It now checks the bits only where the processor's widest instructions match too, and checks agreement to a
part in ten million everywhere. Stage 0's results are not touched by this: every run was made whole on one machine.
It will matter in stage 4 if a run is spread over pods.

**Note, 2026-11-26, later still.** The job after that passed, bits and all, on an Intel processor that offers
AVX-512, as this project's AMD one does. So the machine that differed most likely lacked AVX-512; its processor was
not recorded. The job now prints the processor it runs on.

### For the owner

Stage 0 ends here, for his go or stop. Three things are his.

1. **Whether stage 0 stands as passed.** The first run missed one prediction. I mended it by the route the
   preregistration lays down (diagnose, a dated amendment, one repeat on fresh seeds) and did not wait for him
   first, since the repeat cost an hour of one core and nothing else. Both runs are on record as they came out.
2. **Merging `stage0` into `main`.**
3. **Stage 1:** the harness, the baseline and the ceiling at low resolution. It begins with its own
   preregistration.

**Impact:** `docs/data/stage0/run2/`, `docs/data/stage0/tables_compared.json`, the README's status. Nothing of
stage 1 is built.

**The owner's answer, 2026-11-26:** "0 stands, happy with your handling. merge. go for stage 1". So stage 0 stands
as passed, `stage0` is merged into `main`, and stage 1 begins on its own branch with its preregistration.

## D4 — Stage 1 preregistered, built and piloted: the harness, the ceiling and the baseline

**Date:** 2026-11-26  
**Why:** the owner's go for stage 1 (D3). The plan's question for it: does the harness measure what the floor
predicts? The harness is the machinery every later stage rests on: it plants a pattern in a simulated sky, runs a
method, and says how strong the pattern must be for the method to find it. Stage 1 runs it on the one case whose
answer can be worked out beforehand, the best possible detector told exactly what to look for and where.

This entry is written before the registered run. It records what was built, what a first look on building seeds
found, where the preregistration departs from the plan, and what two pilots showed. None of it is a registered
result. The run is D5.

### What was built

- `cmb_analysis/shapes.py`: the six shapes and their Legendre transforms. The blurred disks are the flat disk seen
  through a Gaussian blur; with that definition the code gives back the plan's table of floors.
- `cmb_analysis/floor.py`: the floor for any kind of pattern at any setting.
- `cmb_analysis/points.py`: reads a round filter's output exactly at any point of the sky from a map's waves, so
  the oracle is not tied to pixel centres.
- `cmb_analysis/harness.py`: planting, the oracle, the disk average searched over every place and size, and the
  exact strength at which each pattern in each sky is first found.
- `experiments/stage1.py`: one code path at three sizes (a two-minute smoke test, the pilot, the run).
- 65 tests, 40 of them new.

**The short cut the plan asked for, taken one step further.** Every method here is linear: its score for a sky
with a pattern in it is its score for the empty sky plus the strength times its score for the pattern alone. So
there is no list of strengths to try. For every pair of an empty sky and a pattern the harness works out the exact
strength at which that pattern would first be found, and the half-found strength is the median of those. The
plan's strengths (2 to 12 floors) are kept for reporting only.

### What the first look found (building seeds; it claims nothing)

1. **On a whole sky the harness and the floor agree.** For all 66 kinds the oracle's spread was within 4% of the
   floor's one-sigma strength (the scatter of a small look), and its answer to a planted pattern of strength 1 was
   1.000.
2. **A map cut at its mask's edge holds its own waves cleanly only up to about its Nside.** This was not foreseen
   and it changed the design. My first setting read a coarse map (Nside 128, cut at its own mask's edge) up to
   multipole 256. With the mask, that map held 13 times its whole-sky strength there: the sharp cut spills
   large-scale strength into the fine waves, where the smoothing has left almost nothing of the sky to compete with
   it. The masked base map (Nside 256), read to the same multipole, holds 1.08 times; it passes 1.10 at about
   multipole 270, 1.25 at 305, and reaches 20 times at 512. A map weakened by the mask's share but never cut holds
   under 1.25 times all the way to 512, so it is the cut that leaks and not the mask as such.
   - **For this stage:** the methods read the masked base map up to multipole 256 and score on the Nside 128 grid.
   - **For stage 4,** which needs finer detail: reading any masked map much above its own Nside needs the cut
     softened or a finer map. Stage 0's rule (filters at or below twice Nside) was about whole skies. With the mask
     the working limit is about once Nside.
3. **The mask costs the oracle little where a pattern is mostly in view,** and a filter built from the masked
   map's own measured strength did no better than the plain one. The plain one is used.

### Where the preregistration departs from the plan

Said in the preregistration's §14, and repeated here because they are the owner's to overrule.

1. **The ceiling with the mask is not a strict bound.** On a whole sky the oracle is the best possible test and
   nothing can beat it. With the mask it is a good filter on a sky with holes, not the best possible use of that
   sky. What nothing can beat, mask or no mask, is the floor.
2. **"With the mask" is judged on clear patterns** (95% or more of the disk kept), at radii that have at least 20
   clear places: up to 30° or 45°. At 60° and 90° almost no pattern can be clear, and what the mask costs there is
   reported, not judged.
3. **The floor is the floor at this stage's setting** (multipoles up to 256). It keeps all of the full-resolution
   information for four of the six shapes, half for the disk blurred by 0.25°, and 6% for the sharp disk.
4. **The setting** is the masked base map read to multipole 256, not one of stage 0's coarser working maps.
5. **A candidate is a cell** (a pixel and a radius over the threshold), not yet a merged peak.

### The pilots

Two, on building seeds, at a quarter of the run's size. Their numbers are in the preregistration under "After the
pilots". The first took 27 minutes with the machine to itself. Both passed every
rule, and every number they share agrees to better than a part in ten trillion.

**A fault in one of my own predictions, found and mended before the run.** P4 (a) asked that the oracle's share of
false alarms lie within a band around 1 in 20, and I had set the band from the scatter of the evaluation skies
alone. The scores are divided by a spread that another set of skies measured, and that set's luck moves every
score together. It is the mistake D3 records against me in stage 0, caught this time by going through each
prediction for it before the run. The band now holds both (the preregistration's amendment 1), and the second
pilot ran the mended code.

### What the pilot shows about the two methods (nothing is claimed)

- **The oracle with the mask.** Over clear patterns its half-found strength is 0.99 to 1.04 of the whole-sky
  answer at radii up to 45°. Over all patterns that are not hidden (70% or more of the disk kept) it is 1.00 to 1.07 up to 20°, and
  rises to 1.1 to 1.2 at 30° to 90°, less for the smooth shapes (1.02 to 1.10).
- **The baseline's threshold** is 4.68: the plain disk average, searched over every place and eleven radii, needs
  a score that high before 1 empty sky in 20 gives a candidate. The oracle, which makes one test, needs 1.96. So
  searching alone costs a factor of 2.4.
- **The baseline's half-found strength** is 5 to 24 floors, against the oracle's 2. As a multiple of the oracle's:
  2.5 to 3.3 for ramps and bumps of 30° and more, which is barely over the cost of searching, so for large smooth
  patterns a plain disk average is already close to the best a search can do. For the sharp-edged disks it is 5 to
  10, so there a better method has a factor of 2 to 4 to win.
- **The found rule's size condition bites on smooth shapes.** A ramp or a bump has most of its weight near its
  centre, and the disk that responds best to it is smaller than its radius. Where the list of radii has a smaller
  one within the factor of 1.5, the baseline is found at that one. At 2° and 5° it has none, and the baseline's
  half-found strength there is a third or more worse than at the radii either side. This is a property of the
  scoring rule, not of the method, and stage 2 should decide what "the right size" means for a pattern with no
  edge before it compares methods on them.

**Impact:** `docs/prereg/stage1.md` with its "After the pilots", `docs/data/stage1/pilot/`, the new modules and
tests, `docs/seeds.md` (50,001 to 56,002 claimed).

## D5 — Stage 1 passes: the harness measures what the floor predicts

**Date:** 2026-11-27 (the run was made on 2026-11-26, from 20:09 to 21:26)  
**Why:** the registered run of stage 1 (`docs/prereg/stage1.md`), made once, from a clean tree at 874167d, on seeds
nobody had looked at: three sets of 2,000 empty skies (50,001 to 56,000), 200 places (seed 56,001) carrying all 66
kinds of pattern, and 300 checks by planting for real (seed 56,002). One core, 76 minutes; the governor paused it
once, for twelve seconds, when the processor reached 95 °C. The preregistration, the pilots and amendment 1 were on
GitHub before the run began, by ten seconds: the push landed at 20:09:14 and the run started at 20:09:24. They had
been committed here before that, and the registered seeds were first touched by this run. Results:
`docs/data/stage1/run1/`. The real sky was not read.

### The five predictions, as they came out

| | prediction | came out | |
|---|---|---|---|
| P1 | whole sky: for each of the 66 kinds, the oracle's half-found strength is within 10% of 1.96 floors | 0.994 to 1.006 of it | held |
| P2 | with the mask, over clear patterns: the same, for each kind with at least 20 clear places | 1.000 to 1.036, for the 54 kinds judged (radii up to 45°) | held |
| P3 | the short cut is right: all 300 checks by planting for real | 300 of 300 not found just under the worked-out strength, 300 of 300 found just over | held |
| P4 (a) | the oracle's share of false alarms is 1 in 20 | whole sky 0.0503 (band 0.0491 to 0.0509); with the mask 0.0501 (band 0.0492 to 0.0508) | held |
| P4 (b) | the baseline gives a candidate in 65 to 135 of set C's 2,000 empty skies | 94 | held |
| P5 | nothing under the floor, and the baseline never ahead of the oracle | lowest half-found strength anywhere 1.95 floors (the bar was 1.76); the baseline is behind the oracle for all 66 kinds | held |

**Stage 1 passes.** P1 and P2 are the plan's rule; P3, P4 and P5 are the harness's own checks.

P4 (a) was judged by the rule as amended before the run (the preregistration's amendment 1). It also holds by the
rule as first registered: the shares are 1.4 and 0.7 of set C's standard errors from 0.05, where 2.58 were allowed. So
the amendment changed no verdict.

### What that says, and what it does not

- **The machinery is right on the case that can be worked out beforehand.** Told the shape, the radius and the
  place, on a whole sky, the best possible detector finds half of the planted patterns at 1.96 times the floor's
  one-sigma strength. The harness measured that, for every shape and radius, to within 0.6%.
- **The short cut is exact.** The strength at which a pattern is first found, worked out from the empty sky and the
  pattern apart, agreed with really adding the pattern to the map and searching the sum in every one of 300 checks,
  to within the half percent tested.
- **False alarms are as set.** 94 of 2,000 fresh empty skies gave the baseline a candidate, where 1 in 20 is 100.
- **It says nothing about the real sky,** which was not read; nothing about any method but the oracle and the plain
  disk average; and nothing above multipole 256.
- **A "give or take" in these tables** is the spread between ten blocks of set C's skies: at most 0.3% on the whole
  sky and 0.3% for clear patterns. The luck of set A and of the draw of places is not in it (the
  preregistration's caution).

### The floor at this stage's setting

One-sigma strength in µK, reading multipoles 2 to 256 of the base map.

| shape | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| disk | 29.9 | 23.9 | 18.1 | 15.2 | 12.8 | 10.5 | 9.1 | 7.6 | 6.4 | 5.8 | 5.4 |
| edge025 | 30.6 | 24.4 | 18.4 | 15.5 | 13.0 | 10.7 | 9.3 | 7.7 | 6.5 | 5.9 | 5.5 |
| edge1 | 37.7 | 29.2 | 21.9 | 18.4 | 15.4 | 12.6 | 11.0 | 9.1 | 7.7 | 7.0 | 6.5 |
| edge3 | 69.2 | 44.9 | 31.1 | 25.6 | 21.3 | 17.5 | 15.2 | 12.7 | 10.7 | 9.8 | 9.2 |
| ramp | 49.4 | 41.7 | 35.7 | 33.2 | 31.5 | 30.6 | 30.6 | 31.3 | 33.5 | 37.2 | 54.5 |
| bump | 60.9 | 52.3 | 45.7 | 43.1 | 41.6 | 41.1 | 41.6 | 43.4 | 47.3 | 53.5 | 81.7 |

### The oracle on a whole sky: half-found strength over 1.96 floors (P1)

| shape | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| disk | 1.001 | 0.995 | 0.996 | 1.004 | 1.003 | 0.999 | 0.995 | 1.001 | 1.003 | 1.002 | 1.001 |
| edge025 | 1.001 | 0.995 | 0.997 | 1.004 | 1.002 | 0.999 | 0.994 | 1.000 | 1.003 | 1.002 | 1.002 |
| edge1 | 1.004 | 0.997 | 0.998 | 1.004 | 0.998 | 0.999 | 0.994 | 0.999 | 1.002 | 1.004 | 1.003 |
| edge3 | 1.002 | 0.999 | 1.002 | 1.005 | 1.000 | 0.996 | 0.994 | 1.001 | 1.001 | 1.001 | 1.003 |
| ramp | 1.005 | 1.004 | 0.998 | 1.001 | 1.006 | 0.996 | 1.002 | 0.998 | 1.000 | 1.001 | 1.002 |
| bump | 1.005 | 1.003 | 1.000 | 1.000 | 1.001 | 0.999 | 0.999 | 1.000 | 1.004 | 1.004 | 1.006 |

### The oracle with the mask

**Over clear patterns** (95% or more of the disk kept): half-found strength over 1.96 floors. P2 judged the radii
with at least 20 clear places, 2° to 45°.

| shape | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| disk | 1.010 | 1.007 | 1.011 | 1.012 | 1.011 | 1.019 | 1.011 | 1.024 | 1.034 | 1.093 | – |
| edge025 | 1.010 | 1.007 | 1.011 | 1.012 | 1.011 | 1.019 | 1.011 | 1.024 | 1.035 | 1.092 | – |
| edge1 | 1.008 | 1.006 | 1.010 | 1.009 | 1.009 | 1.018 | 1.010 | 1.023 | 1.034 | 1.094 | – |
| edge3 | 1.006 | 1.006 | 1.011 | 1.007 | 1.007 | 1.015 | 1.009 | 1.021 | 1.036 | 1.100 | – |
| ramp | 1.006 | 1.005 | 1.005 | 1.007 | 1.002 | 1.005 | 1.008 | 1.006 | 1.006 | 1.024 | – |
| bump | 1.005 | 1.002 | 1.004 | 1.005 | 1.000 | 1.005 | 1.005 | 1.005 | 1.008 | 1.021 | – |
| *clear places, of 200* | 118 | 113 | 104 | 101 | 90 | 80 | 67 | 64 | 34 | 12 | 0 |

**Over all patterns that are not hidden** (70% or more of the disk kept):

| shape | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| disk | 1.025 | 1.022 | 1.034 | 1.036 | 1.042 | 1.056 | 1.059 | 1.093 | 1.139 | 1.184 | 1.170 |
| edge025 | 1.025 | 1.022 | 1.033 | 1.036 | 1.041 | 1.055 | 1.059 | 1.093 | 1.139 | 1.185 | 1.170 |
| edge1 | 1.021 | 1.018 | 1.030 | 1.033 | 1.038 | 1.051 | 1.056 | 1.091 | 1.139 | 1.182 | 1.167 |
| edge3 | 1.015 | 1.014 | 1.025 | 1.026 | 1.034 | 1.043 | 1.051 | 1.087 | 1.135 | 1.175 | 1.159 |
| ramp | 1.020 | 1.016 | 1.021 | 1.023 | 1.025 | 1.027 | 1.032 | 1.038 | 1.055 | 1.073 | 1.078 |
| bump | 1.017 | 1.012 | 1.016 | 1.016 | 1.018 | 1.018 | 1.016 | 1.014 | 1.016 | 1.025 | 1.039 |
| *places, of 200* | 145 | 141 | 144 | 141 | 139 | 130 | 119 | 112 | 104 | 119 | 200 |

- **The mask costs a pattern in clear view almost nothing:** 0 to 2% up to 20°; at 30° and 45°, 2 to 4% for the
  edged shapes and under 1% for the smooth ones.
- **At 60°, where only 12 places were clear and the rule did not judge, the edged shapes came out at 1.09 to 1.10**
  and the smooth ones at 1.02. A 60° disk can be 95% kept by area and still have a good part of its rim behind the
  mask, and the rim is where an edged pattern's information is. So "how much of the disk is kept" is the wrong
  measure of how clear a large edged pattern is; the share of its rim would be nearer.
- **Over everything not hidden** the mask costs 1 to 6% up to 20° and 9 to 18% from 30° up for the edged shapes,
  2 to 8% for the ramp, 1 to 4% for the bump.
- **A small pattern behind the mask is lost:** for the hidden class at 2° and 3° the half-found strength is
  hundreds to thousands of times the floor.

### The baseline: the plain disk average, searched

Its threshold is **4.60**: searched over every place and eleven radii, it needs a score that high before 1 empty
sky in 20 gives a candidate. The oracle, which makes one test, needs 1.96. Searching alone costs a factor of
2.3. Radius by radius the threshold would be 4.59, 4.40, 4.17, 4.03, 3.87, 3.70, 3.61, 3.50, 3.33, 3.34, 3.55: the small radii,
with the most independent places, set it.

Half-found strength in floors, over patterns that are not hidden:

| shape | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| disk | 9.5 | 9.7 | 11.8 | 12.4 | 13.5 | 14.8 | 15.8 | 17.4 | 19.4 | 21.8 | 20.7 |
| edge025 | 9.3 | 9.5 | 11.6 | 12.2 | 13.3 | 14.6 | 15.5 | 17.1 | 19.1 | 21.4 | 20.4 |
| edge1 | 8.2 | 8.2 | 10.1 | 10.4 | 11.4 | 12.4 | 13.2 | 14.5 | 16.2 | 18.2 | 17.3 |
| edge3 | 6.9 | 6.6 | 8.2 | 7.8 | 8.5 | 9.2 | 9.8 | 10.6 | 11.8 | 13.3 | 12.8 |
| ramp | 10.3 | 7.7 | 11.2 | 8.1 | 7.8 | 7.2 | 7.0 | 6.0 | 5.5 | 5.5 | 6.6 |
| bump | 9.5 | 7.2 | 10.1 | 7.4 | 7.0 | 6.3 | 6.2 | 5.2 | 4.8 | 5.1 | 5.9 |

The same in µK, with the oracle's beside it for 10°: the baseline needs 173 µK for the sharp disk and
292 µK for the bump, where the oracle needs 26 and 83.

As a multiple of the oracle's over the same patterns, the baseline's half-found strength runs from 2.4 to 9.4:

| shape | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| disk | 4.7 | 4.8 | 5.8 | 6.1 | 6.6 | 7.2 | 7.6 | 8.1 | 8.7 | 9.4 | 9.0 |
| edge025 | 4.6 | 4.8 | 5.8 | 6.0 | 6.5 | 7.1 | 7.5 | 8.0 | 8.5 | 9.2 | 8.9 |
| edge1 | 4.1 | 4.1 | 5.0 | 5.1 | 5.6 | 6.0 | 6.4 | 6.8 | 7.3 | 7.8 | 7.6 |
| edge3 | 3.5 | 3.3 | 4.1 | 3.9 | 4.2 | 4.5 | 4.7 | 5.0 | 5.3 | 5.8 | 5.6 |
| ramp | 5.2 | 3.9 | 5.6 | 4.1 | 3.9 | 3.6 | 3.5 | 3.0 | 2.7 | 2.6 | 3.1 |
| bump | 4.8 | 3.6 | 5.1 | 3.7 | 3.5 | 3.1 | 3.1 | 2.6 | 2.4 | 2.5 | 2.9 |

### What the baseline's numbers suggest for stage 2 (nothing here is a claim about a later method)

1. **For large smooth patterns a plain disk average is already near the best a search can do.** For ramps and
   bumps of 30° to 60° it needs 2.4 to 3.0 times the oracle's strength, and searching alone costs 2.3. A cleverer
   method has little left to win there.
2. **For sharp-edged patterns there is a factor of 2 to 4 to win.** There the baseline needs 5 to 9 times the
   oracle's strength. In µK the baseline needs nearly the same strength whatever the edge (173 to 181 µK at 10°
   for the four disks): a disk average does not see an edge. The oracle does: 26 µK for the sharp disk, 43 µK with
   the edge blurred to 3°.
3. **The found rule's size condition bites on smooth shapes.** A ramp or a bump has most of its weight near its
   centre, and the disk that answers it best is smaller than its radius: the cell that first finds one is at a
   smaller radius of the list every time there is one within the factor of 1.5. At 2° and 5° there is none, and the
   baseline's half-found strength there is a third or more worse than at the radii either side. That is the scoring
   rule, not the method. Stage 2 should settle what "the right size" means for a pattern with no edge before it
   compares methods on them.
4. **A hemisphere-wide smooth pattern can be invisible to the disk average.** At 90° the baseline never finds 23%
   of the ramps and 32% of the bumps, however strong. They are the ones centred on or near the Galaxy's band: their
   centres lie at a median latitude of 10°, against 35° to 40° for the rest, and more than half are inside the
   mask. The maps carry no average level and no dipole, and a smooth pattern that wide is mostly those two. What
   is left of it is strongest at its centre, and when the mask hides the centre a disk's average over the rest
   does not rise with the pattern's strength. (On a whole sky the hemisphere's own average is blind to a 90° ramp
   altogether: less its average and dipole the ramp holds only even multipoles, and a hemisphere's average reads
   only odd ones. It is found through the 60° disk.) The half-found strength is still a number there, because more
   than half are found, but it hides this. The flat disk at 90° is found at every place.
5. **How far the finding cell is from the truth.** For the sharp disks of 30° and more it is at the right radius
   and within a hundredth of a radius of the centre. Below that it is often at the next radius down and up to a
   quarter of a radius off.

### Lessons for the method

- **A map cut at its mask's edge holds its own waves cleanly only up to about its Nside** (D4). Stage 4 needs the
  cut softened or a finer map before it reads finer detail.
- **Three sets of skies, not two.** The spread a score is divided by, the threshold, and the test each need their
  own skies; a sky that helped measure the spread flatters its own score.
- **Go through every prediction for luck that is left out, before the run.** Doing so found the fault in P4 (a).
  It did not decide the outcome this time. In stage 0 the same kind of fault did.
- **Two jobs under the machine's governor stall each other** when a third job holds a core; the later one should
  wait for the earlier one to end.

### For the owner

Stage 1 ends here, for his go or stop. Four things are his.

1. **Whether stage 1 stands as passed,** given the five places where the preregistration departs from the plan
   (D4): above all that the oracle with the mask is not a strict ceiling, only the floor is, and that "with the
   mask" was judged on clear patterns up to 45°.
2. **Merging `stage1` into `main`.**
3. **Stage 2:** the first look at methods M0 to M5 on six shapes and eleven radii at this setting. It claims
   nothing and chooses what stage 3 registers.
4. **Two things stage 2 has to settle and he may want a say in:** what counts as the right size for a pattern with
   no edge (point 3 above), and whether patterns are called clear by the share of their rim kept and not of their
   disk.

**Impact:** `docs/data/stage1/run1/`, `docs/seeds.md` (50,001 to 56,002 spent), the README's status. Nothing of
stage 2 is built.

**The owner's answer, 2026-11-27:** "stage 1 stands, merge, go for stage 2". So stage 1 stands as passed with its
five departures from the plan, `stage1` is merged into `main`, and stage 2 begins on its own branch. He was also
told what I would do about the two things stage 2 has to settle (take a pattern's size as the radius at which it
has fallen to half its central value; call a pattern clear by the share of the oracle's own weights that fall on
kept sky) and gave the go without objecting. That is not the same as his choosing them: they go into stage 2 as my
choices, his to overrule.

## D6 — Stage 2, the first look at the methods: one bank of matched filters does nearly everything, and agreement between methods does not find more

**Date:** 2026-11-27  
**Why:** the owner's go for stage 2 (D5). The plan's words for it: a first look at methods M0 to M5 on six shapes and
eleven sizes at low resolution, on a few hundred skies; nothing is claimed; it chooses what stage 3 registers.

**None of this is a registered result.** Everything here is on building seeds (below 10,000), and the design was
changed once in the light of what the first look showed. What it found is written down so that stage 3 can test it
on seeds nobody has looked at.

### What was done

- **The look's plan was written before any code** (`docs/prereg/stage2-look.md`, ee61788), and what changed after
  look 1 is written into it.
- **Built** (`cmb_analysis/methods.py`, and more in `harness.py`): the ring contrast, the Mexican hat, the needlet,
  the matched filter for each of the six shapes, the edge finder; rules that ask two or three methods to agree at
  the same cell; rules that take whichever of several methods finds a pattern. 79 tests.
- **Two looks, both on pods,** because other sessions' jobs held this machine. The owner confirmed the cost before
  the first launch, and before the second allowed pods of the same kind for stage 2 up to $1 in all. Look 1 cost
  $0.09 (two slow hosts given back within a minute, then 32 minutes of a good one). Look 2 cost about $0.15 (58
  minutes). Stage 2's pods so far: $0.24. `cloud/` holds the scripts; both good pods gave the same bits as this
  machine for the test sky.
- **Look 2's sizes:** 400 skies for the spreads, 1,000 for the thresholds, 300 for planting, 60 places, all 66
  kinds at each. Results: `docs/data/stage2/look2/`. Look 1's are in `look1/`.

### Two scoring choices, mine, his to overrule

1. **A pattern's size is the radius at which it has fallen to half its central value** (R for the disks, 0.71 R for
   a small ramp, 0.59 R for the bump), and each filter reports the size it is tuned to in the same currency.
2. **How clear a pattern is, is the oracle's answer to it with the mask.** Stage 1's saved numbers show the mask's
   cost to the oracle is 1 over the square root of that answer, within a few percent, from 0.1 to 1. Classes as
   before: not hidden means an answer of 0.70 or more.

### A fault of mine in look 1

I changed how a pattern is called hidden and left the old rule for which cells are searched. They do not fit: 21 to
36% of the not-hidden patterns at 45° and 60° lay where no method looked. Look 1's numbers at those radii are not
used. In look 2 a method searches a cell if a pattern of the kind its filter is tuned to, centred there, would not
be hidden from it. Everything below is look 2.

### What the look found

**1. Searching costs a factor of 2.5 to 2.9, at every size.** The mark is the matched filter for the right shape,
searched over every place and radius under one threshold. Its half-found strength, in floors, over patterns not
hidden:

| shape | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| disk | 5.7 | 5.6 | 5.7 | 5.7 | 5.8 | 5.9 | 5.8 | 5.9 | 6.3 | 6.3 | 6.1 |
| edge025 | 5.7 | 5.6 | 5.7 | 5.7 | 5.7 | 5.9 | 5.8 | 5.8 | 6.3 | 6.2 | 6.1 |
| edge1 | 5.4 | 5.4 | 5.5 | 5.4 | 5.6 | 5.7 | 5.6 | 5.7 | 6.0 | 6.0 | 5.9 |
| edge3 | 5.0 | 5.0 | 5.0 | 5.0 | 5.2 | 5.3 | 5.2 | 5.2 | 5.5 | 5.5 | 5.4 |
| ramp | 5.3 | 5.1 | 5.1 | 5.1 | 5.1 | 5.3 | 5.2 | 5.2 | 5.3 | 5.4 | 5.4 |
| bump | 5.1 | 4.9 | 4.9 | 4.9 | 4.9 | 5.0 | 5.0 | 5.0 | 5.0 | 5.2 | 5.4 |

The oracle, told the place, the shape and the size, needs 2.0 to 2.2. The mark needs 2.46 to 2.86 times that: 2.8 for the
sharp disks, 2.5 for the smooth shapes, the same from 2° to 90°.

**2. Not knowing the shape costs little.** All six matched filters together under one threshold ("M4 for any
shape") need 5.3 to 6.3 floors: 0 to 10% more than the filter for the right shape. Two filters (the 1° edge and the
ramp) stay within 20%. The two simplest methods taken together (the Mexican hat and the edge finder) stay within
16% for the sharp disk, the 1° edge and the bump, and are 8 to 35% off for the ramp and the disk blurred by 3°.

**3. Each simple method is nearly the matched filter for one family of shapes, and poor for the other.** Half-found
strength over the mark's, as the geometric mean over the eleven radii (1.00 is the mark; "never" means that at
some radius more than half of the patterns are never found):

| method or rule | disk | edge025 | edge1 | edge3 | ramp | bump |
|---|---|---|---|---|---|---|
| M0 disk average | 2.83 | 2.80 | 2.50 | 2.05 | 1.41 | 1.19 |
| M1 ring contrast | 1.80 | 1.78 | 1.62 | 1.45 | 1.11 | 1.12 |
| M2 Mexican hat | 2.68 | 2.64 | 2.34 | 1.93 | 1.08 | 1.01 |
| M3 needlet | never | never | never | never | 1.13 | 1.13 |
| M5 edge finder | 1.05 | 1.05 | 1.04 | 1.32 | 1.99 | 1.92 |
| M4 for the disk | 1.00 | 1.00 | 1.04 | 1.22 | 1.82 | 1.75 |
| M4 for the 1° edge | 1.03 | 1.02 | 1.00 | 1.11 | 1.65 | 1.59 |
| M4 for the 3° edge | 1.19 | 1.18 | 1.06 | 1.00 | 1.42 | 1.34 |
| M4 for the ramp | 3.13 | 3.09 | 2.74 | 2.32 | 1.00 | 1.06 |
| M4 for the bump | never | never | never | never | 1.11 | 1.00 |
| **M4 for any shape** (all six, one threshold) | 1.01 | 1.01 | 1.02 | 1.08 | 1.07 | 1.09 |
| M4 for the 1° edge or the ramp | 1.04 | 1.03 | 1.01 | 1.10 | 1.05 | 1.12 |
| Mexican hat or edge finder | 1.05 | 1.05 | 1.04 | 1.25 | 1.19 | 1.11 |
| agreement: ring contrast and edge finder | 1.73 | 1.71 | 1.57 | 1.48 | 1.72 | 1.66 |
| agreement: Mexican hat and edge finder | 2.57 | 2.53 | 2.25 | 1.94 | 1.59 | 1.53 |
| agreement: disk average and Mexican hat | 3.05 | 3.01 | 2.68 | 2.19 | 1.28 | 1.08 |
| agreement: three bands of M4 for the 1° edge | 1.21 | 1.19 | 1.14 | 2.24 | 4.31 | 4.95 |
| agreement: three bands of M4 for the bump | never | never | never | never | never | 1.19 |

- **The edge finder** is within 3 to 6% of the mark for the sharp disk and the 1° edge at every radius. It is the
  matched filter for a disk in all but name.
- **The Mexican hat** is within 5% of the mark for the bump at every radius, and within 15% for the ramp.
- **The ring contrast** matches the mark for disks of 2° and 3° and falls away above (3 to 4 times at 45° and 60°).
- **The plain disk average** is 1.4 to 8 times the mark on disks. On bumps of 30° and more it is level with the
  mark (0.93 to 1.01).
- **The needlet** is a slightly worse Mexican hat, and blind at 90°. I would drop it.
- **The disk and the disk blurred by 0.25° are one shape at this resolution.** Their filters give the same numbers
  to two figures. They part only in finer detail, which is stage 4's.

**4. Agreement between methods does not find more.** Each rule asks its members to reach a common threshold at the
same cell with the same sign, and that threshold is set so that 1 empty sky in 20 has any such cell.

- **Across levels of detail** (the matched filter split into three bands of equal information, all three to agree):
  11 to 18% worse than the plain matched filter for the 1° edge, 5 to 21% worse for the bump up to 60°.
- **A blob method with an edge method:** level with the mark for disks of 2° and 3°, where the two read the same
  thing anyway, and worse everywhere else, up to several times.
- **The best agreement rule against the mark, kind by kind,** is ahead by more than 3% in two places only: the 1°
  edge at 2° (6%), and bumps of 30° and more (9 to 14%, the disk average with the Mexican hat). The second is the
  threshold at work and not the agreement: see point 6.

This is what theory says and I should have said so in the plan. For a pattern of known shape in a Gaussian sky,
the matched filter's score holds everything the map has to say about whether the pattern is there. A chance
fluctuation that scores as high looks, band by band, just like a real pattern. The plan's line that the band check
"separates a pattern from a fluctuation" is wrong for the sky's own fluctuations. Agreement can still earn its
place against what these simulated skies leave out (leftover Galaxy, point sources, a wrong shape), and that
cannot be shown on them.

**5. Methods of one family agree by themselves, so their agreeing verifies nothing.** How alike two methods' scores
are at the same cell on empty skies (1 the same, 0 unrelated), by radius (90° was not measured: the needlet
searches nothing there, and only cells that all seven methods search were counted):

| pair | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° |
|---|---|---|---|---|---|---|---|---|---|---|
| edge finder and M4 for the 1° edge | 0.99 | 0.97 | 0.96 | 0.96 | 0.96 | 0.96 | 0.96 | 0.96 | 0.96 | 0.96 |
| Mexican hat and M4 for the bump | 0.98 | 0.97 | 0.94 | 0.92 | 0.90 | 0.88 | 0.88 | 0.88 | 0.88 | 0.87 |
| Mexican hat and needlet | 0.94 | 0.93 | 0.91 | 0.90 | 0.89 | 0.88 | 0.88 | 0.90 | 0.96 | 0.95 |
| ring contrast and Mexican hat | 0.90 | 0.88 | 0.88 | 0.89 | 0.90 | 0.91 | 0.92 | 0.94 | 0.92 | 0.90 |
| disk average and Mexican hat | 0.55 | 0.57 | 0.61 | 0.66 | 0.72 | 0.80 | 0.85 | 0.90 | 0.90 | 0.84 |
| Mexican hat and edge finder (a blob method and an edge method) | 0.90 | 0.74 | 0.54 | 0.45 | 0.37 | 0.31 | 0.28 | 0.23 | 0.17 | 0.12 |
| disk average and edge finder | 0.51 | 0.44 | 0.36 | 0.33 | 0.30 | 0.28 | 0.27 | 0.26 | 0.22 | 0.19 |

The edge finder and the matched filter for an edge are one method. So are the Mexican hat, the needlet, the ring
contrast and the matched filter for a bump. A blob method and an edge method read the same fluctuations at 2°
(0.90) and little-related ones from 20° up (under 0.3). There their agreeing would mean something, but a pattern
has to be several times stronger than the best single method needs before both see it (point 4).

**6. How the false-alarm allowance is spread over sizes matters for large smooth patterns, and is the owner's
choice.** The plan gives a method one threshold over every place and size. Look 2 also scored every method with a
threshold for each radius (that radius's own 1-in-20 level, all raised by one factor so that 1 empty sky in 20
still reaches any of them).

- For the edge filters it changes nothing: their threshold comes out the same at every radius (5.4 to 5.7),
  because an edge filter has as many separate places to look at 60° as at 2°.
- For the smooth-shape filters the level falls with size (the bump's from 5.7 at 2° to 3.5 at 90°), and one
  threshold makes a large pattern clear a bar set by the small ones. Shared out by radius, the matched filter for
  a bump needs 17% less strength at 30°, 27% less at 60° and 32% less at 90°, and 10% more at 2°.
- With one threshold the plain disk average beat the matched filter for a bump at 45° and 60° (by 6 to 7%). It did
  not read the sky better; its one threshold was lower (4.68 against 5.15). Shared out by radius, the matched
  filter is ahead again. So the mark is the best single test at one cell and not a bound on a search: the look's
  plan said otherwise and is corrected.

**7. What the bank of matched filters can find, in µK.** "M4 for any shape" with its thresholds shared out by
radius, half-found strength over patterns not hidden:

| shape | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| disk | 182 | 144 | 110 | 93 | 78 | 66 | 56 | 46 | 43 | 38 | 34 |
| edge025 | 185 | 146 | 111 | 94 | 79 | 67 | 56 | 47 | 43 | 39 | 35 |
| edge1 | 217 | 167 | 126 | 106 | 90 | 75 | 64 | 53 | 49 | 44 | 39 |
| edge3 | 380 | 240 | 164 | 136 | 116 | 96 | 82 | 68 | 63 | 58 | 52 |
| ramp | 293 | 236 | 194 | 176 | 165 | 158 | 153 | 149 | 154 | 169 | 237 |
| bump | 356 | 291 | 241 | 221 | 206 | 196 | 191 | 189 | 194 | 211 | 314 |

That is 2.6 to 3.1 times the oracle for the edged shapes and 1.8 to 3.0 times for the smooth ones. These are for the
low setting (multipoles up to 256), where the sharp disk keeps 6% of its information; stage 4 is where a sharp
edge would show its advantage.

### Corrections to what was said before

- **The plan, "What agreement between methods can and cannot tell us":** agreement across levels of detail does not
  separate a pattern from a chance fluctuation of the sky. It is a check against what the simulated skies leave
  out, and belongs with the checks on a real-sky candidate, not among the detection methods.
- **The look's plan, §1:** the matched filter for the right shape, searched, is not the best a search can do
  (point 6).
- **D5, "what the baseline's numbers suggest":** both points stand. The disk average is within a few percent of the
  mark for large bumps, and a factor of 1.7 to 4.3 behind it on sharp disks (8 at 60°).

### What the look hands to stage 3: a proposal

Stage 3 is the registered run on fresh seeds. I propose it registers these, with the bars set by rule from look 2
and a pilot:

1. **One method goes forward: the bank of matched filters, any shape.** Predicted: within 10% of the filter for
   the right shape for every kind.
2. **Searching costs 2.4 to 3.0 times the oracle** for the right-shape filter at every kind.
3. **The edge finder is within 8% of the mark** for the disk and the 1° edge at every radius; **the Mexican hat
   within 6%** for the bump. They stay in as independent builds that check the bank, as the plan meant M5 to.
4. **Agreement does not find more:** the three-band rule is worse than the plain matched filter for its own shape
   at every radius, and no agreement rule beats the best single method by more than a stated margin anywhere,
   with every rule's thresholds spread over sizes the same way.
5. **Dropped:** the needlet; the 0.25° edge as a separate filter at this setting.
6. Sizes as stage 1's (2,000 skies a set, 200 places), about three hours of one core. On a pod that is about
   $0.50, and a quarter-size pilot first about $0.15.

### For the owner

Stage 2 ends here, for his go or stop. Five things are his.

1. **How the false-alarm allowance is spread over sizes.** One threshold for all radii (the plan's wording), or
   shared out by radius. Shared out, the bank needs about 5% more strength for edged shapes and up to 35% less for
   large smooth ones. He is after patterns the size of the sky, so I recommend sharing it out. It has to be
   settled before stage 3 registers anything, because every comparison rests on it.
2. **Whether agreement stays a detection method.** I recommend not: one bank of filters to detect, the checks
   across independent data (four cleaned maps, half missions, frequencies, WMAP) to verify, and the comparison of
   edge and blob filters only to say what shape a found pattern has.
3. **The two scoring choices above.**
4. **Stage 3 as proposed,** and whether its runs go to a pod (about $0.65 with the pilot) or wait their turn here.
5. **Merging `stage2` into `main`.**

**Impact:** `docs/prereg/stage2-look.md`, `docs/data/stage2/look1/` and `look2/`, `cmb_analysis/methods.py`, the
searching and agreement code in `harness.py`, `cloud/`, `experiments/stage2.py`. Nothing of stage 3 is built.

**The owner's answer, 2026-11-28:** "agree on all, proceed as recommended". So, on the five points above:

1. The false-alarm allowance is **shared out by radius**.
2. **Agreement is not a detection method.** One bank of matched filters detects; independent data verifies; edge
   and blob filters are compared only to say what shape a found pattern has. Stage 3 still tests on fresh seeds
   that agreement does not find more, since the first look that showed it claims nothing.
3. **The two scoring choices stand** (a pattern's size is where it falls to half its central value; how clear it
   is, is the oracle's answer to it with the mask), and with them look 2's rule for the cells a method searches.
4. **Stage 3 as proposed,** its pilot and its run on pods at about $0.65 in all, each launch and its cost reported.
5. `stage2` is merged into `main`.

## D7 — Stage 3 preregistered, built and piloted, and two bars of my own mended before the run

**Date:** 2026-11-28  
**Why:** the owner's answer on stage 2 (D6): thresholds shared out by radius, agreement out of detection, and
stage 3 as proposed, with its pilot and its run on pods.

This entry is written before the registered run. It records what was registered and built, what the pilot showed,
and two amendments to the preregistration made after the pilot and before the run. None of it is a registered
result. The run is D8.

### What was registered

`docs/prereg/stage3.md`, committed (4b7d1ff) before any of this stage's code. Seven predictions, to be judged on
seeds 60,001 to 65,002, which nobody has looked at.

- **P1** the bank of five matched filters needs at most 1.13 times what the filter for the right shape needs (the
  mark), for all 66 kinds. *It decides whether the bank goes forward.*
- **P2** what searching costs, and what sharing the false-alarm allowance out by radius does.
- **P3** the edge finder and the Mexican hat, built apart from the bank, agree with it.
- **P4** agreement does not find more. *It decides whether agreement stays out of detection.*
- **P5** the bank against the plain disk average.
- **P6** false alarms are 1 sky in 20, and **P7** the short cut is right. *The harness's own checks.*

Every bar but two is the look's worst value moved 5% further out. The look had no number for the two parts of P4,
so I set those by argument, with a provision: if the pilot put either within two of its own uncertainties of its
bar, the bar would be looked at again before the run, in a dated note.

### What was built

- **Thresholds shared out by radius** (`harness.shared_out`), with tests.
- **`experiments/stage3.py`:** the bank, the agreement rules scored the same way as every other method, the checks
  by planting for real, and the predictions judged in code.
- **Work shared among processes without changing the answer** (`cmb_analysis/blocks.py`). The skies are worked
  through in fixed blocks of 50 and the blocks joined in order. A test holds it, and the whole of this stage's code
  run with three processes and with one gave the same 16,377 numbers and 34 arrays to the last bit.
- 83 tests.

**A fault in the provenance check, found while building and mended.** A tree holding a new file not yet committed
was read as clean, and a smoke test picked up another's saved parts because of it. `manifest.tree_state` now
counts such files. No kept number was touched by it.

### The pilot

On building seeds, at a quarter of the run's size. Pods with 8 cores were out of stock, so it ran on one with 4
(an EPYC 9575F, four processes): 14 minutes, about four cents. Every prediction's rule held at that size. The
table is in the preregistration under "After the pilot".

### Going through every prediction for luck left out of its bar

D3 and D4 each record the same mistake of mine: a bar that left out part of the luck. So before this run every
bar was set against the pilot's own uncertainty, and this time the uncertainty was measured, by drawing the
pilot's skies and places again (`experiments/stage3_bars.py`).

1. **I had first taken the pilot's uncertainty to be about 1.5% without measuring it.** By that guess only P4 (a)
   was inside the provision. Measured, it is 1.2 to 3.8%, and P4 (b) was inside it too.
2. **Amendment 1: the bar of P4 (a) is 0.95 times the mark, not 1.00.** My argument for 1.00 (the matched filter's
   score holds all there is to know) is true of one test at one cell. In a search the thresholds matter as much,
   and can put a rule a few percent ahead or behind by themselves. Stage 2 had shown it and D6 says it, and I
   still wrote the bar as if it were a bound. By the pilot's numbers the run would have missed 1.00 about one
   time in two, with nothing found.
3. **Amendment 2: P4 (b) is judged against the mark, not against the bank.** Here the fault was in what the bar
   was set against. The bank pays for covering five shapes, and P1 allows it up to 13% for that. A pair rule
   covers one family of shapes and pays nothing. So a pair rule can come out ahead of the bank without agreement
   having found anything, and in the pilot that is what the nearest ones do: 0.3 to 1.6% ahead of the bank, and
   3 to 4% *behind* the plain matched filter for the right shape. The proposal the owner agreed to in D6 had it
   right ("no agreement rule beats the best single method"); the wording against the bank was mine. As
   registered, the run would have missed it about one time in five.
4. **What the registered wording would have said is still worked out and reported** by the run, for both parts.
5. **Two bars set from the look are near the pilot's values and are left alone:** P3 (b) (the Mexican hat on the
   bump at 5°: 1.13 against 1.16) and the smooth part of P5 (the bank against the disk average on the bump at
   45°: 1.02 against 1.07). The provision does not reach them and neither decides anything by itself. If the pilot
   were all that is known, the chance that the run misses some bar with nothing wrong is about one in five, over
   half of it those two.

### What the pilot shows about agreement (nothing is claimed)

- **Three levels of detail asked to agree:** 2 to 26% worse than the plain matched filter.
- **Two methods asked to agree:** the best pair rule for a kind needs 3% to 165% more than the matched filter for
  the right shape.
- **A pair rule can beat both of its own members.** It does at 5 or 6 of the 66 kinds for the two pairs with the
  edge finder, by up to 7% (the Mexican hat with the edge finder, on the 3° edge at 10°), and there it is still
  14% behind the matched filter. So asking two imperfect methods to agree can make a slightly better method than
  either. It does not get past one filter of the right shape.

### Pods

Stage 3 so far: one pod, about $0.04 of the $0.65 agreed. The run is put at about $0.22.

### For the owner

Both amendments are mine, made under the preregistration's own provision and before the run. They are his to
overrule: the run reports P4 as registered beside P4 as amended.

**Impact:** `docs/prereg/stage3.md` with its "After the pilot" and two amendments, `experiments/stage3.py`,
`experiments/stage3_bars.py`, `cmb_analysis/blocks.py`, `harness.shared_out`, `manifest.tree_state`, the
`resampling` stream, `docs/data/stage3/pilot/`, `docs/seeds.md` (60,001 to 65,002 claimed).

## D8 — Stage 3 passes: one bank of matched filters goes forward, and agreement does not find more

**Date:** 2026-11-28  
**Why:** the registered run of stage 3 (`docs/prereg/stage3.md`, with the two amendments of D7).

### The run

- Made once, from a clean tree at a594b93, with numerical warnings as errors, on seeds 60,001 to 65,002.
- On an 8-core pod (an AMD EPYC 9575F, six processes), in 37 minutes. Before the run the pod ran this
  project's tests, the recorded-bits test among them: its bits are this project's machine's.
- **The order of events, read off the records.** The preregistration with its amendments was pushed at 16:59:47
  UTC (`git reflog show origin/stage3`). The pod was launched at 17:31:31. The run began at 17:32:56 and ended at
  18:09:57 (the pod's own record, `~/cmb-runs/s3-run-a7i8bdj96w05fd-job/`). The results were home and the pod
  gone at 18:11:42.
- **Cost.** 40 minutes at $0.28 an hour: $0.19. With the pilot's four cents, stage 3's pods cost $0.23 of the
  $0.65 agreed.
- The results were committed as they came out (928fb5f) before anything else was touched.

### The predictions

All seven hold. "Clear of the bar" is how far the run's value nearest the bar is from it, counted in the run's own
uncertainty on that value (0.5 to 1.9%; `docs/data/stage3/run1/bars.json`).

| | bar | the run | clear of the bar by | |
|---|---|---|---|---|
| **P1** the bank over the mark, 66 kinds | at most 1.13 | 0.97 to 1.07 | 10 uncertainties | **held** |
| **P2** (a) the mark over the oracle, 44 kinds with an edge | 2.31 to 3.05 | 2.43 to 2.84 | 7 | **held** |
| (b) the bank, shared out by radius over one threshold: ramp and bump at 45°, 60°, 90° | at most 0.86 | 0.67 to 0.78 | 11 | |
| (b) the same for the kinds with an edge | at most 1.13 | 0.96 to 1.07 | 9 | |
| **P3** (a) the edge finder over the mark, 33 kinds | at most 1.13 | 1.02 to 1.06 | 9 | **held** |
| (b) the Mexican hat over the mark, the bump | at most 1.16 | 1.01 to 1.10 | 7 | |
| **P4** (a) three bands over the mark, the 1° edge | at least 0.95 | 1.13 to 1.19 | 14 | **held** |
| (a) three bands over the mark, the bump up to 60° | at least 0.95 | 1.07 to 1.32 | 8 | |
| (b) the best pair rule over the mark, 66 kinds | at least 0.95 | 0.99 to 2.63 | 2.5 | |
| **P5** the bank over the disk average, kinds with an edge | at most 0.74 | 0.30 to 0.71 | 3.5 | **held** |
| the same for the ramp and the bump | at most 1.07 | 0.50 to 1.01 | 4 | |
| **P6** skies of set C reaching a threshold, of 1,000 | 29 to 71 | the bank 50; the other ten 48 to 64 | | **held** |
| **P7** checks by planting for real | all 300 | 300 | | **held** |

**P4 holds as registered too.** The run worked out what the wording before the two amendments would have said:
(a) with the bar at 1.00, the three-band rule's least is 1.07 times the mark; (b) against the bank, the best pair
rule's least is 0.99, over a bar of 0.95. So neither amendment changed a verdict. Under the amended wording
P4 (b) came nearer its bar than under the registered one (2.5 uncertainties against 3.5).

### What goes forward

1. **The bank of five matched filters is the detection method** (P1). It needs at most 7% more strength than a
   filter told the shape, and for the ramp at 45° and 60° a little less.
2. **Agreement stays out of detection** (P4). Asking three levels of detail to agree costs 7 to 32%. No pair of
   methods asked to agree does better than 0.7% ahead of the matched filter for the right shape, at one kind of
   the 66, which is inside the run's uncertainty there (1.8%).
3. **The harness's own checks hold** (P6, P7), so the numbers of this run can be relied on.

### What the bank can find

The strength at which the bank finds half of the patterns that are not hidden, in µK, at 1 false alarm in 20 empty
skies over the whole search. This is for the low setting (multipoles up to 256).

| | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sharp disk | 179 | 142 | 108 | 92 | 77 | 63 | 55 | 46 | 41 | 38 | 34 |
| disk blurred by 0.25° | 182 | 144 | 110 | 93 | 78 | 64 | 56 | 47 | 42 | 39 | 35 |
| 1° edge | 214 | 165 | 123 | 105 | 88 | 72 | 63 | 52 | 47 | 44 | 39 |
| 3° edge | 373 | 237 | 160 | 134 | 112 | 93 | 81 | 68 | 61 | 57 | 52 |
| ramp | 287 | 232 | 191 | 172 | 162 | 154 | 149 | 145 | 146 | 163 | 233 |
| bump | 350 | 286 | 238 | 217 | 203 | 193 | 187 | 182 | 183 | 199 | 300 |

In floors that is 5.2 to 6.6 for the shapes with an edge and 3.7 to 5.8 for the smooth ones. Each number is known
to about 1% (0.6 to 1.5%, worked out the way `experiments/stage3_bars.py` does it for the bars). Most of that is
the thresholds' luck; the skies alone give 0.1 to 0.2%.

### Reported, deciding nothing

- **What searching costs.** The matched filter for the right shape, searched, needs 2.4 to 2.8 times what the
  oracle needs for a shape with an edge. For the smooth shapes it falls from 2.8 times at 2° to 2.0 times (the
  ramp) and 1.75 times (the bump) at 90°, because a large smooth pattern has few places to be and its threshold
  is lower.
- **Sharing the allowance out by radius** costs the shapes with an edge up to 7% and gains the ramp and the bump
  up to a third at 45° and more, as the look said.
- **The two methods built apart from the bank agree with it.** The edge finder is 2 to 6% behind the matched
  filter for the sharp disk, the 0.25° blur and the 1° edge. The Mexican hat is 1 to 10% behind for the bump.
  Each is poor for the other family (the edge finder up to 7 times worse for smooth shapes, the Mexican hat up to
  11 times worse for sharp ones).
- **Fewer filters.** The Mexican hat and the edge finder as a bank of two stay within 9% of the bank of five for
  every shape but the 3° edge (up to 35% worse there). The matched filters for the 1° edge and the ramp as a bank
  of two stay within 6% for four shapes, and fall behind for the 3° edge (up to 12%) and the bump (up to 32%).
- **The plain disk average** needs 1.4 to 3.3 times what the bank needs for a shape with an edge. For ramps and
  bumps of 30° and more it runs from 1% ahead of the bank to 25% behind: for a large smooth pattern a plain
  average is nearly as good as anything.
- **A pair rule can beat both of its own members,** as in the pilot: at 3 or 4 kinds of the 66 for the two pairs
  with the edge finder, by up to 8% (on the 3° edge at 10° and 20°), where it is still 15 to 18% behind the
  matched filter.
- **Never found.** The bank finds every pattern that is not hidden, if it is strong enough. The plain disk average
  never finds 35% of the disks at 60°, however strong, and the three-band rules miss whole kinds.
- **What the mask costs the bank.** Over clear patterns it needs up to 4% less than over all that are not hidden,
  at radii up to 30°, and up to 10% less at 45° and 60°. No pattern of 90° is clear.
- **Places.** Every kind had 65 to 135 of the 150 places not hidden (the preregistration wanted at least 50).

### What the pilot's worries came to

- The preregistration's note put the chance of some bar being missed with nothing wrong at about one in five.
  None was. The two bars the pilot sat nearest held with room: P3 (b) at 1.10 against 1.16, and the smooth part of
  P5 at 1.01 against 1.07.
- The pilot's low value that set off amendment 1 (the three bands on the bump at 30°: 1.02 times the mark) was
  the pilot's luck. The run has 1.09 there.

### A fault in the report, mended

`experiments.stage3 report` printed the share of patterns a method never finds as if it were a percentage (0.35
shown as "0%"). It prints numbers for reading and judges nothing; no number in any entry came from that line, and
the shares above are read from the result itself. Mended after the run.

### For the owner

Stage 3 ends here, for his go or stop.

1. **Does stage 3 stand,** with the two amendments made after the pilot and before the run (D7)? Neither changed
   a verdict.
2. **Merging `stage3` into `main`.**
3. **Stage 4,** the plan's fine detail: does the sharp edge's advantage survive the mask, the blur and realistic
   skies? Everything above is for multipoles up to 256, where the sharp disk keeps 6% of its information, so
   stage 4 is where the numbers for sharp edges can fall by a large factor. I recommend taking it in two parts,
   each ending with his go or stop:
   - **4a, at Nside 512** (multipoles to about 500), on our own skies, for the shapes with an edge, with the bank
     and the edge finder only. It needs the mask's cut softened first (stage 1 found that a map cut at its mask's
     edge holds its waves cleanly only to about its Nside). A first look, then a registered run. On pods I put it
     at about $3 in all, to be confirmed with the stage's plan.
   - **4b, at full resolution and on Planck's own simulated skies.** Its cost, and how many of Planck's skies to
     fetch (all of them are 785 GB and about 14 hours of download onto the 8 TB drive), are best settled with
     4a's numbers in hand.

**Impact:** `docs/data/stage3/run1/` (the result, the places and medians, the manifest, and the bars against the
run's own uncertainty), `docs/seeds.md` (60,001 to 65,002 spent), `README.md`, `experiments/stage3.py` (the
report's printing). The strength-to-find of every pair is on the local disk
(`data/derived/working/pod/s3-run/C.npz`, 1 GB).

**The owner's answer, 2026-11-28:** "stands, merge, go for stage 4 with your recomendations". So, on the three
points above:

1. **Stage 3 stands,** with its two amendments.
2. `stage3` is merged into `main`.
3. **Stage 4 goes ahead as recommended, in two parts, each ending with his go or stop.** 4a: Nside 512, on our own
   skies, for the shapes with an edge, with the bank and the edge finder; a first look and then a registered run,
   on pods at about $3 in all, to be confirmed with him once its plan is written. 4b: full resolution and Planck's
   own simulated skies, its cost and the download settled with 4a's numbers in hand.

## D9 — Stage 4 opens: the theory predicts no jump at the edge; a finer map left uncut reads four times as far; the first look at fine detail

**Date:** 2026-11-28  
**Why:** the owner's go for stage 4 (D8), in two parts. This is 4a: fine detail on a finer map, on our own skies.

**None of this is a registered result.** The look is on building seeds. It claims nothing, and what it finds
chooses what the registered run of 4a registers (`docs/prereg/stage4a.md`).

### The theory on the edge (`docs/theory-edge.md`)

The plan asks that stage 4 open with a reading of the current theory on the edge, because the first of its risks
turns on it. Twenty-five papers were read, and the quotes the reading rests on were checked against their text.

1. **The theory predicts no jump at the edge of a collision's imprint.** Every theory paper from 2011 on has the
   temperature continuous there, with at most a change of slope, rounded over about a degree by sound waves before
   the light was released. The first search (2011) allowed a jump and found none. Later searches dropped it.
2. **The predicted pattern is this project's ramp, or something gentler,** and all there is to know about it lies
   under multipole 256. Stage 3's bank already reads all of it.
3. **So fine detail is a search for what the theory does not predict.** It is where a jump would show, if there
   were one, and a jump would then be seen much further down.
4. **No search in Planck's maps has been published,** as far as the reading could find. Two papers say why little
   would be gained for the predicted pattern: WMAP already read all the sky has to say about it.
5. **Two shapes the theory names are not among the six:** the ramp with its kink rounded, and a squared start.
   Before the freeze both should be planted, to see what the frozen bank needs to find them.

### What the floor says

Only two of the six shapes have anything to gain from finer detail: the sharp disk (a pattern 1.4 times weaker at
multipole 512, 2.1 times at 1024, 4 times at full resolution) and the disk blurred by 0.25° (1.25 times, 1.4
times, and no more after that). For the other four, stage 3's search already reads all there is.

### What was built

- **A finer working map:** Nside 512, smoothed to 20′, Planck's own next pair. Its mask's share and its noise
  were measured as stage 0 measured the base's. The real sky's map was not read.
- **Finer skies,** drawn multipole by multipole from streams of their own, so that one seed gives the same sky at
  any fineness.
- **The same map not cut:** weakened by the mask's share everywhere, with no pixel set to nothing.
- The harness and the floor read from either. `experiments/stage4.py` holds the look's two steps, the registered
  run and its judging. 97 tests, 14 of them new.

### Three things found while building, before any run

1. **A map cut at its mask's edge spills into its own fine waves; the same map not cut hardly does.** What the
   masked map holds, over what a whole map would hold (20 building skies):

   | multipoles | 288–352 | 352–416 | 416–480 | 480–512 | 512–640 | 640–768 | 768–1024 |
   |---|---|---|---|---|---|---|---|
   | cut | 1.06 | 1.18 | 1.23 | 1.21 | 1.29 | 1.75 | 3.58 |
   | not cut | 1.02 | 1.06 | 1.05 | 1.04 | 1.04 | 1.08 | 1.09 |

   The cut is made after the map is smoothed, so what it spills is not smoothed while the sky's own fine waves
   are. The mask's share is smoothed along with the map. This changed the look, which had the uncut map only as a
   fallback: the look's plan records the change, made before any run, and the rule that would pick the setting.
2. **The library that gave a filter's output at a point fails from multipole 646 on.** The small test of step 1
   showed it: the oracle read nothing finite at 768 and 1024, and nothing stopped. It is replaced by a stable
   recurrence, checked against the old values up to multipole 200, against an exact identity up to 1100, and
   against whole maps at 1024. Every phase now stops on a value that is not finite. *From this commit on the
   oracle's numbers agree with the recorded ones to rounding, and not to the bit.*
3. **A cell's spread, measured on few skies, raises the thresholds.** Every score is divided by the spread of
   that filter's output at that cell, measured on set A. With N skies it is known to one part in the root of 2N,
   differently from cell to cell, and the cells whose spread came out too small pass a threshold more often. The
   threshold that holds 1 empty sky in 20 therefore sits higher than it would with the spreads known exactly.
   Worked out for a threshold of 6: by 2.0% with 400 skies (this look's, and stage 2's), 0.8% with 1,000, 0.4%
   with 2,000 (stage 3's run). So a look's strengths read a point or two higher than a run's for this reason
   alone. Ratios between two methods of one run are hardly touched. **The frozen search should measure its
   spreads on many more skies than any run so far.**

### The owner on the cost (2026-11-28, by question, with the theory reading put to him first)

"Go ahead, up to $3": the look, then the registered run, every launch and its cost reported. I stop and ask after
the look only if reading fine detail costs the predicted shapes more than a few percent.

### Step 1 of the look: how the map is masked, and how far up it is read

The oracle alone, on the cut map and the uncut one, at four tops (400 skies, 60 places). Its one-sigma strength
with the mask, in floors, over clear patterns: the least and the most over the kinds that could be judged.

| | to 256 | to 512 | to 768 | to 1024 |
|---|---|---|---|---|
| cut | 0.99 to 1.01 | 0.99 to 1.04 | 0.99 to 1.07 | 0.99 to 2.01 |
| not cut | 0.98 to 1.02 | 0.98 to 1.02 | 0.98 to 1.02 | 0.98 to 1.03 |

**By the rule written beforehand, the fine setting is the map not cut, read to multipole 1024 and scored on Nside
512.** That is an octave further than the look set out to read.

### Step 2 of the look: what fine detail gains, and what it costs

400, 1,000 and 300 skies, 60 places, all 66 kinds, at the setting step 1 picked. Only the filters for the sharp
disk and for the 0.25° blur (and the edge finder) read to 1024; the other four read to 256, where they already
have all there is.

1. **The oracle gets what the floor promises.** Reading to 1024 in place of 256, it needs 0.47 to 0.50 of the
   strength for the sharp disk (the floor: 0.46 to 0.48) and 0.71 to 0.73 for the 0.25° blur (0.70 to 0.72).
2. **Searching costs more at fine detail.** A filter that reads finer detail has more places to be wrong in. The
   matched filter for the right shape, searched, needs 3.2 to 3.3 times the oracle for the sharp disk at 1024,
   against 2.8 at 256.
3. **The bank of six** (two fine filters and four low ones under shared thresholds) **finds sharp disks at 0.56
   to 0.58 of the strength stage 3's bank needs, and the 0.25° blur at 0.79 to 0.82.** In µK, where half are
   found:

   | | 2° | 5° | 10° | 20° | 30° | 60° | 90° |
   |---|---|---|---|---|---|---|---|
   | sharp disk, the bank of six | 100 | 63 | 45 | 32 | 28 | 22 | 20 |
   | sharp disk, stage 3's bank read from this map | 179 | 108 | 77 | 56 | 48 | 38 | 34 |
   | 0.25° blur, the bank of six | 144 | 90 | 63 | 46 | 39 | 31 | 28 |

4. **It costs the other four shapes nothing that can be measured.** For the 1° edge, the 3° edge, the ramp and
   the bump the bank of six needs 0.996 to 1.001 of what the bank of five needs, each known to 0.4%. The fine
   filters' false alarms hardly overlap the low ones', and the factor the bank's thresholds are raised by did not
   grow (1.176 against 1.180). *So the condition on which I was to stop and ask did not arise.*
5. **The 0.25° blur needs a filter of its own at this fineness.** With it the bank needs 0.88 to 0.91 of what it
   needs without. At multipole 256 the disk's filter did for both.
6. **The edge finder no longer checks the bank at fine detail.** Its rings take the sky as they find it; the
   matched filter weighs each multipole by how little of the sky's own there is in it, and at fine detail that
   matters. The edge finder needs 1.6 times the matched filter's strength for the sharp disk at 1024 and 1.2 to
   1.3 times for the blur. At 256 it is within 1 to 7%, as in stage 3. **So at fine detail the bank's gain rests
   on the sky's fine strengths being what the model says,** and nothing built apart confirms it. That is 4b's
   business: skies that are not ours.
7. **The harness's own checks pass:** 80 of 80 checks by planting for real, and 10 to 22 skies of 300 reaching a
   threshold where 15 are expected.
8. **Read from the uncut finer map, stage 3's bank does what it did.** Over clear patterns the look's bank of
   five at 256 needs 1.00 to 1.03 of what stage 3's registered bank needed, in floors, of which about a point is
   the look's smaller set A.

### The grid: a rule of the look that came due

The look's plan said that if the best pixel of the grid kept over two points less of the oracle's answer at the
fine reading than at the low one, a grid twice as fine would be tried. For the sharp disk it keeps 93% against
97%. The trial was made small and on this machine (`experiments/stage4_grid.py`: 40 places, 120 building skies),
with its criterion set first: the finer grid is taken if it lowers the strength a pattern needs by more than 5%.

- On Nside 1024 the best pixel keeps 99% of the answer, against 93 to 95% on Nside 512.
- A finer grid also catches more of every chance peak of an empty sky: the highest score rises by 3 to 4%.
- Net, a pattern needs 0.98 to 1.00 of the strength on the finer grid (the median 0.985). **Not taken.** A point
  and a half does not repay four times the memory and twice the time.

### Pods

Stage 4a so far: step 1, 42 minutes on an 8-core pod, $0.21; step 2, 79 minutes on an 8-core pod with 32 GB,
$0.51 (a 16-core one was asked for first and none was in stock; nothing was created). Together $0.72 of the $3.

### What is registered next

`docs/prereg/stage4a.md`: the fine setting, the bank of six's gain and its price, the uncut finer map as the one
map for every filter, and the harness's checks, on seeds 70,001 to 73,502.

**Impact:** `docs/theory-edge.md`, `docs/prereg/stage4a-look.md`, `docs/prereg/stage4a.md`,
`docs/data/stage4/` (`setting1`, `look1`, `grid_trial.json`), `experiments/stage4.py`, `stage4_bars.py`,
`stage4_grid.py`, the finer map in `cmb_analysis/` (`working`, `inputs`, `skies`, `floor`, `harness`, `points`),
`docs/seeds.md` (70,001 to 73,502 claimed).

## D10 — Stage 4a passes: the bank goes forward as six filters, two of them reading fine detail, on one finer map left uncut

**Date:** 2026-11-29  
**Why:** the registered run of stage 4a (`docs/prereg/stage4a.md`).

### The run

- Made once, from a clean tree at f56e6a3, with numerical warnings as errors, on seeds 70,001 to 73,502.
- On a 16-core pod (an AMD EPYC 9575F, twelve processes), in 105 minutes. Before the run the pod ran this
  project's tests, the recorded-bits test among them.
- **The order of events, read off the records.** The preregistration was pushed at 22:35:22 UTC on 2026-11-28
  (`git reflog show origin/stage4`). The pod was launched at 22:35:37. The run began at 22:37:36 and ended at
  00:22:50 on 2026-11-29 (the pod's own record, `~/cmb-runs/s4-run-dss9slgdnoxa1o-job/`). The results were home
  and the pod gone at 00:24:03.
- **Cost.** 108 minutes at $0.56 an hour: $1.01. With the look's two steps, stage 4a's pods cost $1.73 of the $3
  agreed.
- The results were committed as they came out (4fb6688) before anything else was touched. The predictions were
  then judged from the result alone, by code committed before the run (`python -m experiments.stage4 judge run1`,
  `docs/data/stage4/run1/predictions.json`).

### The predictions

All seven hold. "Clear of the bar" is how far the run's value nearest the bar is from it, counted in the run's own
uncertainty on that value (`docs/data/stage4/run1/bars.json`: 0.2 to 1.0% for these ratios).

| | bar | the run | clear of the bar by | |
|---|---|---|---|---|
| **P1** the oracle at the fine reading over clear patterns, in 1.96 floors; 49 kinds | at most 1.10 | 1.00 to 1.03 | | **held** |
| **P2** the bank of six over the bank of five at low: the sharp disk | at most 0.62 | 0.55 to 0.58 | 8 uncertainties | **held** |
| the same for the disk blurred by 0.25° | at most 0.86 | 0.78 to 0.82 | 7 | |
| **P3** the same for the other four shapes, 44 kinds | at most 1.03 | 1.000 to 1.004 | 11 | **held** |
| **P4** the bank of five at low over stage 3's registered bank, clear patterns, each shape's median | 0.95 to 1.05 | 0.99 to 1.00 | | **held** |
| **P5** the bank of six over the mark, 66 kinds | at most 1.15 | 0.98 to 1.08 | 11 | **held** |
| **P6** skies of set C reaching a threshold, of 500 | 11 to 39 | the bank of six 26; the other nine 20 to 34 | | **held** |
| **P7** checks by planting for real | all 200 | 200 | | **held** |

### What goes forward

1. **The fine setting stands** (P1): the finer map (Nside 512, smoothed to 20′), not cut, read to multipole 1024.
2. **The bank goes forward as six filters** (P2, P3). The filters for the sharp disk and for the 0.25° blur read
   to multipole 1024 and score on Nside 512. Those for the 1° edge, the 3° edge, the ramp and the bump read to 256
   and score on Nside 128, as in stage 3. Thresholds are shared out by radius, one factor for the whole bank.
3. **One map serves every filter** (P4): read from the finer map left uncut, stage 3's bank does what it did on
   stage 3's map.
4. **The harness's own checks hold** (P6, P7).

### What the bank of six can find

The strength at which it finds half of the patterns that are not hidden, in µK, at 1 false alarm in 20 empty
skies over the whole search. Each number is known to about 1%.

| | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sharp disk | 98 | 80 | 62 | 52 | 43 | 36 | 31 | 27 | 24 | 22 | 19 |
| disk blurred by 0.25° | 142 | 115 | 88 | 74 | 62 | 51 | 45 | 39 | 34 | 31 | 28 |
| 1° edge | 215 | 165 | 124 | 104 | 86 | 71 | 63 | 53 | 47 | 43 | 38 |
| 3° edge | 375 | 238 | 162 | 133 | 111 | 90 | 80 | 69 | 61 | 57 | 50 |
| ramp | 285 | 234 | 193 | 174 | 161 | 150 | 146 | 144 | 149 | 167 | 232 |
| bump | 347 | 288 | 238 | 217 | 202 | 189 | 184 | 181 | 184 | 202 | 306 |

Stage 3's bank needed 179, 108, 77, 46 and 34 µK for the sharp disk at 2°, 5°, 10°, 30° and 90°. The last four
rows are stage 3's to within a few percent, which is the two runs' own luck: for the shapes the theory predicts,
nothing has changed.

### Reported, deciding nothing

- **The oracle gets what the floor promises.** Reading to 1024 in place of 256 it needs 0.48 to 0.50 of the
  strength for the sharp disk (the floor: 0.46 to 0.48) and 0.71 to 0.73 for the 0.25° blur (0.70 to 0.72).
- **Searching costs more at fine detail.** The matched filter for the right shape, searched, needs 3.2 times the
  oracle for the sharp disk at 1024 and 3.0 to 3.1 times for the blur, against 2.7 to 2.9 at 256. A search told
  the shape gains 0.54 to 0.57 for the disk and 0.77 to 0.80 for the blur.
- **The 0.25° blur needs its own filter at this fineness.** With it the bank needs 0.89 to 0.91 of what it needs
  without.
- **Not knowing the shape** costs the bank 8% for the two sharp shapes, and from 2% less to 6% more for the others.
- **The edge finder does not check the bank at fine detail.** It needs 1.6 times the matched filter's strength for
  the sharp disk at 1024 and 1.2 times for the blur. At 256 it is within 3 to 8%, as in stage 3.
- **The grid.** The best pixel keeps 93 to 94% of the oracle's answer for the sharp disk at the fine reading, 98%
  for the blur, and 96 to 97% for the disk at the low one.
- **The factor the bank's thresholds are raised by** is the same for six filters as for five (1.167). The fine
  filters' thresholds are higher than a low filter's (6.6 against 5.9 for the disk), which is the cost of
  searching more places, and they pay it themselves.
- **Places.** Every kind had 86 to 139 of the 150 places not hidden. Clear places were enough to judge P1 up to
  30°.

### The look against the run

The look's numbers and the run's agree. The gain for the sharp disk: 0.56 to 0.58 in the look, 0.55 to 0.58 in the
run. The price for the other four shapes: 0.996 to 1.001, and 1.000 to 1.004. The control against stage 3's bank
(each shape's median): 1.01 to 1.02 in the look and 0.99 to 1.00 in the run. That difference of a point or two is
what the look's smaller set A was reckoned to make (D9).

### What this does not show

- **The gain rests on the sky's fine strengths being what the model says.** At fine detail the matched filter
  weighs each multipole by how little of the sky's own there is in it, and nothing built apart confirms the
  result there. Our finer skies have not been compared with the real sky at this fineness, nor with skies masked
  at full resolution and then smoothed, as the real sky is.
- **The theory predicts no jump** (D9). This is reach for what it does not predict. For the pattern it does
  predict, the numbers are stage 3's.

### For the owner

Stage 4a ends here, for his go or stop.

1. **Does stage 4a stand?**
2. **Merging `stage4` into `main`.**
3. **Stage 4b.** The plan had it as full resolution and Planck's own simulated skies. With the theory reading and
   this result in hand I recommend it differently.
   - **Not full resolution.** It would help one shape only, the perfectly sharp disk (perhaps another factor of
     1.5 to 2 in strength, for some thirty times the computing), and the theory does not predict a jump at all.
     The 0.25° blur already has all there is at 1024.
   - **Realistic skies at this setting,** which is what stands between this bank and the freeze:
     - *Planck's own simulated skies,* 300 of them (600 files, 362 GB to fetch, about 7 hours of his connection;
       each is brought to the finer map on arrival and need not be kept). They are masked at full resolution and
       then smoothed, as the real sky will be, so they also test the short way our skies are masked. Thresholds
       come from our skies; false alarms and found strengths are measured on theirs.
     - *Our finer skies against the real sky,* a registered likeness check as in stage 0, on the finer map. It
       reads the real sky's statistics at this fineness and nothing else. The plan's first rule names stage 0's
       check, so this needs his word.
     - *The two shapes the theory names that are not among the six* (the ramp with its kink rounded, and the
       squared start), planted, to see what the bank needs to find them.
   - Nearly all of it can run on this machine. Any pod is asked for first.
4. **Stage 5, the learned detector.** The plan builds it only if a gap shows between the best method and the
   ceiling. The bank is within 8% of a filter told the shape, and what separates that filter from the oracle is
   the cost of searching, which no detector escapes. I recommend leaving it out.

**Impact:** `docs/data/stage4/run1/` (the result, the places and medians, the manifest, the predictions judged,
and the ratios against the run's own uncertainty), `docs/seeds.md` (70,001 to 73,502 spent), `README.md`. The
strength-to-find of every pair is on the local disk (`data/derived/working/pod/s4-run/C.npz`, 0.3 GB).

**The owner's answer, 2026-11-29:** "4a stands, Merge, go on 4b". So:

1. **Stage 4a stands.**
2. `stage4` is merged into `main`.
3. **Stage 4b goes ahead as recommended above:** realistic skies at this setting, not full resolution. That
   includes the two parts that needed his word: fetching 300 of Planck's simulated skies (600 files, about 362 GB),
   and a likeness check of our finer skies against the real sky on the finer map. Any pod is still asked for first.

He did not answer point 4 (stage 5); it stays open and does not hold up 4b.

## D11 — Stage 4b, the first look: Planck's skies behave like ours for the bank; how the mask gets in matters for the likeness check and not for the bank

**Date:** 2026-11-29  
**Why:** the owner's go for 4b (D10). The look's plan: `docs/prereg/stage4b-look.md`.

**None of this is a registered result.** The look is on building seeds and Planck's realizations 0 to 59. It claims
nothing, and what it finds chooses what the registered run of 4b registers.

### What was done

- **Planck's simulated skies.** All 600 files of realizations 0 to 299 (texture and noise) were fetched to the 8 TB
  drive in 2 h 47 min, none failed, each checked for its exact size and kept with its SHA-256
  (`/media/michael/expansion/cmb-collisions-sims/raw/SOURCES.tsv`), and brought down to the finer map exactly as
  the real sky will be (`data/derived/working/planck/`, on the local disk).
- **Built:** the theory's two shapes, kept apart from the six (`ramp1`, the ramp through a 1° blur; `ramp2`, the
  ramp squared); skies and patterns made at full resolution and brought down the long way; the noise measured to
  multipole 4096; the look itself (`experiments/stage4b.py`); a tool that measures its own uncertainty
  (`experiments/stage4b_bars.py`). 105 tests.
- **On a pod, not here.** The look began on this machine and could not get a core: other sessions' jobs were
  running, and the processor reached 97 °C within seconds whenever it started (its first phase took 18 minutes
  instead of 4). The owner agreed to a pod (about $1.10, at most $2.20). The 16-core pod asked for was out of stock
  twice (nothing created); it ran on an 8-core one with 32 GB, five processes, in 160 minutes. **Cost: $1.01.**
  The pod fetched its own 120 files from ESA, so the owner's connection was not used, and its copy of the mask had
  the same checksum as ours.
- **The calibration came out bit for bit as stage 4a's look's:** two skies' highest scores, the bank's thresholds,
  and two skies' strengths-to-find for all 3,960 patterns. So 4a's look's numbers were used again where the plan
  said, and checked.

### What it found

**1. Planck's skies behave like ours for the bank.** The bank's half-found strength in Planck's skies over ours,
for all 88 kinds: **0.987 to 1.008**, each known to 0.6 to 1.6%. The oracle's: 0.97 to 1.03, as noisy as 60 skies
make it. False alarms: 5 of Planck's 60 skies reach the bank's thresholds (3 are expected; within luck), against 14
of our 300; the median of how far a Planck sky's highest score comes to the thresholds is 1.3% above ours, give or
take 1.1%.

**2. How the mask gets in does not change what the bank finds.** The same 100 skies made both ways: the bank's
half-found strength, long way over short way, **0.999 to 1.003** for all 88 kinds, each known to 0.3% or better;
how far each sky's highest score comes to the thresholds, sky by sky, median 0.9998.

**3. It does change the finest filter's spread, and Planck's skies show exactly the same.** Long way over short
way, the spread of the fine disk filter: 0.984 to 0.989 in the clear and 0.959 to 0.980 near the mask's edge; the
0.25° blur's fine filter 0.994 to 0.998; every other filter 1.000 to 1.003. Planck's over ours: 0.985 to 0.989, and
0.959 to 0.980. D9 had guessed that the short way spills a little extra strength into the finest waves near the
mask's edge, and so errs on the careful side. **It does:** with the short way's calibration, the sharp disk's fine
filter is a little too cautious there, and nothing else is touched.

**4. The likeness check sees it strongly.** Rehearsed against 2,000 of our skies made the short way:

| stand-ins | pass | the two top bands, over our median |
|---|---|---|
| 100 of our skies made the short way | 99 | 1.000, 1.000 |
| the same seeds as the long-way skies, made the short way | 100 of 100 | 1.000, 1.000 |
| 100 made 5% too strong | 0 | 1.05, 1.05 |
| 100 made without the finer grid's pixel factor | 0 | 1.16, 1.28 |
| **60 of Planck's skies** | **0** | **0.976, 0.938** |
| **100 of our skies made the long way** | **0** | **0.978, 0.941** |

The check does not cry wolf and has teeth. But skies made the long way, Planck's and ours alike, have 2% and 6%
less strength in the bands 600–799 and 800–1023 than skies made the short way, and every one of them fails. The
real sky is made the long way. **So the registered check must compare the real sky with skies made the long way.**

Planck's skies and our long-way skies agree with each other in all of this (0.976 against 0.978, 0.938 against
0.941). Lensing, the uneven noise and SMICA's own processing add nothing the check can see at this fineness.

**5. Patterns made the long way** are the same as made the short way, by the median (the oracle 1.000, the bank's
best push 1.000). Single patterns at the mask's edge differ by up to 5% (the oracle) and 8% (the bank's best push)
either way.

**6. The theory's two shapes.** The bank's half-found strength over their own matched filter's: the rounded ramp
**0.979 to 1.045**; the squared start **1.025 to 1.076**. So the bank needs at most 8% more than a filter told either
shape; their own filters need 1.9 to 2.9 times the oracle. In µK the rounded ramp needs what the ramp needs (149 to
331), and the squared start 171 to 357, between the ramp and the bump.

**7. On arrival.** The simulated texture's strength over the model with SMICA's blur: 0.98 to 1.02 in every band
above multipole 30, for all ten realizations checked (the band 2–30 varies with its few waves, as the real sky's
does). Their noise under the common mask over ours: 0.96 to 0.99 from multipole 100 up, and above ours at the
largest scales, where noise is a part in ten thousand of the sky. Their noise maps' spread over the pixels the mask
keeps: 3% above our noise skies'.

### What the look hands on

1. **Our skies, made the short way, calibrate the bank for skies like Planck's,** to about 1% in what it finds.
2. **The short way can stand for the bank.** It makes the fine disk filter a little cautious near the mask's edge,
   and changes nothing the bank finds. At the freeze the thresholds could be set on skies made the long way, which
   is exact and costs about 11 seconds more a sky; that is for stage 6.
3. **The likeness check on the finer map needs skies made the long way.** The registered run makes its table and
   its stand-ins that way.
4. **No filter needs adding for the theory's shapes.**
5. The registered run's bars, from the look's numbers and its measured uncertainty by 4a's rule:
   `docs/prereg/stage4b.md`.

**Impact:** `docs/theory-edge.md` (D9), `docs/prereg/stage4b-look.md` with its change before the run,
`docs/data/stage4b/look1/` (with `bars.json`), `experiments/stage4b.py`, `stage4b_bars.py`, `scripts/fetch_sims.sh`,
`cloud/s4b_job.sh`, the full-resolution route in `cmb_analysis/`, `docs/seeds.md` (Planck's realizations 0 to 59
spent).


## D12 — Stage 4b passes: our skies calibrate the bank for realistic skies, and the real sky is like ours at the finer map

**Date:** 2026-11-30  
**Why:** the registered run of stage 4b (`docs/prereg/stage4b.md`).

### The run

- Made once, from a clean tree at 79cbcc5, with numerical warnings as errors, on seeds 74,001 to 78,100 and
  Planck's realizations 60 to 299, none of them looked at, with the calibration of stage 4a's registered run.
- **Two earlier starts gave no result**, and the preregistration's dated notes say why. The first (2026-11-29,
  18:02 UTC, 32 GB) lost four processes for lack of memory, and its pool waited for them. The second (23:35, 64 GB)
  filled its 80 GB disk with Planck's files while its small test ran, so the run never began. Neither read out
  anything. The mends are in 7d8b4ac and 79cbcc5.
- On an 8-core pod with 64 GB (an AMD EPYC 9575F, seven processes). Before the run the pod ran this project's
  tests, the recorded-bits test among them. At most 27 GB of the memory and 38 GB of the disk were in use; no
  process was killed.
- **The order of events, read off the records.** The preregistration was pushed at 17:24 UTC on 2026-11-29
  (d987767), its note on where the small test is made at 17:59 (230601b), the note on the first start at 23:32
  (7d8b4ac), the note on the second at 01:26 on 2026-11-30 (79cbcc5). The third start's pod was launched at 08:41.
  The small test of the run's new parts ran on it from 08:46 to 09:12 and passed. The run began at 09:12:34 and
  ended at 14:30:53 (the pod's own record, `~/cmb-runs/s4b-run-rzpgjjle5fpa03-job/`). The results were home at
  14:42, and the pod then deleted itself.
- **What came in.** The real sky's five files, fetched on the pod, had exactly the sizes and SHA-256 of ours
  (`data/SOURCES.tsv`). All 488 of Planck's files the pod used (realizations 0 to 3 for the small test, 60 to 299
  for the run) had exactly those of the copies fetched on this machine for the look
  (`docs/data/stage4b/run1/planck-sources.tsv`).
- **Cost.** This start: about 362 minutes at $0.52 an hour, $3.14 (about $2.90 was estimated; the cap was $4.16).
  With the two starts before it ($2.00 and $0.83) the run cost $5.97, and with the look's pod ($1.01) stage 4b's
  pods cost $6.98.
- The results were committed as they came out (62b2e3e) before anything else was touched. The predictions were
  then judged from the result alone, by code committed before the run (`python -m experiments.stage4b judge
  run1`, cfa0c57).

### The predictions

All seven hold. "Clear of the bar" is how far the run's value nearest the bar is from it, counted in the run's own
uncertainty on that value (`docs/data/stage4b/run1/bars.json`, by the look's tool: at most 1.4% for these ratios).

| | bar | the run | clear of the bar by | |
|---|---|---|---|---|
| **P1** Planck's skies over ours, the bank's half-found strength, 88 kinds | 0.93 to 1.06 | 0.995 to 1.006 | 8 uncertainties | **held** |
| **P2** Planck's skies reaching the bank's thresholds, of 240 | 3 to 21 | 15 (12 expected) | | **held** |
| **P3** our skies made the long way over the same made the short way, 88 kinds | 0.94 to 1.06 | 1.000 to 1.003 | 41 | **held** |
| **P4** the bank over the theory's shapes' own matched filters, 22 kinds | at most 1.14 | 0.972 to 1.069 | 8 | **held** |
| **P5 (a)** the real sky against 2,000 of our skies made the long way: statistics outside, beyond all | at most 1, none | none, none | | **held** |
| the noise, real over ours | 0.85 to 1.15 | 0.978 | | |
| **P5 (b)** long-way stand-ins drawn from the model that pass, of 300 | at least 96% | 298 (99.3%) | | **held** |
| **P5 (c)** stand-ins made 5% too strong that fail, of 300 | at least 95% | 300 | | **held** |
| stand-ins brought down without the finer grid's pixel factor that fail, of 300 | at least 95% | 300 | | |
| **P6** our planting skies reaching the bank's thresholds, of 300 | 5 to 25 | 14 (15 expected) | | **held** |
| **P7** checks by planting for real, 100 in Planck's skies and 100 in ours | all 200 | 200 | | **held** |

### What goes forward

1. **Our skies calibrate the bank for realistic skies** (P1, P2). In Planck's own simulated skies, which went
   through Planck's processing, the bank finds what it finds in ours, to within 0.6%, at the false-alarm rate it
   was set for.
2. **The short way of masking our skies can stand for the bank** (P3): masked at full resolution and then
   smoothed, as the real sky is, the same skies give the bank the same answer to 0.3%.
3. **No filter is added for the theory's shapes** (P4): the bank needs at most 7% more than a filter told the
   rounded ramp or the squared start.
4. **The real sky is like our skies at the finer map** (P5), as far as the check can see: it fails every sky made
   5% too strong, and passes 99% of skies drawn from the model.
5. **The harness's own checks hold** (P6, P7).

### What the bank of six can find

The strength at which it finds half of the patterns that are not hidden, in µK, in our skies, at 1 false alarm in
20 empty skies over the whole search. Each number is known to about 1%.

| | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sharp disk | 99 | 80 | 62 | 51 | 43 | 36 | 31 | 27 | 24 | 22 | 19 |
| disk blurred by 0.25° | 144 | 115 | 88 | 74 | 62 | 52 | 45 | 38 | 34 | 31 | 27 |
| 1° edge | 215 | 167 | 124 | 102 | 86 | 71 | 62 | 53 | 47 | 43 | 38 |
| 3° edge | 377 | 240 | 161 | 132 | 109 | 90 | 80 | 68 | 61 | 56 | 50 |
| ramp | 285 | 235 | 194 | 173 | 159 | 149 | 145 | 144 | 147 | 165 | 232 |
| bump | 348 | 288 | 240 | 218 | 201 | 187 | 182 | 179 | 182 | 200 | 304 |
| rounded ramp (theory) | 331 | 253 | 201 | 177 | 161 | 150 | 146 | 144 | 147 | 165 | 232 |
| squared start (theory) | 356 | 279 | 227 | 204 | 185 | 172 | 165 | 163 | 162 | 168 | 206 |

The six shapes' rows are stage 4a's (D10) to within 2 µK: the same bank, new seeds. The pattern the theory
predicts, the rounded ramp, needs what the ramp needs from 10° up (to within 2 µK), and more below it (331 against
285 at 2°), where a 1° rounding is a large part of the pattern.

### The real sky at the finer map

Its eight statistics among those of 2,000 of our skies made the long way. A statistic is outside if fewer than 3
of our skies lie beyond it on either side; none is.

| statistic | the real sky over our median | our skies below it, of 2,000 |
|---|---|---|
| strength, multipoles 250–399 | 0.996 | 496 |
| 400–599 | 1.003 | 1,508 |
| 600–799 | 0.996 | 296 |
| 800–1023 | 0.998 | 584 |
| spread of the pixels | 0.968 | 50 |
| skewness | −0.0066 (ours −0.0005) | 786 |
| kurtosis | −0.017 (ours −0.004) | 550 |
| the edge statistic (spread near the mask's edge over spread in the clear) | 1.029 | 1,971 |

The noise, the real half-mission half-difference deep inside its mask over our noise-only skies: 0.978.

### Reported, deciding nothing

- **The two statistics furthest out are one thing seen twice.** The edge statistic divides the spread near the mask's
  edge by the spread in the clear, and the real sky's spread near the edge comes to about ours (0.968 × 1.029 ≈
  0.996). What sits low is the spread of the pixels, which the clear sky makes: 3% under our median, with 50 of our
  2,000 skies lower. How much the spread varies from sky to sky is set mostly by the largest scales, which have few
  waves each. Planck's own isotropy papers report the sky's variance on large scales as low against the model, and
  this is that side. The check passes as registered; this is something to state before stage 7, not a finding.
- **Planck's skies in the long-way table:** 232 of 240 pass. The top band is 0.4% weaker in theirs than in our
  long-way skies (on arrival their noise there is 3 to 4% under ours), which puts 11 of them outside in that band.
  Our skies made the short way (the paired seeds): 0 of 200 pass, 2% and 6% strong in the two top bands, as the
  look found. The same seeds made the long way: 197 of 200.
- **False alarms by set:** our planting skies 14 of 300 (4.7%), Planck's 15 of 240 (6.2%), our skies made the long
  way 13 of 200, made the short way 14 of 200. How far a Planck sky's highest score comes to the thresholds: the
  median 0.997 of ours, give or take 0.005 (the look had 1.013, give or take 0.011).
- **The fine disk filter's spread** in Planck's skies over ours: 0.986 to 0.988 in the clear and 0.958 to 0.980 near
  the mask's edge; in our long-way skies the same. It is the long way of masking, as the look found, and the bank
  does not feel it (P1, P3).
- **The theory's shapes:** their own filters need 1.9 to 2.9 times the oracle, the bank 1.9 to 3.1.
- **The noise:** the real sky's is 2% under ours (0.978); Planck's simulated noise is 2% over ours (1.024).
- **On arrival** (realizations 60 to 69): the texture over the model with SMICA's blur 0.98 to 1.02 in every band
  above multipole 30; their noise under the common mask over ours 0.96 to 1.00 from multipole 100 up and above ours
  at the largest scales, as in the look.
- **Time.** 319 minutes; the likeness table and its stand-ins took 151 of them (2,900 skies made the long way, about
  22 seconds each on one of the pod's processes).

### The result's labels

`result.json` was written by the code the look used too, and two of its fields were never made to follow the run:
`registered` reads false, and `what` reads "the first look of stage 4b … it claims nothing". Its calibration
entries are named for "4a's look", though the run used 4a's registered run, as its settings (`calibration: run1`)
and its log ("two of the calibration's (run1) skies worked out again give the same bits") show. `judge` copies
`registered` from the result, so `predictions.json` says false too. These are labels, not measurements, and are
left as they came out. The run is the registered run of `docs/prereg/stage4b.md`.

### What this does not show

- **The likeness check sees eight statistics,** at about 5% in strength. It says nothing about a single place on
  the sky.
- **Planck's simulated skies are as realistic as Planck's model** of the sky and the instrument: lensing, uneven
  noise, SMICA's processing, its foregrounds. What that model leaves out (the plan's risk: faint point sources and
  leftover Galaxy) this cannot test. The checks across maps and frequencies, for anything stage 7 finds, are for
  that.
- **The bank has not been put on the real sky.** Only the real sky's eight statistics and its noise were read.

### For the owner

Stage 4b ends here, for his go or stop.

1. **Does stage 4b stand?**
2. **Merging `stage4b` into `main`.**
3. **Stage 5, the learned detector** (open since D10). Nothing here changes my recommendation to leave it out.
4. **Stage 6, the freeze,** is next by the plan. I recommend:
   - writing down the bank of six, its eleven sizes and shapes, and the checks that go to stage 7;
   - setting the thresholds, and measuring the false-alarm rate and the found-rates, on fresh skies made the long
     way, the real sky's way. The short way makes the fine disk filter a little cautious near the mask's edge (D11,
     and again here). Planck's realizations are used up (their noise stops at 299), so these skies are ours. It
     needs a pod, a few dollars, priced in its plan;
   - stating, before stage 7, what is known about the real sky, so that it is not mistaken for a finding: the Cold
     Spot, which the plan names, and the low spread this run saw.

**Impact:** `docs/data/stage4b/run1/` (the result, the places, the manifest, the predictions judged, `bars.json`,
`planck-sources.tsv`), `docs/prereg/stage4b.md` (dated notes on the three starts), `docs/seeds.md` (74,001 to 78,100
and Planck's realizations 60 to 299 spent), `README.md`, the pod job's mends (`cloud/`, `scripts/fetch_sims.sh`,
`cmb_analysis/blocks.py`). The strength-to-find of every pair is on the local disk
(`data/derived/working/pod/s4b-run/`, 2 GB).

**The owner's answer, 2026-11-30:** "4b stands, merge, go for stage 6 with your recommendations". So:

1. **Stage 4b stands.**
2. `stage4b` is merged into `main`.
3. **Stage 5, the learned detector, is left out,** as recommended (D10, and above).
4. **Stage 6, the freeze, goes ahead as recommended above:** the bank of six, its sizes and shapes, and the checks
   that go to stage 7 written down; the thresholds, the false-alarm rate and the found-rates set on fresh skies of
   ours made the long way; what is known about the real sky stated before stage 7. Its pod is priced in its plan,
   and asked for before it is launched.

## D13 — Stage 6 opens: the freeze, in three parts

**Date:** 2026-11-30  
**Why:** the owner's go for stage 6 (D12, his answer).

The plan's stage 6 writes everything down before the real sky is read once: the methods, sizes, thresholds and
checks, with the false-alarm rate and the found-rates measured on fresh skies (`docs/plan.md`: the stages, and
"Checks on a real-sky candidate, fixed in advance"). After the owner's go on it, nothing changes. It comes in three
parts.

**6a. The frozen numbers** (`docs/prereg/stage6a.md`). The bank of six as D10 and D12 left it, with its spreads and
thresholds set on fresh skies of ours made the long way, the real sky's way. Then the false-alarm rate and two
found-rates, measured on fresh skies made the same way: the strength at which half of each kind's patterns are found,
and the strength at which 95% are, on which a limit in stage 7 would rest. A registered run on a pod, with a small
test first. No first look: stage 4b's run already put skies made the long way through the bank, and all that changes
is the sky the calibration is made from. Nothing of the real sky is read.

**6b. The checks on a candidate.** The plan fixes them in advance: the same place and strength in SMICA, NILC, SEVEM
and Commander; present in both half-mission maps and absent from their difference; the same strength at 70, 100, 143
and 217 GHz, and nothing unusual at 30 or 857 GHz; present in WMAP; not on a mask's edge or a point source; and the
band check (whether a candidate shows in coarse, medium and fine detail in the proportions its shape predicts). Each
check's pass rule is set on planted skies, by how often a true pattern passes it. A first look builds them, and a
registered run sets their pass rules. Two things in it need the owner's word.

1. **What the checks must allow for.** A true pattern is the same in every map, but each map carries its own noise
   and leftover foregrounds, so a pattern's measured strength differs from map to map by those. Our skies carry one
   map's noise only. The differences between the real maps (SMICA minus NILC, say, or a frequency map minus SMICA,
   brought to one blur) hold no CMB, only those leftovers. Measuring their spread at each place and size is the most
   direct way to set the pass rules. Rule 1 does not name it, so it needs his word. The other way is Planck's own
   simulated noise for each pipeline and frequency (about 180 GB for each), which leaves the foregrounds to a model.
2. **Fetching the maps the checks read:** NILC, SEVEM and Commander from the ESA archive (about 6 GB), and WMAP's
   from NASA (under 1 GB). The frequency maps and SMICA's two halves are here already.

**6c. The freeze.** One document, `docs/freeze.md`: everything stage 7 will do, step by step, with every number, and
what is known about the real sky beforehand, so that it is not mistaken for a finding: the Cold Spot, which the plan
names, and the low spread stage 4b's check saw (D12). The owner's go on it ends stage 6.

**Impact:** `docs/prereg/stage6a.md`, `experiments/stage6.py`, `cloud/s6_run_job.sh`; branch `stage6`.

**The owner's answers, 2026-11-30** (three questions): stage 6a's pod, yes (8 vCPU, 64 GB, about $3.40, capped at 9
hours, $4.68); stage 6b may set the checks' pass rules from the spread of the real maps' differences, which hold no
CMB; and NILC, SEVEM and Commander may be fetched from the ESA archive, and WMAP's nine-year maps from NASA.

## D14 — Stage 6a passes: the frozen numbers

**Date:** 2026-11-30  
**Why:** the registered run of stage 6a (`docs/prereg/stage6a.md`).

### The run

- Made once, from a clean tree at c23fefb, with numerical warnings as errors, on seeds 80,001 to 84,002, none of
  them looked at. Nothing of the real sky was fetched or read.
- On an 8-core pod with 64 GB (an AMD EPYC 9575F, seven processes), after this project's tests, the recorded-bits
  test among them, passed on it. At most 18 GB of the memory and 3 GB of the disk were in use; no process was killed.
- **The order of events, read off the records.** The preregistration was pushed at 16:43 UTC (f797c8d), the owner's
  answers on the pod and on 6b at 16:45 (c23fefb). The pod was launched at 16:45. The small test of every part ran on
  it from 16:48 to 17:04 and passed. The run began at 17:04 and ended at 23:16 (the pod's own record,
  `~/cmb-runs/s6a-run-lbln5lv9nautsu-job/`). The results were home at 23:19, and the pod then deleted itself.
- **Cost.** About 394 minutes at $0.52 an hour: $3.41 (about $3.40 was estimated; the cap was $4.68).
- The results were committed as they came out (6aa8033) before anything else was touched. The predictions were then
  judged from the result alone, with stage 4b's result for F2 (`python -m experiments.stage6 judge run1`, 8d77fb4).

### The predictions

All three hold.

| | bar | the run | |
|---|---|---|---|
| **F1** skies of set C reaching the bank's thresholds, of 1,000 | 29 to 71 | 40 | **held** |
| **F2** the bank's half-found strength over stage 4b's, 88 kinds | 0.94 to 1.06 | 0.976 to 1.042 | **held** |
| **F3** checks by planting for real | all 200 | 200 | **held** |

### What goes forward: the frozen numbers

1. **The spreads:** set A's, from 1,000 skies made the long way (80,001 to 81,000). They are kept on the local disk
   (`data/derived/working/pod/s6a-run/A.npz`); the SHA-256 of the arrays as kept is
   `b34873063a93790ceca8e165e3a469f2b26b98b8cb47989d56a048d4848d6d0a`. They can be made again bit for bit from c23fefb
   and the seeds.
2. **The thresholds:** set B's, from 2,000 skies made the long way (81,001 to 83,000), shared out by radius, the bank
   raised by 1.168 (`docs/data/stage6/run1/result.json`, under `frozen`).
3. **The false-alarm rate:** 40 of 1,000 fresh skies reach a threshold: 4.0%, give or take 0.6% (the binomial
   spread), for a setting made for 5%. In stage 7 a candidate in the real sky is to be read against that: about 1
   empty sky in 25 gives one.
4. **The found-rates,** below, for all 88 kinds.

### What the frozen bank can find

In µK, at the frozen thresholds, over patterns not hidden (55 to 95 of the 100 places for each kind). No pattern of
any kind is never found.

**Half found** (the headline, as in every stage):

| | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sharp disk | 97 | 79 | 61 | 51 | 43 | 36 | 31 | 27 | 24 | 21 | 19 |
| disk blurred by 0.25° | 143 | 115 | 88 | 74 | 62 | 51 | 45 | 39 | 34 | 30 | 28 |
| 1° edge | 215 | 167 | 123 | 103 | 87 | 71 | 63 | 54 | 48 | 43 | 38 |
| 3° edge | 375 | 240 | 161 | 131 | 111 | 91 | 81 | 70 | 63 | 56 | 50 |
| ramp | 284 | 233 | 194 | 174 | 160 | 150 | 146 | 147 | 153 | 169 | 235 |
| bump | 347 | 287 | 241 | 219 | 202 | 190 | 184 | 183 | 190 | 208 | 312 |
| rounded ramp (theory) | 329 | 251 | 201 | 177 | 161 | 150 | 146 | 148 | 153 | 169 | 236 |
| squared start (theory) | 355 | 277 | 227 | 204 | 186 | 174 | 166 | 166 | 168 | 175 | 212 |

**95% found** (what a limit in stage 7 would rest on: a pattern of this shape and size this strong would have been
found 95 times in 100):

| | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sharp disk | 123 | 102 | 78 | 65 | 56 | 45 | 41 | 35 | 30 | 27 | 24 |
| disk blurred by 0.25° | 181 | 148 | 113 | 95 | 80 | 65 | 59 | 50 | 44 | 39 | 35 |
| 1° edge | 281 | 220 | 163 | 137 | 115 | 94 | 86 | 72 | 63 | 57 | 51 |
| 3° edge | 497 | 320 | 217 | 177 | 150 | 123 | 112 | 95 | 84 | 75 | 68 |
| ramp | 369 | 307 | 261 | 235 | 217 | 206 | 203 | 208 | 216 | 239 | 332 |
| bump | 451 | 377 | 322 | 296 | 276 | 263 | 257 | 259 | 271 | 300 | 450 |
| rounded ramp (theory) | 428 | 332 | 269 | 239 | 220 | 207 | 204 | 208 | 216 | 239 | 332 |
| squared start (theory) | 460 | 363 | 303 | 276 | 253 | 239 | 231 | 234 | 240 | 250 | 306 |

### Reported, deciding nothing

- **The thresholds** come out within 0.987 to 1.034 of stage 4a's (which stage 4b used), member by member and radius
  by radius, and the bank's factor is the same (1.168 against 1.167).
- **F2, kind by kind.** The sharp disk needs 0.976 to 1.001 of what it needed in stage 4b: a little less, as the long
  way's calibration should make it near the mask's edge (D11). The large smooth patterns need a little more: the
  ramp and the bump at 30° to 90°, 1.016 to 1.042. The two runs' places differ, and these kinds have the fewest
  places not hidden; this run does not say which it is.
- **Each filter alone** reaches its own thresholds in 41 to 61 of the 1,000 skies.
- **Time.** 372 minutes: the spreads 68, the thresholds 125, the patterns 52, set C 80, the checks 46 (each check
  makes its sky the long way, in one process).

### The seed ledger

Stage 6a's seeds were not entered in `docs/seeds.md` when its preregistration claimed them, the same slip as stage
4b's (D12). They are entered now, after the run, with a dated note; the preregistration's own table was their record
until then, and nothing else used them. From stage 6b on they are entered when they are claimed.

**Impact:** `docs/data/stage6/run1/` (the result, the places, the manifest, the predictions judged), `docs/seeds.md`
(80,001 to 84,002 spent), `README.md`. The frozen spreads, thresholds' highest scores and strengths-to-find are on
the local disk (`data/derived/working/pod/s6a-run/`, 0.6 GB).

## D15 — Stage 6b, checks 1 to 5: their pass rules, from the real maps' differences

**Date:** 2026-12-01  
**Why:** stage 6b (`docs/prereg/stage6b.md`; the owner's word on reading the maps' differences, D13).

### What was done

- Each map was brought to one blur over the whole sky through its own beam (each cleaned map's own table, Planck's
  instrument model for the frequency maps, WMAP's beams), masked at full resolution, and brought down to the finer
  map. Differences of maps were scored by the frozen bank (6a's spreads, read only after their SHA-256 matched), and
  each check's factor k set by the rule: 99% of the searched cells lie within k local spreads. Nothing of SMICA alone
  was scored. On this machine, under the governor, from a clean tree at 07c5eca; free. The outputs as they came out:
  `docs/data/stage6/checks/` (f444a21).
- **Two corrections before any pass rule was computed,** each a dated note in the plan:
  1. Each map's beam had first been divided out after masking. Planting through each map's beam found up to 135% of a
     pattern's own score left in a difference at 70 GHz and 41% at 100 GHz (the cleaned maps were right). Mended by
     bringing every map to one blur before masking: what is left is now at most 1 part in 10 million.
  2. The mask check's clause on holes failed nearly every true pattern: the common mask has 3,180 small holes, so one
     lay within 1° of the rim of 76% of places at 2° and of all from 20° up. Amended (amendment 1) to the masked share
     of the band within 1° of the rim, by the same 99% rule.

### The pass rules

How big the leftovers are, as the median local spread in the frozen spreads (the CMB's and the noise's own spread of
each filter's output), for the members reading to 1024 and to 256; and k:

| check | leftovers, members to 1024 | leftovers, members to 256 | k |
|---|---|---|---|
| 1 NILC minus SMICA | 0.05 to 0.12 | 0.01 to 0.03 | 1.4 to 2.7 |
| 1 SEVEM minus SMICA | 0.06 to 0.14 | 0.02 to 0.06 | 1.4 to 2.8 |
| 1 Commander minus SMICA | 0.05 to 0.14 | 0.02 to 0.03 | 1.6 to 2.9 |
| 2 the two halves | 0.07 to 0.16 | 0.005 to 0.03 | 1.7 to 2.7 |
| 3 70 GHz minus SMICA | 0.45 to 1.33 | 0.07 to 0.40 | 1.6 to 2.8 |
| 3 100 GHz minus SMICA | 0.13 to 0.87 | 0.06 to 0.53 | 1.6 to 2.9 |
| 3 143 GHz minus SMICA | 0.12 to 1.31 | 0.11 to 0.97 | 1.6 to 2.9 |
| 3 217 GHz minus SMICA | 0.43 to 4.50 | 0.37 to 3.23 | 1.6 to 2.9 |
| 3 30 GHz minus SMICA | not read | 0.32 to 2.25 | 1.6 to 2.9 |
| 3 857 GHz, alone | (in its own units) | | 1.6 to 2.9 |
| 4 WMAP V minus SMICA | not read | 0.04 to 0.09 | 1.7 to 2.7 |
| 4 WMAP W minus SMICA | not read | 0.04 to 0.11 | 1.6 to 2.7 |

**The mask (check 5):** of 10,000 random places, those not hidden and so passing, by radius 2° to 90°: 0.76, 0.76,
0.75, 0.74, 0.72, 0.69, 0.66, 0.61, 0.65, 0.83, 0.99 (of those not hidden, 99% pass at every radius).

### What it means for a candidate

- **A true pattern passes each check 99 times in 100, so all ten at least 90 times in 100,** whatever their leftovers
  have in common.
- **Checks 1, 2 and 4 are sharp.** The cleaned maps agree with SMICA, and SMICA's halves with each other, to 1 to 16%
  of the CMB's own spread; WMAP to 4 to 11% for the shapes read to multipole 256. A candidate that is in SMICA alone,
  or in one half alone, fails once that part is more than about 0.4 of a spread, against thresholds of 3.9 to 6.6.
- **Check 3 is sharp only where the foregrounds are faint:** at 70 to 143 GHz for the shapes read to 256 (0.06 to
  0.97). For the fine filters, and at 217 and 30 GHz, the leftovers reach 1 to 4.5 spreads (dust, the infrared
  background, synchrotron), so the check passes nearly anything there; it is kept, as the plan has it, and reported
  for what it can see.
- **None of these separates a pattern from a chance fluctuation of the CMB.** Both are in every map. They separate the
  CMB, pattern or fluctuation, from what is not the CMB.

### Still to come in 6b

The band check (check 6) is looked at next, as the plan says (section 6): the argument that it cannot separate a
pattern the bank found from a chance fluctuation, tested on building seeds. Then 6b ends for the owner.

**Impact:** `docs/data/stage6/checks/`, `experiments/stage6b.py`, `docs/prereg/stage6b.md` (two dated notes),
`scripts/download_planck.sh` (stage 6b's maps; every file's size and SHA-256 in `data/SOURCES.tsv`).

## D16 — Stage 6b ends: the band check cannot tell a pattern from a fluctuation

**Date:** 2026-12-01  
**Why:** the band check's look (`docs/prereg/stage6b.md` §6), which claims nothing.

### What was done

For two members of the bank (the sharp disk read to 1024, the bump read to 256), each split into three bands holding a
third of its pattern's information (as in stage 3): (a) 100 patterns planted at their half-found strength at random
places not hidden, read at their own cell and radius; (b) 100 empty skies, read at the cell and radius where the
member's score is highest, as a false alarm would be (their scores' median 5.7 for the disk and 4.6 for the bump,
just under the thresholds). How far the three bands' strengths lie apart was measured in their own spreads. On
building seeds (6,401 to 6,700), on this machine, from a clean tree at 40f0b48, in 27 minutes; free
(`docs/data/stage6/checks/band-look.json`, 272d136).

### What it found

| member | how far apart the bands lie: planted, median | empty skies' best, median | empty skies' best beyond where 99% of the planted lie |
|---|---|---|---|
| sharp disk, to 1024 | 1.64 | 2.16 | 2 of 100 |
| bump, to 256 | 1.09 | 1.07 | 4 of 100 |

**The argument holds.** A chance fluctuation strong enough to be a candidate splits among the bands as a true pattern
does. A band check set to pass 99 true patterns in 100 would turn away 2 to 4 fluctuations in 100, which is what 100
skies can show by luck around 1. It cannot do the job the plan gave it ("the test that separates a pattern from a
fluctuation"). What separates them is the false-alarm rate, set for the whole search, and nothing a check can add
after the bank has found a candidate on the same map.

This is the same fact stage 3 met from the other side (D8): methods reading different levels of detail of one map do
not find more by agreeing.

### For the owner

Stage 6b ends here, for his go or stop.

1. **Do checks 1 to 5 stand** (D15), with their two corrections (beams matched before masking; the mask check
   amended)?
2. **What the band check becomes.** I recommend that it is **reported for each candidate, deciding nothing**: its
   strengths band by band are worth seeing for a candidate, but as a pass rule it would cost 1 true pattern in 100
   and turn away almost nothing. The plan's other uses for it (against things that are not the CMB) are covered by
   checks 1 to 3. The other choices: keep it as a check at 99% as the plan has it, or leave it out.
3. **Next: 6c, the freeze** (D13): one document, `docs/freeze.md`, with everything stage 7 does, step by step, every
   number in it (D14, D15 and this), and what is known about the real sky beforehand: the Cold Spot, which the plan
   names, and the low spread stage 4b saw (D12). It reads nothing new and needs no pod. His go on it ends stage 6, and
   stage 7 reads the real sky once.

**Impact:** `docs/data/stage6/checks/band-look.json`, `experiments/stage6b_band.py`, `README.md`.

**The owner's answer, 2026-12-01:** "6b stands, go with your recommendations for 6c". So:

1. **Checks 1 to 5 stand,** with their two corrections (D15).
2. **The band check is reported for each candidate, deciding nothing** (as recommended above).
3. **Stage 6c, the freeze, goes ahead as recommended:** one document, `docs/freeze.md`, with everything stage 7 does.

## D17 — Stage 6c: the freeze, written down

**Date:** 2026-12-01  
**Why:** the owner's go for 6c (D16, his answer).

- **`docs/freeze.md`:** everything stage 7 does with the real sky, once, step by step; frozen at commit 79605d2 (the
  code); every input and frozen number with its SHA-256 (the real sky's map and the mask as `data/SOURCES.tsv` records
  them, the frozen spreads, the pass maps); how a candidate is to be read (an empty sky gives one about 1 time in 25);
  what is known beforehand (the Cold Spot; the low spread of D12); and the limits it states if a kind has no candidate.
- **New since D16.** The **pass maps** (`experiments.stage6b passmaps`, a513295, from a clean tree at 4f3cc2b): every
  check's verdict at every searched cell, member and radius, from the same leftovers and rule as D15, each factor k
  coming out equal to the last bit, and each map check passing exactly 99% of the searched cells. **Stage 7's code**
  (`experiments/stage7.py`), which checks every frozen input's SHA-256 before reading it, and refuses to run if the
  tree is not clean, if any code has changed since the frozen commit, or if it has run before.
- **Tested on a stand-in** (freeze, section 8): Planck's simulated sky 1, spent, with a sharp disk of 10° planted at
  its 95%-found strength. Stage 7 found it as its one candidate, at the place it was planted, 27% over its threshold,
  passing every check; the stand-in gave no other.
- **A correction to D15.** It said a true pattern passes "all ten at least 90 times in 100". There are thirteen
  verdicts (twelve map comparisons and the mask), so **at least 87 times in 100**; the plan counted nine score checks
  where there are twelve (dated note in `docs/prereg/stage6b.md`).
- **Cost of stage 6:** stage 6a's pod, $3.41; the rest on this machine, free. Stage 7 needs no pod (the test took 160
  seconds).

### For the owner

Stage 6 ends here, for his go or stop.

1. **The freeze** (`docs/freeze.md`). His go fixes it; after it nothing changes.
2. **Merging `stage6` into `main`.**
3. **Stage 7, the real sky, once.** On his go I run `python -m experiments.stage7 run` from a clean tree at the
   frozen code, commit what comes out before reading it, and report it as it came out.

**Impact:** `docs/freeze.md`, `experiments/stage7.py`, `experiments/stage6b.py` (the pass maps),
`docs/data/stage6/checks/passmaps.json`, `docs/prereg/stage6b.md` (the correction), `README.md`.

**The owner's answer, 2026-12-01:** "go on freeze, merge into main, go for stage 7". So:

1. **The freeze stands** (`docs/freeze.md`, frozen at 79605d2). Nothing in it changes from here.
2. `stage6` is merged into `main`.
3. **Stage 7 goes ahead:** the real sky, once, as the freeze says.

## D18 — Stage 7: the real sky gives no candidate

**Date:** 2026-12-01  
**Why:** the owner's go for stage 7 (D17, his answer), and the freeze (`docs/freeze.md`).

### The run

- Made once, by `python -W error::RuntimeWarning -m experiments.stage7 run`, on this machine, from a clean tree on
  branch `stage7` (at 24be14e, whose code is the frozen code of 79605d2), started at 14:41 UTC and done in 14
  seconds of work. The real sky's map and the common mask were read only after their SHA-256 matched
  `data/SOURCES.tsv`; the frozen spreads and the pass maps likewise.
- What came out was committed before it was read (7c7aad2): `docs/data/stage7/run1/` (the result and the run's log).

### What it found

**No hits: no member of the frozen bank reached its threshold at any searched cell or radius, of either sign.** So
there is no candidate, nothing to check, and no band strengths to report.

On the false-alarm rate (D14), an empty sky gives no candidate about 96 times in 100; so this is what a sky with no
pattern at the bank's reach most often looks like, and it is what the freeze then reads as limits.

### The limits

By the freeze (section 5): **no pattern of these shapes and sizes, of either sign, at a place not hidden, is as strong
as this** (µK), since one would have given a candidate 95 times in 100, and none is there. They are D14's 95%-found
strengths, now read against the real sky:

| | 2° | 3° | 5° | 7° | 10° | 15° | 20° | 30° | 45° | 60° | 90° |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sharp disk | 123 | 102 | 78 | 65 | 56 | 45 | 41 | 35 | 30 | 27 | 24 |
| disk blurred by 0.25° | 181 | 148 | 113 | 95 | 80 | 65 | 59 | 50 | 44 | 39 | 35 |
| 1° edge | 281 | 220 | 163 | 137 | 115 | 94 | 86 | 72 | 63 | 57 | 51 |
| 3° edge | 497 | 320 | 217 | 177 | 150 | 123 | 112 | 95 | 84 | 75 | 68 |
| ramp | 369 | 307 | 261 | 235 | 217 | 206 | 203 | 208 | 216 | 239 | 332 |
| bump | 451 | 377 | 322 | 296 | 276 | 263 | 257 | 259 | 271 | 300 | 450 |
| **rounded ramp (the theory's shape)** | 428 | 332 | 269 | 239 | 220 | 207 | 204 | 208 | 216 | 239 | 332 |
| squared start (theory) | 460 | 363 | 303 | 276 | 253 | 239 | 231 | 234 | 240 | 250 | 306 |

### What this shows, and what it does not

- **It shows** that the real sky holds no round pattern of these shapes and sizes at these strengths, at places not
  hidden by the mask, as far as one search can say at 95%. For the shape the theory predicts, the rounded ramp, that is
  about 200 to 430 µK depending on size; for a sharp-edged disk, which the theory does not predict, 24 to 123 µK.
- **The limits are for the population of places,** not for each place: averaged over places not hidden, and over
  skies. Near the mask's edge a pattern needs more; behind the mask nothing can be said.
- **The sizes are the eleven searched,** from 2° to 90°; between them the limits are not claimed, though the bank's
  radii lie about 1.5 apart and its found rule allows a factor of 1.5.
- **One pattern at a time.** Several patterns in one sky were never planted (the plan, what it does not cover).
- **The Cold Spot was not flagged.** The bank's thresholds for blobs of its size lie well above its depth: the bump at
  5° to 10° is found 95 times in 100 only at 276 to 322 µK.
- **Nothing else was read.** How close the real sky came to a threshold is not part of the freeze, and was not looked
  at.

### For the owner

Stage 7 ends here, for his go or stop.

1. **Does stage 7 stand?**
2. **Merging `stage7` into `main`.**
3. **Stage 8.** The plan has it as the follow-up of anything that survives, and the write-up. Nothing survives, so it
   is the write-up: what was searched for, how, how the method was tested and frozen, and the limits, as one account.
   Where it goes is his to say: a document in the repository, the microwave-background page of the lattice-lab site,
   or both.
4. **Not in the freeze, so only on his word:** how close the real sky came to a threshold (the highest score over its
   threshold, member by member). It would be a second reading of the real sky's scores. It changes nothing above, and
   would be reported as a look.

**Impact:** `docs/data/stage7/run1/`, `README.md`.

**The owner's answer, 2026-12-01:** "it stands, merge, move onto stage 8, lets do your additional outside the freeze
check". So:

1. **Stage 7 stands:** the real sky gives no candidate, and D18's limits are the search's result.
2. `stage7` is merged into `main`.
3. **Stage 8, the write-up,** goes ahead.
4. **The look outside the freeze** (point 4 above) is made: how close the real sky came to the thresholds (D19).

## D19 — A look after stage 7, outside the freeze: how close the real sky came

**Date:** 2026-12-01  
**Why:** the owner's word (D18, his answer, point 4).

**Written before it is made.** It claims nothing and changes nothing in D18. For each member of the bank, and for the
bank: the real sky's highest score over the threshold there (its reach; 1 would have been a hit), over every searched
cell and radius, with where and of which sign; and how many of stage 6a's 1,000 fresh empty skies came closer (their
reaches are kept in `docs/data/stage6/run1/places.npz`). The real sky is brought down exactly as stage 7 brought it
down, after the same checks of its map and mask (`experiments/stage7_look.py`). It reads the real sky's scores a second
time; nothing that follows from stage 7 depends on it.

### What it found

Made once from a clean tree at 79e8caf, in 25 seconds; committed before it was read (0280bb7,
`docs/data/stage7/look/`). A reach of 1 would have been a hit.

| member | the real sky's highest reach | where (radius, galactic l and b, score) | empty skies coming closer, of 1,000 | empty skies' reach: lowest, median |
|---|---|---|---|---|
| sharp disk, to 1024 | 0.835 | 90°, 154°, −22°, −5.41 | 1,000 | 0.850, 0.925 |
| disk blurred by 0.25°, to 1024 | 0.835 | 45°, 254°, +20°, +5.46 | 1,000 | 0.837, 0.926 |
| 1° edge, to 256 | 0.885 | 60°, 244°, −47°, +5.13 | 642 | 0.783, 0.902 |
| 3° edge, to 256 | 0.948 | 60°, 244°, −46°, +5.13 | 163 | 0.753, 0.884 |
| ramp, to 256 | 0.891 | 10°, 213°, −59°, −4.81 | 359 | 0.742, 0.870 |
| bump, to 256 | 0.873 | 10°, 210°, −58°, −4.49 | 406 | 0.728, 0.857 |
| **the bank** | **0.948** (the 3° edge) | | **171** | 0.814, 0.899 |

- **The real sky came no closer than an ordinary empty sky.** The bank's nearest approach, 95% of a threshold, is
  passed by 171 of the 1,000 empty skies.
- **The Cold Spot is where the bump and the ramp came closest**: cold, at 10°, about 210° and −58°. It reaches 87 to
  89% of their thresholds, and 36 to 41% of empty skies bring those members closer. For this bank, it is an ordinary
  maximum. (Found after the fact, as the freeze said it might be; it claims nothing.)
- **The two members reading to multipole 1024 came less close than any of the 1,000 empty skies**: 0.835 against a
  lowest of 0.850 and 0.837, and a median of about 0.925. The real sky's fine detail, as these two filters see it, runs
  about 10% below our skies' at its highest.

### What could make the fine detail run low (none tested)

1. **Our skies' fine noise a little too strong.** The real half-mission noise is 2.2% weaker than ours (D12). That
   lowers the real sky's scores by about as much, not by 10%.
2. **The real sky's low large-scale variance** (D12: its pixel spread at 50 of 2,000). It would lower the large-radius
   scores; but the real sky's highest fine scores are at 45° and 90°, so its small-radius scores are lower still,
   which this does not explain.
3. **Fine-scale structure gentler than ours in its extremes**: the same spectrum (D12's bands agree to 0.4%) with
   thinner tails, from how SMICA combines frequencies, or from how the real noise varies over the sky, which our skies
   do not follow cell by cell.
4. **Chance**, at about 1 in 1,000, is the least likely of these but is not ruled out by one sky.

**For D18's limits** it would mean that, if the real sky's fine scores run low for any of these reasons, the limits
for the sharp disk and the 0.25° blur are, if anything, cautious. Nothing is claimed from it.

**A next look that would tell them apart** (only on the owner's word: it reads the real sky's scores a third time):
the real sky's highest score at each radius for the two fine members, against the empty skies' at that radius (stage
6a kept them, `tops`). A shortfall at every radius points to the noise or the tails (1, 3); one only at large radii
points to the large-scale variance (2).

## D20 — Stage 8: the account

**Date:** 2026-12-01  
**Why:** the owner's go for stage 8 (D18, his answer). With no candidate, stage 8 is the write-up.

`docs/account.md` tells the search as one story: the question and the shapes, how the method was built without
looking at the real sky, the freeze, the result and its limits, the look afterwards (D19), what went wrong on the way
and was mended in the open, the cost ($12.59 in pods, everything else on this machine), and where everything is.
Nothing in it is new: every number is from D1 to D19.

### For the owner

1. **Does the account stand as the write-up?**
2. **Merging `stage8` into `main`,** which closes the search as planned.
3. **Where else it goes.** The plan left the form to him. The microwave-background page of the lattice-lab site is
   public, and this repository is private; putting the result there is his call, and I would follow that site's own
   review steps (`site/REVIEW.md`).
4. **The look D19 offers** (the real sky's highest fine-detail score at each radius, against the empty skies'): only on
   his word, as it reads the real sky's scores a third time.

## D21 — A second look after stage 7, outside the freeze: the real sky's scores radius by radius

**Date:** 2026-12-01  
**Why:** the owner's word, "one more look" (D20, point 4), to tell apart the reasons D19 gives for the fine detail
running low.

**Written before it is made.** It claims nothing and changes nothing in D18. For each member of the bank and each
radius: (a) the real sky's highest score in size over the searched cells, placed among the highest of stage 6a's 1,000
empty skies at that member and radius (kept as `tops`); (b) the root mean square of the real sky's scores over the
searched cells, against the same for 20 empty skies of ours made the long way (building seeds 6,901 to 6,920; the
frozen spreads make it 1 on average, and the 20 show how much it varies). (b) is added to what D19 offered, because (a)
alone cannot tell D19's first reason from its third.

**How it will be read.** For the two members reading to 1024: a shortfall in (a) at every radius, with (b) below the
empty skies' too, points to the fine detail being weaker over the whole sky (D19's reason 1); with (b) as the empty
skies', to its extremes being gentler (reason 3); a shortfall only at large radii, to the large-scale variance (reason
2). The real sky is brought down as stage 7 brought it down, after the same checks (`experiments/stage7_look2.py`).

### What it found

Made once from a clean tree at 2f4fd6a; committed before it was read (cb7c2eb, `docs/data/stage7/look/radius.json`).

**First, a correction to D19.** D19 set the real sky's reach for each member against the bank's thresholds, but stage
6a kept the empty skies' reach for each member against that member's own threshold (as if it were used alone), which
is 7 to 12% lower. The bank's row compared like with like and stands: 0.948, passed by 171 of 1,000 empty skies. The
member rows did not. Set against the same thresholds as the empty skies' (from this look's highest scores, without
reading the sky again):

| member | the real sky's reach, to its own threshold | empty skies coming closer, of 1,000 | their median |
|---|---|---|---|
| sharp disk, to 1024 | 0.909 | 686 | 0.925 |
| disk blurred by 0.25°, to 1024 | 0.908 | 696 | 0.926 |
| 1° edge, to 256 | 0.945 | 211 | 0.902 |
| 3° edge, to 256 | 0.996 | 48 | 0.884 |
| ramp, to 256 | 0.927 | 188 | 0.870 |
| bump, to 256 | 0.913 | 208 | 0.857 |

**So the fine detail did not run low.** D19's finding was my mistake, and its four reasons and its remark on D18's
limits are withdrawn. The Cold Spot's members come closer in 19 to 21% of empty skies, not 36 to 41%. D18 is untouched.

**Radius by radius** (all 66 rows in the file):

- **The two members reading to 1024 are ordinary at every radius:** their highest scores are passed by 88 to 910 of the
  1,000 empty skies, and their root mean square is 0.987 to 1.001 against the empty skies' 0.998 to 1.001 (which vary
  by at most 0.01). The fine detail is as our skies', its typical size perhaps half a percent less, as the real noise
  being 2% weaker (D12) would make it.
- **The smooth members are weak at the largest radii.** Root mean square at 30°, 45°, 60° and 90°: the ramp 0.87,
  0.81, 0.70, 0.62, and the bump 0.87, 0.72, 0.56, 0.41, against the empty skies' 0.96 to 0.98 (which vary by 0.1 to
  0.3 there). Their highest scores at 60° and 90° are passed by 948 to 983 of the 1,000. The real sky's largest scales
  are weak: the side of D12's low spread, and of the low power at the largest scales that Planck's own papers report.
- **The highest, at their radius:** the 1° and 3° edges at 60° (passed by 28 and 10 of 1,000), at the bank's nearest
  approach (244°, −46°); the ramp and the bump at 10° (by 26 of 1,000), at the Cold Spot. Among 66 members and radii,
  one or two this far out are what chance gives; this claims nothing.

**The owner's answer, 2026-12-01** (on D20, after D21's correction): "yes, it stands, merge". So the account stands as
the write-up, and `stage8` is merged into `main`: the search is closed as planned. Where else the account goes (D20,
point 3) is still open.

## D22 — What the limits mean for the theory

**Date:** 2026-12-01  
**Why:** the owner's word: "do 2 then write it up for the public site, then tidy up then move on to polarisation".

`docs/theory-limits.md`: the result in the theory's terms. The earlier searches' amplitude z0 is the fractional
temperature at the disk's centre, so our ramp's strength is z0 times 2.7255 K. From stage 6a's fresh skies alone (no
new reading of the real sky; `experiments/stage8_theory.py`, `docs/data/stage8/theory.json`), the chance the frozen bank
gives a candidate for a collision of amplitude z0 at a random place, radii by the sine law: 0.07 at 4 × 10⁻⁵, 0.18 at
5 × 10⁻⁵, 0.62 at 7.5 × 10⁻⁵, 0.84 at 10⁻⁴, 0.97 from 2 × 10⁻⁴. So the mean number of collisions at least that
bright is under 43, 16, 4.8, 3.6 and 3.1 at 95%. WMAP's 2013 search gave under 4.0 for its own detectable ones; Planck's
temperature map holds the same few, as forecast. In the theory's parameters, q γ √Ω_k (H_f/H_i)² ≲ 3.6 for the share q
of collisions with |z0| ≥ 10⁻⁴; the amplitude is not predicted, so rare or faint collisions are untouched.

Next, as the owner set out: the public write-up, then tidying up, then polarisation.

## D23 — The public write-up, and tidying up

**Date:** 2026-12-01  
**Why:** the owner's word (D22): the public write-up, then tidying up.

- **The public site.** The Microwave background page of polylabs-research.net is brought from stage 2 to the closed
  search (no candidate, the limits chart, stages 3 to 7, the theory's terms, the looks afterwards and their
  correction), by the site's own review rules: every number cited to its record line, nothing linked into this private
  repository. It is a pull request to the lattice-lab repository (#11); merging and deploying are the owner's.
- **Planck's simulated skies deleted.** The 600 files of realizations 0 to 299 (362 GB) on the external drive were used
  by stage 4b only and are needed by nothing now. Their list, with every file's SHA-256, is kept beside where they were
  (`/media/michael/expansion/cmb-collisions-sims/raw/SOURCES.tsv`), and the 488 the registered run used are also listed
  in `docs/data/stage4b/run1/planck-sources.tsv`; any of them can be fetched again from ESA's archive and checked.
- **The small tests' cached arrays deleted** (10.5 GB under `data/derived/working/stage4b/`, copies from six commits of
  development); the small tests' own results, of a few kilobytes, are kept. Old failed launch units cleared.
- **Kept:** every result, the frozen spreads and pass maps, the brought-down Planck skies (14 GB), and the arrays of
  every registered run, so that each can be read again or made again bit for bit.
- **Still the owner's:** whether this repository stays private.

## D24 — The polarisation plan, drafted for the owner's go

**Date:** 2026-12-01  
**Why:** the owner's word, "move on to polarisation" (D22).

`docs/plan-polarisation.md`, a draft. The theory: a collision's polarisation is E-mode only, radial around a cold disk
and tangential around a hot one, largest near the edge, in proportion to the temperature amplitude (Czech et al. 2010).
The forecast for Planck: adding polarisation improves detectability by about 30%, for the linear part of large
collisions; polarisation alone beats temperature only there (Feeney et al. 2015). So the most this work can bring is
about 30% lower limits for large collisions, for work the size of the temperature search. Two choices are the owner's:
polarisation alone (never read, clean), or temperature with polarisation (the forecast's gain, but a second reading of
the temperature map, as a new search frozen on its own). Recommended: stages P0 (the pattern, from transfer functions)
and P1 (a look on simulated skies at what E and T+E banks add to D22's limits), both free and reading nothing of the
real sky; then his decision, with stopping after P1 a reasonable end if the numbers say what the forecast says.

**The owner's answer, 2026-12-01:** "both together", and "as recommended". So the polarisation work is **temperature
and polarisation read together** (a new search, frozen on its own, its false-alarm rate set for the joint search, and
reported as a second reading of the temperature map), and it begins with **P0 and P1**, then his decision.

## D25 — Polarisation P0 and P1's first part: the pattern, and the most E could add

**Date:** 2026-12-01  
**Why:** the owner's go for P0 and P1 (D24, his answer).

**Written before it is made; it claims nothing.** `experiments/polar0.py`, with CAMB 1.6.1 (an optional dependency,
`pip install -e .[polarisation]`), Planck 2018's best-fit cosmology. P0: a collision's linear curvature disturbance
beyond the plane at D cos θc, put through CAMB's transfer functions (E's with the factor √((ℓ+2)!/(ℓ−2)!), which CAMB
leaves out: checked, CAMB's own TT and EE come back exactly), the phase convention and scale set by asking the
temperature at multipoles 2 to 20 to be the ramp of central amplitude z0; E follows, per unit z0, and its profile on
the sky (it should be zero at the centre, largest near the edge, along the radius for a cold disk). P1's first part:
for a pattern of known shape at a known place, the best possible signal-to-noise on a whole sky for temperature alone,
E alone and both, at every radius, with SMICA's beams and the lensed sky's spectra, the temperature noise of stage 0,
and E's noise measured from SMICA's half-mission difference in Q and U under the polarisation mask (no CMB; rule 1
allows measuring the noise). The ratio of both to temperature alone is the most E could add to any search: a ceiling,
since a search pays the same cost of looking everywhere for both.

### What P0 and P1's first part found

Made from a clean tree at b421b58 (`docs/data/polarisation/p0.json` and `p0.log`); the phase convention came out as
i^ℓ, the distance to last scattering 13,870 Mpc, the polarisation mask with the half-missions' missing pixels keeps 75%
of the sky.

**The pattern in E is what the theory says, and small.** For every radius it is zero at the centre, largest just
outside the edge (12.4° for a 10° disk, 89.5° for 90°), and tangential for a hot disk (radial for a cold one). For a
central temperature of z0 = 10⁻⁴ (273 µK) it reaches only 0.05 µK at 10°, 0.18 µK at 30° and 0.53 µK at 90°.

**The most E could add (the ceiling), as the known-pattern signal-to-noise of temperature and E together over
temperature alone:** 1.02 to 1.03 for disks of 2° to 7°, 1.04 to 1.07 from 10° to 60°, and 1.21 at 90°. E alone
reaches as far as temperature only at 90° (5.10 against 4.94). This is the forecast's "about 30% for collisions
covering half the sky" (Feeney et al. 2015), and little anywhere else. A search pays the same cost of looking
everywhere for both, so it would gain less than this.

**A check made after the first result** (`experiments/polar0_check.py`): the same on a wavenumber grid three times
denser. The temperature pattern moves by 0.2 to 3.4% and E at 60° by 0.1%; E at 10° and 2° moves by 11 and 31%, but E
there is too weak for that to move the ceiling by half a percent.

**And a caveat to D22.** The temperature pattern of a physical collision is the ramp only for large disks. Its fine
detail (multipoles 21 to 400) keeps 96% of the ramp's power at 60°, 48% at 10° and 1% at 2°: a small disk is only a
few Mpc deep along the line of sight, less than the last-scattering shell is thick, which washes its edge out; at 10°
the edge is rounded over about a degree, as `docs/theory-edge.md` had it. So **below about 10° the limits of D18 hold
for the ramp as a template, not one-for-one for physical collisions,** which would need more strength there; the bounds
on the number of collisions (D22) barely move, since the theory makes disks under 10° rare (1.5% of them).

### What this means for the polarisation work

Building polarised search banks (the rest of P1, and P2 to P6) could improve the limits by at most a few percent for
disks up to 60°, and by at most a fifth at 90°, for work the size of the temperature search. **I recommend stopping the
polarisation work here,** with this as its result: Planck's temperature map has the final word on these collisions, as
the forecast said. The owner decides.

**The owner's answer, 2026-12-01:** "Agree on all but it should be a public repo." So: **the polarisation work stops
here, with D25 as its result** (Planck's temperature map has the final word on these collisions); `polarisation` is
merged into `main`; the small-disk caveat goes onto the public page with the rest; and **this repository is made
public.** Next, he would like to look at other shape searches.

## D26 — The repository made public, and licensed

**Date:** 2026-12-01  
**Why:** the owner's word: "it should be a public repo" (D25), and, asked, licences as lattice-lab's.

Before it was made public the repository and its history were checked: no secret is tracked (the pod job reads the
RunPod key from its environment), the key's value appears nowhere in the history, the commits' author is the one
already public on lattice-lab, and the real sky's map was never committed. Local paths in some run logs name the
machine's user; they stay, as in lattice-lab. Made public on 2026-12-01. Licensed as lattice-lab is: the code under
Apache 2.0 (`LICENSE`), everything else under Creative Commons Attribution 4.0 (`LICENSE-CC-BY-4.0`), with `NOTICE` and
a Licence section in the README; the Planck and WMAP data are not in it.

Next, by the owner's choice: Penrose's Hawking points.

## D27 — The Hawking points plan, drafted for the owner's go

**Date:** 2026-12-01  
**Why:** the owner's choice of the next shape search (D26).

`docs/plan-hawking.md`, a draft. The claim (An, Meissner, Nurowski & Penrose 2020): small discs of raised temperature,
found with the slope of temperature against distance over annuli, at 99.98% for two annuli on Planck's 70 GHz map. The
reply (Jow & Scott 2020): the same numbers at those annuli, but 87% once the many annuli tried are allowed for. What
this project can add: both readings registered before the real sky is read, calibrated on realistic skies, with the
strongest points checked against independent maps. What is already known of the real sky is written down first (D21's
smooth member at 2° to 5°, ordinary). Stages H0 (build the statistic) and H1 (a look on simulated skies) recommended,
then the preregistration for his go.

**The owner's answer, 2026-12-01:** "agree on both". So H0 and H1 go ahead, on this machine; and for a realism check,
about a hundred of Planck's simulated skies (realizations already spent, which a look may use) may be fetched again from
ESA's archive when it is wanted.

## D28 — Hawking points H0: the statistic built

**Date:** 2026-12-01  
**Why:** the owner's go for H0 and H1 (D27, his answer).

**Written before it is built; it claims nothing, and reads nothing of the real sky (only the mask).**
`cmb_analysis/hawking.py`: the statistic as the reply defines it (Jow & Scott 2020, eqs 1 to 4), which is the claim's
(An et al. 2020, §5) with the look-elsewhere effect allowed for.

- **The slope** around a direction over an annulus r1 ≤ x < r1 + ε: the least-squares slope of temperature against
  angular distance x over the kept pixels whose centres lie in it (eq. 1). The reply's 52 annuli: r1 from 0 to 0.04 rad
  in steps of 0.005 (its text prints the second value as 0.05, which gives 48 annuli; 0.005 gives its stated 52 and its
  "twice as finely" as the claim), ε from 0.01 to 0.08 in steps of 0.01, r1 + ε ≤ 0.08.
- **How the sums are made.** The plan said convolutions in harmonic space. Those are approximate at the annulus edges
  and at the mask's. Instead: every edge is a multiple of 0.005 rad, so the sums are made once per direction over
  sixteen rings 0.005 rad wide out to 0.08 rad, as sparse sums over the pixels, and every annulus is a run of
  consecutive rings. That is exactly the pixel sums of the definition, with no approximation.
- **The tail statistic** A+ and A− (eqs 2, 3; b = 10,000, an exponent), with F the distribution of simulated skies'
  slopes at that annulus over all their directions, and **marginalised** as the largest over the 52 annuli (eq. 4).
  If F is the true distribution each is π²/6 on average.

**What the papers leave unstated, and the choices made here** (each to be fixed by H2's preregistration, after H1 has
looked at it): F from a finite sample is (the number of reference slopes below the slope, or above it, + ½) / (their
number + 1), never 0 or 1; N_dir is the number of directions where the slope is defined; the reply's rule "a disc of
radius 0.42 radians … overlaps with the mask by more than 99%" is read as written (a direction is dropped when its
disc is more than 99% masked; the disc's masked share measured on a grid of nside 256), and the other reading (dropped
when more than 1% masked) is for H1 to look at; temperatures in µK. The normalisation a/σ changes neither A+ nor A−,
and a constant offset changes no slope, so neither the units nor the map's average level matter to the test.

**Checks.** Tests against brute-force pixel sums at every annulus, on a small map with a mask with holes; the tail
terms against the formula written out; the π²/6 mean. **Published numbers to check against** are few: the reply gives
no statistics of its simulated skies except that 13% of its 1,000 Gaussian skies have a marginalised A− at least 8.46
(its F−(8.46) = 0.87), that none of them reach 8.46 at (0.01, 0.02) or 6.25 at (0.01, 0.03), and that the 30 most
significant points' mean distance to their nearest neighbour is 0.20 rad with spread 0.03 over 100 Gaussian skies.
Those are statements about simulated skies, which H1 can check. Its numbers for the real sky (the 8.46, the top points)
would mean reading the real sky, which H0 and H1 do not; H2's preregistration can make reproducing them its first step.

### What H0 built

`cmb_analysis/hawking.py` and `tests/test_hawking.py` (9 tests; the whole suite, 116, passes). The slopes agree with
brute-force pixel sums at all 52 annuli and six directions to 1 part in 10⁹ on a map with a band and 300 holes; a
linear profile gives back its own slope at every annulus, and an offset changes nothing; many skies at once and any
chunking give the same sums; the tail terms are the formula written out, and on an exactly uniform F both A+ and A−
come to π²/6 within 0.002.

**Speed**, at full resolution (nside 2048) with all 49,152 directions: about 28 s per sky for the statistic, eight
skies at a time (the pixel geometry, 2.4 ms per direction, is most of it and is shared by the skies of a batch), plus
7 s to make a sky. A thousand skies are about ten hours on one core, or under an hour on a pod.

**The direction rule, measured on the common mask** (it reads only the mask): no disc of radius 0.42 rad about an
nside-64 pixel centre is more than 88% masked, so the rule read as written drops none of the 49,152 directions. Read
the other way (dropped when more than 1% masked) it keeps 6,998. Between those: 40,969 directions have discs at most
50% masked, 24,057 at most 10%, 13,875 at most 2%. Since b/N_dir sets how much one direction weighs, the two readings
are different tests; H1 looks at which reproduces the reply's 13%.

## D29 — Hawking points H1, first part: a look on simulated skies

**Date:** 2026-12-01  
**Why:** the owner's go for H1 (D27, his answer), after H0 (D28).

**Written before it is made; it claims nothing, and reads nothing of the real sky (only the mask).**
`experiments/hawking1.py`, on building seeds 7,001 to 7,200, at full resolution with the common mask. Each seed gives
two skies: the reply's kind (Gaussian, SMICA's blur and the full grid's pixels, no noise) and ours (the same sky with
this project's noise). The slopes of every sky at all 52 annuli about all 49,152 directions are kept; the look then
asks:

1. **Which reading of the direction rule reproduces the reply's published numbers for its simulated skies:** 13% of
   them with a marginalised A− of at least 8.46, none of 1,000 above 8.46 at (0.01, 0.02) or 6.25 at (0.01, 0.03), and
   a mean nearest-neighbour distance of 0.20 rad (spread 0.03) among the 30 most significant points. With F made from
   the same skies, as the reply did. Readings: the rule as written (no direction dropped), the other reading (6,998
   kept), and three between (discs at most 50%, 10% and 2% masked).
2. **What noise does**, the same skies with ours.
3. **How much it matters that F is made from the same skies** it judges: F from one half, the statistics of the other.
4. **Where the extreme slopes are**: how many of each sky's most significant points have annuli the mask cuts.
5. **The sizes of the tests for H2**: how the statistics spread, and how many skies a registered test would need.

Planck's own simulated skies (the realism check the owner allowed) are a second part, after this one.

*Added 2026-12-01, before it ran (the first start was stopped within a minute, before anything was computed):* the
reply's mask is the one "found in the file COM_CMB_IQU-smica_2048_R3.00_full.fits": SMICA's own (its TMASK column, 84%
of the sky), not the common mask (78%) this project uses. So each seed now gives the slopes of three: the reply's kind
of sky under SMICA's own mask (the reply's setting, for question 1), the same sky under the common mask, and ours under
the common mask (questions 2 to 5). Only the TMASK column of the SMICA file is read.

*Added 2026-12-01, while the first part runs:* for the second part, Planck's simulated skies 0 to 99 (texture and
noise) are being fetched again from ESA's archive to the external drive, on the owner's word (D27). They were spent by
stage 4b's look (0 to 59) and registered run (60 to 99), so they may serve a look and nothing registered. Their SHA-256
sums can be checked against those recorded when they were first fetched.

*Added 2026-12-01, while the slopes are made and before the look:* one more question for the look. 6. **What
calibrating on skies without noise does**, as the reply did before reading a sky with noise: F made from the reply's
kind judging ours, both under the common mask.

## D30 — Hawking points H1, second part: Planck's own simulated skies

**Date:** 2026-12-01  
**Why:** the realism check the owner allowed (D27, his answer), after the first part (D29).

**Written before it is made; it claims nothing, and reads nothing of the real sky (only the masks).**
`experiments/hawking1b.py`. Planck's 2018 end-to-end simulations for SMICA, realizations 0 to 99, fetched again (the
first two checked: the same SHA-256 as recorded when first fetched). They are spent (stage 4b), so they serve a look
only. At full resolution: texture with noise, under the common mask and under SMICA's own; and the texture alone,
under the common mask. Each is judged by F made from the first part's skies (D29), and the first part's skies by their
own F beside them, under the same five readings of the direction rule:

1. **Does a Planck sky look like ours to this statistic?** Texture with noise (common mask) by F from ours: the mean A+
   and A− (π²/6 if alike), and the share of Planck's skies above ours' 95% and 99% of marginalised A−.
2. **The texture's own part:** texture alone by F from the reply's kind (ours without noise).
3. **What the reply's calibration does to a sky with Planck's noise:** texture with noise under SMICA's mask, by F
   from the reply's kind under SMICA's mask: the share with a marginalised A− of at least 8.46 (13% if the calibration
   held for such a sky).
4. **Direction by direction**, the spread of the slopes at (0.01, 0.02) over Planck's skies against over ours: where
   Planck's noise is uneven over the sky, it shows here.

It runs after the first part's slopes, when all 100 realizations are fetched.

### What the first part found (added 2026-12-02)

The look was made from a clean tree at dea6699 (`docs/data/hawking/h1/look.json` and `look.log`; the slopes' log and
record beside them). The slopes' record names 17d9f25, not f9a8f2d where the run was started: the governor held the
process at its start while that commit was made, and it changed only the look, so the slopes' code is the same at
both. 200 skies of each kind, on building seeds; it claims nothing.

**The statistic behaves as it should:** the mean of A+ and A− is 1.644 in every kind and every reading (π²/6 = 1.645).

**1. No reading of the direction rule reproduces all the reply's published numbers.** In the reply's own setting
(SMICA's mask, skies without noise), with F made from the same skies, as the reply did:

| reading of the rule | directions | marginalised A− ≥ 8.46 | its 87% quantile | A−(0.01, 0.02) ≥ 8.46 | A−(0.01, 0.03) ≥ 6.25 | top-30 nearest neighbour, rad |
|---|---|---|---|---|---|---|
| as written (disc ≤ 99% masked) | 49,152 | 0 of 200 | 3.21 | 0 | 0 | 0.19 ± 0.02 |
| disc ≤ 50% masked | 46,675 | 0 | 3.26 | 0 | 0 | 0.19 ± 0.02 |
| disc ≤ 10% masked | 26,999 | 0 | 3.84 | 0 | 0 | 0.23 ± 0.03 |
| disc ≤ 2% masked | 18,705 | 3.0% | 6.47 | 0 | 0.5% | 0.23 ± 0.03 |
| the other reading (≤ 1%) | 15,906 | 3.0% | 7.04 | 0 | 0 | 0.21 ± 0.03 |
| **the reply, 1,000 skies** | not stated | **13%** | **8.46** | **0** | **0** | **0.20 ± 0.03** |

The tail of the marginalised statistic grows as the number of directions falls, since each direction weighs b/N_dir:
under the common mask its 87% quantile goes from 3.2 at 49,152 directions to 7.4 at 13,875 and 11.1 at 6,998, where
a third of the skies reach 8.46. On that trend the reply's 13% would need about 9,000 to 12,000 directions, fewer than
any reading keeps under SMICA's mask, and there the claim's two annuli alone pass 8.46 and 6.25 in 1.5% and 5% of
skies, where the reply found none of 1,000. The readings that match the reply's annulus-by-annulus numbers and its
clustering (all but the last row's tail) put its 13% at 0 to 3%. So the reply did something its paper does not say:
another set of directions, or another estimate of F. Its numbers for the real sky (A− = 8.46, a PTE of 13%) belong to
that pipeline and cannot be carried to another reading of it. Finding the reply's code may settle which.

**2. Noise changes nothing**, judged fairly: ours with noise, by its own F, matches the reply's kind under the common
mask at every reading (87% quantiles within 0.1).

**3. Making F from the same skies it judges changes nothing beyond sampling:** F from the other half gives 87%
quantiles within 0.6 of the whole's, either way round.

**4. Calibrating on skies without noise biases the rule as written (question 6).** Our skies with noise judged by the
reply's kind's F: under the rule as written the mean of A rises from 1.645 to 1.89 and the 87% quantile of the
marginalised A− from 3.2 to 3.6; from the 10% reading on there is no bias (mean 1.63 to 1.65). Annuli the mask cuts
hold few pixels, and there noise counts.

**5. Under the rule as written the statistic is a test of the mask's edges.** All 30 of each sky's most significant
points have annuli the mask cuts, at both masks, where 28% (SMICA's mask) and 70% (common mask) of all directions'
annuli at (0.01, 0.02) are cut. Under the other reading of SMICA's mask, 6% of the top points, against 5% of all. The
spread of the slopes shows it too: σ at (0.01, 0.02) over all directions is 79,000 µK/rad under SMICA's mask, from
slivers of sky its holes leave, against 6,000 under the common mask.

**6. For H2.** H2 has to state its own direction rule, make its null with exactly that rule, and read the real sky
with it; the published 8.46 and 13% cannot serve as a check of this implementation. A rule that keeps cut annuli out
makes the test about the sky rather than the mask, and with it noise matters little. Two hundred skies resolve the
marginalised statistic's tail to about one sky in a hundred; a registered PTE wants a thousand or more for the null,
with F made from a separate set.

The second part (D30, Planck's skies) is running: realizations 0 to 14 done at 08:56.

*Corrected 2026-12-02, minutes after it was written:* in point 1, "there the claim's two annuli alone pass 8.46 and
6.25 in 1.5% and 5% of skies" is the common mask's other reading, at 6,998 directions; at 13,875 directions it is 0 and
1%. Between those, where the trend would put the reply's 13%, the claim's two annuli pass in up to 1.5% and 5% of
skies, which for 1,000 skies is up to 15 and 50, where the reply found none.

### What the second part found (added 2026-12-02)

Made from a clean tree at 706a27c (`docs/data/hawking/h1b/look.json` and `look.log`; the slopes at dea6699, their log
and record beside them). All 100 realizations' 200 files had the SHA-256 recorded when first fetched. 100 of Planck's
skies, judged by F from the first part's 200; a look, it claims nothing.

**1. Planck's skies have a heavier tail than ours.** Texture with noise under the common mask, judged by F from ours:
the share of Planck's skies above ours' own 95% quantile of the marginalised A− is 9 to 15% under every reading of the
rule (5% if alike), and above ours' 99% quantile 0 to 4% (1% if alike). In the quantiles: under the other reading,
Planck's 95% and 99% are 15.6 and 25.7 against ours' 12.7 and 19.2; under discs at most 10% masked, 7.2 and 8.2
against 5.8 and 7.6. The medians agree (within 0.5), and so does the spread of the slopes direction by direction (the
ratio Planck's over ours at (0.01, 0.02) has median 0.994, and 80% of directions lie within 0.89 to 1.11, as sampling
100 and 200 skies would give). So it is the far tail that differs, not the size of the slopes. With 100 skies, about
10 above a quantile that should hold 5 is unlikely by chance but not beyond doubt; the readings share the same skies.

**2. It is the texture, not the noise.** Planck's texture alone, judged by F from ours without noise: 5 to 13% above
ours' 95% quantile, the same pattern. Planck's texture is lensed and made through the mission's processing; ours is
a Gaussian sky with the lensed spectrum. Which of those differences makes the tail heavier, this look cannot say.

**3. The reply's calibration, on a sky with Planck's noise.** Under SMICA's mask, by F from the reply's kind: as
written, 24% of Planck's skies lie above the reply's kind's 95% quantile (both the noise at cut annuli, as D29 found,
and the texture); under the other reading, 9%, and 8% reach 8.46 against the reply's kind's 3%.

**4. What it means.** A null made of Gaussian skies, ours or the reply's, makes a sky look more unusual for this
statistic than it is: a value at ours' 95% point is at about Planck's 85 to 90%. For H2 the null should be Planck's
own skies, and fresh ones: texture realizations 300 to 999 are unspent. It also means the reply's 13%, made on
Gaussian skies, would if anything grow with Planck's: the claim does not gain from more realistic skies.

## D31 — Hawking points H2: the preregistration, drafted for the owner's go

**Date:** 2026-12-02  
**Why:** the owner's word after H1 ("Yes draft"), on the recommendation that followed D30.

`docs/prereg/hawking-h2.md`, a draft; nothing is fetched or run until he agrees it. Two steps, each ending with his go:
H2a builds the null from Planck's 700 unspent texture realizations (300 to 999) with this project's noise (seeds
85,001 to 85,700), and checks it (N1: the mean of A± between 1.60 and 1.69); H2b reads the real sky once with the
frozen code. SMICA 2018 at full resolution, the common mask, the 22,002 directions whose 0.08 rad disc is at least 99%
kept, annuli at least 90% kept. The primary test is the marginalised A− (the reply's reading); the claim's statistic
(the larger A− at its two annuli) is judged beside it by the same bands: an excess at p ≤ 0.003, a hint up to 0.05,
none above. The top points, their checks in the other maps, and the reply's setting repeated are reported, deciding
nothing. The seeds and realizations are entered in the ledger as claimed by the draft, unused.

**The owner's answer, 2026-12-03:** "Agree on the directions rule and let's go 0.05". So the preregistration is agreed,
with one threshold at 0.05 where the draft had two (§7, edited to say so, with the date): p ≤ 0.05, this test finds an
excess; above, none; the p itself is reported beside the conventional 3σ. H2a goes ahead: Planck's texture
realizations 300 to 999 are fetched (`scripts/fetch_sims.sh` gains a texture-only option), and the null's code is
built and given its small test before the null is made.

*H2a under way, 2026-12-03.* Planck's texture realizations 300 to 999 are being fetched (about 1.8 minutes each, so
about 21 hours), and the null is made as they arrive (`experiments/hawking2.py`, unit with the governor), from a clean
tree at d8cfcdc. It was started once before, at 696bc1f, and stopped within two minutes, before any direction or null
sky was made, because I edited the script while its first step ran; the read's code (H2b) was then finished, given its
small test on stand-ins that read nothing real, and committed, and the null started again. The rule gave exactly the
22,002 directions the preregistration states.

*Amendment 1 to H2's preregistration, 2026-12-04, before the null was checked:* ESA's archive refuses realization 970
(HTTP 401, every try, while its neighbours come whole), and no unspent realization can stand in, so the null is the
699 others, with p's denominator 700 (`docs/prereg/hawking-h2.md`, amendment 1). The null stopped while waiting for it,
the script was made to skip it, and the null started again for the last 29. The other 699 files are complete, with
their SHA-256 recorded.

### What H2a found (added 2026-12-04)

The null is made and checked (`docs/data/hawking/h2/`, as it came out): 699 of Planck's skies, each judged by F from
the other 698. **N1 holds:** the mean of A+ is 1.6450 and of A− 1.6451, against 1.60 to 1.69. The null's marginalised
A− has median 4.36 and 95% point 7.13: the real sky would need more than that for p ≤ 0.05. The null's description
string in `null.json` predates amendment 1 and says 700; its numbers are the 699's.

**The freeze** (`docs/freeze-hawking.md`): the code at 84bf1a7 and the null's digest, and everything the read does,
written down. The stage stops here for the owner's go before the real sky is read.

**The owner's answer, 2026-12-04:** "Yes". So H2b goes ahead: the real sky is read once by the frozen code
(`docs/freeze-hawking.md`), and its result committed as it comes out, before anything else.

## D32 — Hawking points H2b: the real sky, read once

**Date:** 2026-12-04  
**Why:** the owner's go (D31, his answer).

Read once by the frozen code at 84bf1a7 from a clean tree at 4178aaf (`docs/data/hawking/h2/result.json` and
`read.log`, committed as they came out at 83dc527), with every map's SHA-256 matching `data/SOURCES.tsv` and the null's
digest matching the freeze.

**A correction to the result's record, made before anything else was written about it.** In `result.json` the block
"the decision" has the key "its p" twice, one for each statistic, so the second (the claim's statistic's, 0.0014)
overwrote the first. The marginalised A−'s p is 0.0057: the log written by the same run says so (`read.log`), and
recounting from the committed files gives the same: 3 of the 699 null skies have a marginalised A− of at least the real
sky's 11.335 (`null-statistics.npz`), so p = 4/700. The code is left as it was frozen; this note is the record.

### What it found

**The primary test: this test finds an excess of hot-centred annuli on the real sky.** The marginalised A− is 11.34;
3 of 699 of Planck's skies reach it (the null's largest are 10.26, 10.86, 13.04, 14.83 and 16.43); p = 0.0057, below the
agreed 0.05. That is about 2.5σ one-sided, short of the conventional 3σ (0.0027).

**The claim's reading: an excess, with its caveat.** The larger A− at the claim's two annuli is 8.32 (8.32 at
(0.01, 0.02), 7.67 at (0.01, 0.03)); none of the 699 skies reach it (their largest 8.12), so p = 0.0014, the floor. The
claim chose these annuli on this sky, so this repeats its test on a better null rather than escaping its choice.

**Reported, deciding nothing:**

- **Hot centres only.** The marginalised A+ (cold centres) is 6.42, p = 0.097: nothing unusual. So the excess is not a
  heavier tail in general, which a null too light in both tails would give; it is on the side the claim says.
- **Where it is.** The annuli beyond the null are the small ones, outer edges at 0.04 rad (2.3°) or less: (0.005, 0.03)
  11.34, (0.01, 0.02) 8.32, (0.01, 0.03) 7.67, (0, 0.04) 7.60, each p = 0.0014; (0.015, 0.01) and (0.015, 0.02) p 0.009
  and 0.013. Every annulus reaching 0.05 rad or more is ordinary in A−.
- **The points are the papers' points.** The most significant are at (θ, φ) = (0.204, 2.405), l, b = 137.8°, 78.3°
  (normalised slope −5.36 at (0.01, 0.03), −4.76 at (0.005, 0.03)), and (2.219, 0.012), l, b = 0.7°, −37.2° (−4.77 at
  (0.01, 0.02)): the two both papers name. Next: l, b = 132.2°, −22.7°, 3.2°, −79.8°, 244.7°, 25.3°. At (0.01, 0.03)
  no null sky's lowest normalised slope is as low as the real sky's −5.36; at (0.005, 0.03) and (0.01, 0.02), 2.0% and
  2.3% are lower.
- **The checks say the two named points are the microwave background.** At both, the slope in NILC, SEVEM and
  Commander, in each half of the mission, and at 70, 143 and 217 GHz agrees with SMICA's to within 1.9 spreads of that
  map's difference, mostly within 1. Two of the lesser points do not agree everywhere: l, b = 106.2°, −31.4° (fifth
  at (0.01, 0.02)) differs at all three frequencies by 2.0 to 3.2 spreads and in NILC by 2.8, a sign of something other
  than the background there; l, b = 132.2°, −22.7° differs between the halves (second half −2.8).
- **The reply's setting, repeated** (SMICA's mask, F from H1's 200 skies of its kind): under its other reading,
  A−(0.01, 0.02) is 8.44 against the reply's 8.46, its two strongest points the same two; but A−(0.01, 0.03) is 9.86
  against its 6.25. As written (every direction) it gives 1.22 and 2.53, and its strongest points are elsewhere. So the
  reply's pipeline was close to the other reading, at least at (0.01, 0.02); the rest stays unexplained. (The normalised
  slopes in this part, −0.18 and −0.16, are over a spread inflated by the slivers of SMICA's mask (D29) and mean
  nothing.)

### What it means, and what it does not

By the rule agreed before the sky was read, this test finds an excess of small, hot-centred discs, at p = 0.0057, on
Planck's own simulated skies as the null, allowing for all 52 annuli. That is stronger than the reply's 87%, and
weaker than the claim's 99.98%, which did not allow for the annuli tried. The excess is carried by the very points
both papers found, and those points are the microwave background by every independent map.

It does not say why. As the preregistration put it, an excess says the sky is unusual for this statistic, not that
Hawking points exist. What remains open: chance at about 1 in 175 (the sky has been searched for many things, by these
papers and others); a null still not realistic enough at these scales (Planck's skies are a lensed Gaussian sky through
the mission's processing; anything the real sky has at half a degree to two degrees that they lack would show here,
and the null's hot and cold tails are both checked only through A+); or something physical. Each of those can be looked
at without moving this result, which stands as registered.

*Clarified the same day:* in the last paragraph, "the null's hot and cold tails are both checked only through A+" means
that the real sky's ordinary A+ is the only sign this run gives that the null's tails are right, and it speaks for the
cold side only; nothing in it checks the null's hot side independently of the result.

## D33 — Hawking points: robustness looks after H2b

**Date:** 2026-12-04  
**Why:** the owner's word after D32: "Continue with the robustness checks".

**Written before they are made. They are looks, outside the registration, and claim nothing; D32's result stands as
registered whatever they show.** They read the real sky again, by the owner's word, as D19 and D21 did after stage 7.
`experiments/hawking_looks.py`; outputs in `docs/data/hawking/looks/`.

- **R1. Without the strongest spots.** In the real sky and in each of the 699 null skies alike (a fair removal: taking
  spots from the real sky alone would lower its statistic by construction), the k strongest spots are taken away, one
  at a time: the direction with the most negative normalised slope at any annulus, and every direction within 0.08 rad
  of it (the reach of the annuli). For k = 0 (which must give back D32's 11.34 and p = 0.0057), 1, 2, 3 and 5: the
  marginalised A− and its p against the null treated the same way. The reply found about a third of the signal in the
  top points; this asks whether anything is left without them.
- **R2. Planck's own noise.** Planck's texture realizations 0 to 99 (spent; on disk since H1) twice: with Planck's own
  noise realizations 0 to 99, and with this project's noise (building seeds 7,301 to 7,400). Both sets, and the real
  sky, judged by F from the H2 null. If skies with Planck's noise reach higher marginalised A− than skies with ours, the
  H2 null is too light and D32's p too small; the share of each set above the H2 null's 95% and 99% points says.
- **R3. The claim's resolution, and its map.** Everything brought to a Gaussian of 14′ over the whole sky before
  masking (the 70 GHz beam is about 13′): 200 of the H2 null skies (realizations 300 to 499, their own noise), SMICA,
  and Planck's 70 GHz map, the claim's. Each null sky judged by F from the other 199, the two real maps by F from all
  200. Does the excess hold at the claim's resolution, and does the claim's map show it too? (The 70 GHz map has more
  noise and foreground than SMICA, which this null does not model; that is said with its number.)
- **R4. The null in the bulk.** Annulus by annulus, the real sky's spread, skewness and excess kurtosis of its slopes
  over the 22,002 directions, each placed among the 699 null skies' own. If the real sky's slopes are broader, or
  skewed towards hot centres in the bulk and not only in the tail, the null is unlike it there.

*Added 2026-12-04, while R3 runs, before it is made:* **R2b.** R2 found Planck's realizations 0 to 99 a little heavier
than the H2 null (300 to 999), in both its sets alike; D30's finding that Planck's skies are heavier than Gaussian ones
rested on the same 0 to 99. So: H1's 200 Gaussian skies with this project's noise ("ours, common mask", D29), at the
same 22,002 directions, judged by F from the H2 null: the share above the H2 null's 95% and 99% points, and the mean A±.
If they sit like the null, D30's difference was those 100 realizations, not Gaussian against Planck. From slopes
already made; nothing new is read.

### What the looks found, R3 still running (added 2026-12-04)

As they came out, in `docs/data/hawking/looks/`. The real sky's slopes made again give back D32's marginalised A−
exactly (11.335075776).

**R1. The excess is not two spots.** Taking the k strongest spots away from the real sky and from every null sky alike:

| spots taken away | the real sky's marginalised A− | p, every sky alike | p, the real sky alone (the reply's way) |
|---|---|---|---|
| 0 | 11.34 | 0.0057 | 0.0057 |
| 1: l, b = 137.8°, 78.3° | 9.25 | 0.0029 | 0.014 |
| 2: and 0.7°, −37.2° | 7.61 | 0.0043 | 0.033 |
| 3: and 3.2°, −79.8° | 7.08 | 0.0029 | 0.056 |
| 5: and 132.2°, −22.7°; 263.0°, 16.3° | 5.34 | 0.0071 | 0.24 |

Rank by rank, the real sky's strongest hot-centred spots are each a little stronger than a sky of the null has. Taking
them from the real sky alone makes it look ordinary by the fifth; that is the unfair comparison, and why the reply
found much of the signal in its top points.

**R4. In the bulk the real sky is like the null.** At every annulus the spread of its slopes is within about 1% of
the null's median, and its skewness and kurtosis lie within the null's range. At three small annuli the spread is a
little wider than most null skies' ((0.01, 0.02): 1.3% wider, 0.3% of null skies wider still; (0.03, 0.01), 1.4%;
(0, 0.03), 4.6%). A wider spread would raise both tails; A+ is ordinary there.

**R2. Noise is not it.** Planck's texture realizations 0 to 99 with Planck's own noise and with this project's give the
same: mean A+ 1.613, A− 1.714 and 1.718; 11% and 3% above the H2 null's 95% and 99% points; the real sky's p against
each set of 100, 0.020. Those realizations sit a little heavier than the H2 null (300 to 999), whose own blocks of 100
range from 2 to 8% above its 95% point, mean A− 1.61 to 1.69.

**R2b. Gaussian skies** (H1's 200 with this project's noise) judged by the H2 null's F: 8.5% and 2.5% above its 95%
and 99% points, mean A+ 1.71, A− 1.69; the real sky's p against them, 0.015.

**So far:** against every null tried the real sky's p is below 0.05: 0.0057 against the registered null, 0.020 against
Planck's 0 to 99, 0.015 against Gaussian skies; Planck's 0 to 99, judged exactly as the real sky is, pooled with the
registered null, 4 of 799 at least as high (p about 0.006). The registered null gives the smallest p. The strength is
about 2 to 2.5σ, depending on the null; the excess itself holds in every one.

*A correction to D30, 2026-12-04 (from R2b):* D30 read a difference between two kinds of sky as one kind's heavier
tail. Judged by an F made from another kind, any sky looks heavier: Gaussian skies judged by F from Planck's 300 to 999
also sit above the 95% point 8.5% of the time, and Planck's 0 to 99 sit heavier than their 300 to 999 (11%). D30
showed that the kinds differ, not that Planck's are heavier, and its point 4, that a Gaussian null makes a sky look
more unusual than it is, is not established: against Gaussian skies the real sky's p (0.015) is larger than against
the registered null (0.0057). H2's choice of Planck's skies stands on their being made as the real sky is, not on
D30's reading.

**R3. At the claim's resolution, and in the claim's map, the excess is there** (added 2026-12-04; `r3-blur.json`,
committed as it came out). Everything brought to a 14′ Gaussian; 200 of the H2 null skies at 14′, each judged by F from
the other 199 (their mean A+ and A− 1.646 and 1.645; marginalised A− 95% and 99% points 6.94 and 9.83):

| map at 14′ | marginalised A− | p | the claim's statistic | p | marginalised A+ | p |
|---|---|---|---|---|---|---|
| SMICA | 10.93 | 0.005 | 9.52 | 0.005 | 6.32 | 0.11 |
| Planck's 70 GHz map (the claim's) | 11.44 | 0.005 | 9.72 | 0.005 | 6.49 | 0.10 |

0.005 is the floor with 200 skies: none of them reach either map's values. Both at (0.005, 0.03), as at full
resolution. The cold side is ordinary in both. The 70 GHz map has more noise and foreground than SMICA, which this null
does not model; that its numbers are a little higher, not lower, says the excess is not SMICA's. The look's record
shows the tree as not clean: the looks' own earlier outputs lay uncommitted in `docs/data/hawking/looks/` when R3
began; the code was 126feba's, unchanged since.

### The looks together

Against every null tried, the real sky's excess of hot-centred annuli holds below 0.05: 0.0057 against the registered
null, 0.015 against Gaussian skies, 0.020 against Planck's 0 to 99, and beyond all 200 skies at 14′, in SMICA and in
the claim's 70 GHz map alike. It is not carried by two spots (R1), not made by the noise (R2), not a broader sky in the
bulk (R4), and not on the cold side. Its strength depends on the null, about 2 to 2.5σ. None of this says what makes it.

## D34 — Hawking points H3: the profile of the strongest discs

**Date:** 2026-12-04  
**Why:** the owner's answer after D33, "All three": H3, the write-up, and the merge (`hawking` merged into main at
c988108).

**Written before it is made. A look, outside any registration; it claims nothing, and D32 stands whatever it shows.**
It reads the real sky again, by the owner's word. `experiments/hawking3.py`.

The claim describes Hawking points only as discs whose temperature rises towards the centre, never more than 0.08 rad
across; it gives no profile to test. So the question is put against the null: **are the real sky's strongest
hot-centred spots ordinary hot spots of the microwave background that happen to be a little strong, or do they have a
shape of their own?**

- **The spots:** in each sky, the ten strongest, chosen as in R1 (D33): the direction with the most negative
  normalised slope at any annulus, then every direction within 0.08 rad of it set aside, and so on.
- **The profile:** around each spot, the mean temperature of the kept pixels in rings 0.0025 rad wide out to 0.1 rad,
  less the mean of the ring from 0.08 to 0.1 rad (its local background).
- **The null:** 200 of the H2 null skies (realizations 300 to 499, with their own noise, as in R3), their spots chosen
  from their slopes already made, their maps made again.
- **Reported:** for each rank, the real spot's profile beside the null's at that rank (median and 5% to 95%); for each
  spot, its central excess (within 0.005 rad), the radius where it falls to half of that, and where it meets its
  background; and its shape (the profile over its central excess) against the null spots of nearly the same strength
  (within 0.25 of its strongest normalised slope), pooled over the 200 skies' ten each, with how many there are.

If the real spots' shapes lie within the matched null spots', the excess is in how many strong hot spots the sky has,
not in a kind of spot the background does not make.

### What H3 found (added 2026-12-05)

Made from a clean tree at 5b6c12d (`docs/data/hawking/h3/profiles.json` and `h3.log`, committed as they came out).
200 null skies; a look, it claims nothing.

**The real sky's strongest spots are ordinary hot spots of the background, only a little stronger.**

- **Stronger at every rank.** The real sky's spots at ranks 1 to 10 have strongest normalised slopes −5.36, −4.77,
  −4.66, −4.58, −4.32, −4.29, −4.28, −4.24, −4.23 and −4.22, each beyond the null's median at that rank (−4.75, −4.55,
  −4.43, −4.36, −4.30, −4.25, −4.21, −4.18, −4.16, −4.13). The share of null skies stronger at the same rank is 1%, 10%,
  6% and 4% for the first four, and 10% to 46% for the rest: R1's finding, spot by spot.
- **Shaped like the null's spots of the same strength.** Each profile, over its own central excess, against the null
  spots within 0.25 of its strength (22 for the strongest, 315 to 1,621 for the others): the share of those further from
  their median shape than the real spot is 0.45, 0.39, 0.46, 0.89, 0.59, 0.07, 0.24, 0.80, 0.80 and 0.50. None is
  outside.
- **Sized like them.** The four strongest meet their background at 0.029 rad (1.6°) each, against the null's medians of
  0.025 to 0.029 at those ranks (5% to 95%: about 0.001 to 0.07); half of their central excess is reached at 0.019 to
  0.026 rad, the null's medians 0.011 to 0.014 within a 5% to 95% range of about 0.001 to 0.05. So they are discs about
  3.3° across, within the claim's "never more than 0.08 rad", as ordinary hot spots at these ranks are.
- **Central temperatures ordinary:** 102, 88, 80 and 202 µK for the four strongest, against the null's medians of 82
  to 117 µK at those ranks. Two of the ten (ranks 5 and 6) have no hot centre (−125 and 7 µK): their negative slope lies
  in a ring off the centre, as in some of the null's spots too.

So the excess D32 found is in how strong the sky's strongest hot spots are, rank after rank, not in a kind of spot the
simulations do not make. That is what a little more power in such spots, or chance, would give; whether Hawking points
would look any different from ordinary hot spots, the claim does not say.

## D35 — Hawking points: a caveat the record should have said plainly

**Date:** 2026-12-05  
**Why:** the summary after H3 (the owner's answer: "go with your recommendations").

The test in D32 was preregistered: every choice of this project's was fixed before the real sky was read. But the
statistic itself was not this project's choice. The claim built it (the slope over annuli, and the tail measure the
reply then used) from people who had already looked at this sky, in WMAP's maps and Planck's, and its two annuli were
chosen on it. No later test of the same statistic on the same sky can undo that choice; only another statistic or
another sky can. So D32's p = 0.0057 is a fair answer to "is this sky unusual for this statistic", but it is not the
probability of the excess arising by chance among all the statistics that could have been tried. That leans the
reading towards chance, beside the other two (something the simulations lack, something physical), and should be said
with the number wherever it is quoted. It changes no result.

## D36 — Hawking points: polarisation around the strongest spots

**Date:** 2026-12-05  
**Why:** the owner's answer, "go with your recommendations": after D35, the polarisation of the strongest spots.

**Written before it is made. A look, outside any registration; it claims nothing.** It reads the real sky's
polarisation, by the owner's word. `experiments/hawking_pol.py`.

**The question.** A hot spot of the microwave background made at last scattering carries a known pattern in
polarisation: rings of radial and tangential polarisation about it, whose strength follows the hot spot's. Something
that raised the temperature later, or a foreground, would not. H3 found the real sky's strongest spots ordinary in
temperature, only stronger. **Do they carry the polarisation an ordinary spot of that strength carries?**

- **The spots:** H3's (D34): the real sky's ten strongest, and the ten strongest in each of 200 null skies
  (realizations 300 to 499).
- **The profile:** about each spot, the mean radial polarisation Q_r (the Stokes Q measured against the line from the
  spot's centre) in rings 0.0025 rad wide out to 0.1 rad, over the pixels the polarisation common mask keeps; and U_r,
  the part at 45°, which a pattern of this kind does not have.
- **The skies:** the real sky's SMICA Q and U. Each null sky's Q and U are its own texture realization's, with
  Planck's noise realization r − 300 for r up to 399 and r − 400 above (realizations 0 to 99, spent; each noise
  realization serves two null skies). This project has no noise of its own in polarisation.
- **Reported:** for each real spot, its amplitude on the template made from the null spots of nearly the same strength
  (within 0.25, as in H3): the profile projected on their mean profile out to 0.06 rad, each null spot projected on the
  mean of the others, and the share of them below the real one. For the four and the ten strongest together, the mean
  amplitude against the same mean drawn from matched null spots. An ordinary spot gives about 1; a spot whose
  temperature is not from last scattering, about 0.

The method is checked first on a made-up sky: a symmetric pattern in temperature and E polarisation placed at a known
direction, whose radial profile must come back and whose U_r must be nothing.

### What it found (added 2026-12-05)

Made from a clean tree at dcd2351 (`docs/data/hawking/pol/profiles.json` and `pol.log`, committed as they came out;
the method's check on a made-up sky in `test.json`). **The look has too little power to answer its question.**

- **The signal is far below the noise.** The mean radial polarisation of the null spots matched to each real spot
  peaks at 0.1 to 0.9 µK (0.1 µK where over 1,500 spots are matched; more for the strongest, where only 22 are and the
  mean is noisier), while a single spot's profile scatters by about 1.3 µK per ring. So a single matched null spot's
  amplitude on its template spreads from about −15 to +15 at 5% to 95% (−4.3 to +3.3 for the strongest), where an
  ordinary spot should give 1 and a spot with no polarisation 0.
- **The real spots lie within the matched null spots' spread,** every one: shares at or below them 0.64, 0.65, 0.83,
  0.76, 0.22, 0.97, 0.03, 0.98, 0.21 and 0.32 for ranks 1 to 10. Together, the four strongest have a mean amplitude of
  3.93 and the ten 2.18, above 90% and 75% of means drawn from matched null spots, whose 5% to 95% spans −4.2 to 4.9.
  Their U_r is noise (0.7 to 1.7 µK per ring, the null's median 1.0).
- So the polarisation neither confirms that the strongest spots are ordinary spots from last scattering nor says they
  are not: with SMICA's polarisation noise, an amplitude of 1 and one of 0 cannot be told apart, for one spot or for ten.
  A polarisation map several times quieter would be needed. This look closes without a reading.

## D37 — Tidying up after the Hawking points work

**Date:** 2026-12-05  
**Why:** the owner's word: "merge and deploy, merge hawking-pol, then tidy up". The site's caveat (lattice-lab #16) is
merged and deployed, and `hawking-pol` merged (D36).

- **Planck's simulated skies deleted.** The 899 files on the external drive (506 GB): realizations 0 to 99, texture and
  noise, used by H1's second part and the looks; and texture realizations 300 to 999 but 970, the H2 null. Their list,
  with every file's SHA-256, stays beside where they were (`/media/michael/expansion/cmb-collisions-sims/raw/SOURCES.tsv`),
  and the 699 the registered null used are listed in `docs/data/hawking/h2/planck-sources.tsv`; any of them can be
  fetched again from ESA's archive and checked.
- **The small tests' folders deleted** (`hawking1-smoke`, `hawking1b-smoke`, `hawking2-smoke`).
- **The merged branches `hawking`, `hawking-h3` and `hawking-pol` deleted,** here and on GitHub; their commits are on
  main. The older stage branches are kept, as before.
- **Kept:** every result; the H2 null's slopes (3 GB, their digest frozen in `docs/freeze-hawking.md`); H1's slopes,
  which the read's report of the reply's setting used (their digest is in H2b's result); the looks' and H3's arrays;
  and everything D23 kept.

## D38 — Hawking points: the account, and fresh simulated skies

**Date:** 2026-12-05  
**Why:** the owner's answer, "yes, do 1 and 2": close the Hawking points work with an account, and find out what
Planck's fourth release offers, since every one of Planck's 2018 simulated skies is now spent.

- **The account** (`docs/account-hawking.md`): the work as one story, from the question to what Planck's data can and
  cannot settle, with what went wrong on the way. It changes no result.

### What Planck's fourth release offers (added 2026-12-05)

Read from the NPIPE paper (Planck intermediate results LVII, arXiv 2007.04997, §5 and §4.1), the Planck Legacy
Archive's wiki (its "Simulation data" page, the 2020 NPIPE section, read raw), NERSC's public PR4 portal
(`portal.nersc.gov/cfs/cmb/planck2020/`) and the CMB-S4 data portal's PR4 page. ESA's archive itself was down for
maintenance all afternoon (every request, even for a 2018 file known to exist, answered 503), so nothing was fetched
from it and its listings could not be checked.

- **Maps, public.** PR4's frequency maps, all nine frequencies (Nside 1024 for 30 to 70 GHz, 2048 above), with
  half-ring and year or A/B splits, are on NERSC's public portal (1.9 GB each at 100 to 353 GHz) and the CMB-S4 mirror.
  Cleaned CMB maps exist only from SEVEM and Commander; there is no SMICA or NILC map for PR4. There are no half-mission
  maps ("not feasible", §4.1.5).
- **Simulated skies.** 600 end-to-end realizations, CMB, foregrounds (one realization) and noise through the NPIPE
  processing; the whole set only at NERSC, for users with an account there. 100 of them (0200 to 0299) are on ESA's
  archive, with "matching SEVEM-processed CMB and noise maps" and simulated Commander CMB maps (the wiki; not yet
  checked against the archive's listing, which was down).
- **Their CMB is not new.** "The CMB realizations are the FFP10 simulations used in PR3" (§5); "the simulated CMB is the
  same as used in PR3 simulations" (the wiki). Neither says which FFP10 realization each uses, but it does not matter
  here: this project has looked at every one of FFP10's 1,000 texture realizations (0 to 299 in stage 4b, 300 to 999
  but 970 in H2; 970 the archive would not give), so every PR4 simulated sky shares its CMB with a spent one. PR4 brings
  fresh noise and processing, not fresh skies.

**So** Planck offers no fresh realistic skies for a registered test. They have to be made: lensed CMB realizations from
this project's own seeds (an unlensed sky lensed by a simulated lensing potential, as FFP10's were made), with SMICA's
blur and the measured noise, checked against FFP10's spent realizations before any registered use. That is the next
step to put to the owner.

## D39 — Fresh realistic skies, then Penrose's low-variance rings: the plan, drafted for the owner's go

**Date:** 2026-12-05  
**Why:** the owner's answer after D38: "yes, draft the plan".

`docs/plan-fresh-skies.md`, a draft; nothing is built until he agrees it. Planck's simulated skies are all spent here
and its fourth release reuses them (D38), and this project's Gaussian skies are not realistic enough for statistics that
read the shape of small spots (D30, D33). So: S0 builds a generator of lensed skies (an unlensed sky lensed by a
simulated lensing potential, with lenspyx, from this project's seeds; temperature and E) with noise that varies over
the sky as the real map's does; S1 tests, registered, that its skies are like Planck's (spectrum, one-point statistics,
stage 0's likeness check, the Hawking statistic's null, the noise); S2, optional, looks at whether more lensing gives
the Hawking excess; then a plan of its own for Penrose's low-variance rings. All on this machine; about 100 spent
Planck realizations fetched again for S1.

**The owner's answer, 2026-12-05:** "Agree, look at s2". So the plan is agreed with S2 in: S0 is built first; S1's
preregistration comes to him for its go; S2, a look, can run once S0 stands, since it compares the generator's skies
with more lensing and without, from the same seeds, against the real sky's number already read.

## D40 — S0: the generator of lensed skies, written before it is built

**Date:** 2026-12-05  
**Why:** the plan agreed (D39).

**Written before it is built; it claims nothing.** `cmb_analysis/lensed.py`, with lenspyx 2.0.52 and ducc0 0.42.0
(a new optional group, `skies`, with CAMB 1.6.1), always on one thread so that a seed gives the same bits.

- **Spectra** from CAMB for two cosmologies: FFP10's (the NPIPE paper's table 6: h = 0.6701904, ω_b = 0.02216571,
  ω_c = 0.1202944, τ = 0.06018107, A_s = 2.119631 × 10⁻⁹, n_s = 0.9636852; scalar only) and this project's model
  (Planck 2018's best fit, as `experiments/polar0.py` already sets it). Unlensed TT, EE, TE, the lensing potential and
  its correlation with T and E, to multipole 5,120.
- **The sky.** T, E and the potential drawn together, correlated, from a new named stream ("lensed sky"); the
  potential's deflection made and the sky lensed onto a Gauss–Legendre grid, where its waves to multipole 4,096 are
  read exactly; then SMICA's blur and the full grid's pixels applied, and the map made at Nside 2048, as this project's
  other full-resolution skies are. A lensing amplitude can scale the potential (for S2: the potential times √A_L).
- **The noise,** in two kinds: even, as before (the measured spectrum, stream "noise by multipole"); and uneven, the
  same field multiplied by a map of how the real noise's strength varies over the sky, measured from SMICA's
  half-mission difference (its square, smoothed with a 2° beam, kept at Nside 256), normalised so the noise's average
  strength is unchanged. Polarisation noise is not built in S0.
- **Tests.** The same seed gives the same bits; at a small size, the mean spectrum of many skies comes back to CAMB's
  lensed spectrum, and differs from the unlensed one where lensing should move it (peaks lowered, troughs raised);
  scaling the potential by zero gives the unlensed sky; the uneven noise's strength map comes back. And one
  full-size sky is timed.

### What S0 built (added 2026-12-05)

`cmb_analysis/lensed.py`, `experiments/fresh_skies.py`, `tests/test_lensed.py` (5 tests; the whole suite, 122, passes),
and the noise's unevenness map, `cmb_analysis/inputs/noise_unevenness_256.npy`.

- **The tests hold.** A seed gives the same bits; a vanishing potential gives back the unlensed sky to 1 part in 10⁶;
  the drawn T, E and potential have CAMB's spectra (each multipole by its number of modes, within 3%) and TE's
  correlation; over 24 skies at a small size, lensed minus unlensed from the same seeds agrees with CAMB's in sign and
  to within 35% in every band from multipole 250 to 600 where lensing moves the spectrum by 0.3% or more, and the
  lensed spectrum with CAMB's to within 2%; uneven noise is the even noise times the unevenness. (A first form of the
  correlation test summed each spectrum unweighted, so the few lowest multipoles ruled it, and failed one sky by 5% at
  the potential; it was the test, not the draw, and it now weighs each multipole by its modes.)
- **The noise's unevenness.** Over the kept sky its strength runs from 0.30 to 2.07 of the average (1% to 99%: 0.42 to
  1.36), deepest at the ecliptic poles (0.34 and 0.36), where Planck looked most often. A first map read too low (under
  0.2) in the half-missions' holes, where the difference holds nothing; there the strength is now taken from a 6°
  smoothing instead.
- **Speed.** One full-size sky (lensed to multipole 5,120, blurred, with uneven noise) takes about 30 s on one core and
  4.4 GB at most. Three hundred skies are about two and a half hours.

## D41 — S2: does more lensing make the small hot spots stronger? (a look)

**Date:** 2026-12-05  
**Why:** the owner's answer to D39: "look at s2".

**Written before it is made. A look; it claims nothing, and D32 stands whatever it shows.** It reads nothing new of the
real sky: it compares with the real sky's slopes already made (D33's looks).

Planck's 2018 analysis found the real sky's spectra smoother than its model's lensing predicts, a lensing amplitude
A_L = 1.180 ± 0.065 (TT, TE, EE + low-ℓ E; 2.8σ from one); the fourth release's reanalysis (Tristram et al. 2024) found
1.036 ± 0.051. Planck's FFP10 skies, the H2 null, have A_L = 1. If more lensing makes small hot spots stronger, the
Hawking excess (D32) could be the lensing anomaly seen another way.

- **The skies:** 200 of the generator's (S0), building seeds 7,401 to 7,600, this project's cosmology, even noise; each
  seed's unlensed sky, potential and noise drawn once and lensed twice, with A_L = 1 and with A_L = 1.18 (the
  potential times √1.18), so that the two differ by lensing alone.
- **The statistic as H2 made it:** the common mask, the 22,002 directions, annuli at least 90% kept, the monopole and
  dipole taken away.
- **Judged** by F made from the A_L = 1 skies (each of those by F from the other 199); the A_L = 1.18 skies and the real
  sky by F from all 200.
- **Reported:** the mean A± of each set; the marginalised A− of each, its quantiles, and per seed the change from
  A_L = 1 to 1.18; the share of each set at least the real sky's marginalised A− under this F; the same for A+.

If the skies with A_L = 1.18 reach the real sky's value about as often as the real sky's p suggests is rare (D32: 3 of
699), more lensing is no answer; if they reach it often, it may be.

*Added 2026-12-15:* what S2 found is recorded below D42, under "What S2 found (added 2026-12-05)": it was appended at
the end of this file, which was then the end of D42, and is left where it is.

## D42 — S1: the preregistration, drafted for the owner's go

**Date:** 2026-12-05  
**Why:** the plan (D39): S1's preregistration comes to the owner for its go after S0 (D40).

`docs/prereg/s1.md`, a draft; nothing is fetched or run until he agrees it. 200 of the generator's skies (FFP10's
cosmology; seeds 86,001 to 86,200, each with uneven and with even noise) against 200 of Planck's (realizations 0 to 199,
spent, fetched again) and the H2 null's slopes. Four predictions: the spectrum in six bands (within 3.3 combined
standard errors or 2%); the spread, skewness and kurtosis at three blurs; the Hawking statistic by H's F (mean A± in
1.60 to 1.69, which this project's Gaussian skies fail, and the share above H's 95% point in 1% to 10%); and the noise's
strength over the sky (correlated by 0.9, the ratio's 10% and 90% points within 0.9 to 1.1). If all hold, the generator's
skies stand in for Planck's in registered tests. The seeds are entered in the ledger as claimed by the draft.

**The owner's answer, 2026-12-05:** "agree S1, go ahead". So S1 is agreed as drafted. Planck's realizations 0 to 199
are fetched again now; S1's skies are made once S2 has finished, so that the two do not share the machine.

### What S2 found (added 2026-12-05)

Made from a clean tree at 272c038 (`docs/data/fresh-skies/s2.json`, `s2.log`, committed as they came out). 200 of the
generator's skies, each lensed twice from the same draw; a look, it claims nothing.

**More lensing does not make the small hot spots stronger; it makes them a little weaker.** Judged by F from the
A_L = 1 skies, the mean A+ and A− are 1.646 and 1.646 at A_L = 1 and 1.637 and 1.640 at A_L = 1.18. The marginalised A−
falls from A_L = 1 to 1.18 in 173 of the 200 seeds, by 0.08 on average (spread 0.12); its median goes from 4.43 to 4.34
and its 95% point from 7.10 to 7.04. No annulus's mean A− rises by more than 0.003. So the lensing anomaly is no
explanation of the Hawking excess: more lensing smooths the small hot spots rather than sharpening them.

**And the real sky stays unusual against these skies too.** Under the same F, the real sky's marginalised A− is 10.88,
reached by 1 of the 200 skies at A_L = 1 and 1 of the 200 at A_L = 1.18 (p about 0.01 either way, with 200 skies). Its
A+, 6.46, is reached by 10.5% and 9.0%: ordinary. This is a fourth kind of null for the real sky's excess, beside
Planck's skies (D32, D33), this project's Gaussian skies (D33) and Planck's realizations 0 to 99 (D33): lensed skies
from this project's own seeds, in its own cosmology. The excess holds against it at about the same strength.

*A note on placement (added 2026-12-15):* "What S2 found" above belongs to D41, not D42; it was appended at the end of
the file on 2026-12-05. D41 now points to it.

### What S1 found (added 2026-12-15)

**The run.** Registered, from a clean tree at 21415f7 (the state in `docs/data/fresh-skies/s1/result.json`,
`make-state.json` and `planck-state.json`; the log `s1.log`; all committed as they came out). ESA's archive answered no
request for a file from the afternoon of 2026-12-05 until 13:28 on 2026-12-14 (503, and from 12-09 an internal error
for every file). While the chain waited, the machine froze twice (12-05 23:51 and 12-06 09:01) and the waiting chain
was relaunched each time, and the external drive dropped off its USB port once (12-07 10:25) and was mounted again by
the owner; all of this before any of the run began. All 400 files were fetched in one pass, 13:28 to 15:47 on 12-14;
their SHA-256 (`fetched-sha256.tsv`) match, every one, the hashes recorded when the same files were fetched for H1b and
H2. The small test ran at 13:34; the registered run made the 200 skies from 13:35 to 22:47 (166 s each), measured
Planck's 200 from 22:47 to 04:05 (95 s each) and judged by 04:14 on 12-15. Nothing was relaunched during the run.

**The small test's "P3 does not hold".** The small test judges 2 skies at every 97th direction (227 of 22,002); it shows
that the code runs and its verdicts decide nothing. Its P3 numbers (G-e mean A+ 0.29, A− 2.99) were checked on 12-14,
before the registered judging and without looking at any of the run's data, from the H2 null alone: at those 227
directions a pair of the null's own skies has a mean A+ between 0.04 and 6.0 (5% to 95%); 24% of null pairs have A+ at
or below 0.29, and 15% A− at or above 2.99. It was noise.

**All four predictions hold.**

| | what | bar | found |
|---|---|---|---|
| P1 | G-u over P, mean band power, bands 30–99, 100–299, 300–599, 600–999, 1,000–1,499, 1,500–1,999 | within 2% (the wider bar in every band) | 0.9970, 0.9993, 0.9997, 0.9995, 1.0010, 0.9998 |
| P2 | spread, G-u less P, at no blur, 30′, 1° | 2% | +0.11%, +0.21%, +0.34% (0.8, 0.9, 1.0 standard errors) |
| | skewness | 3.3 standard errors | −0.0034, −0.0059, −0.0105 (−2.3, −2.0, −2.0) |
| | excess kurtosis | 3.3 standard errors | −0.0014, −0.0027, −0.0060 (−0.9, −0.8, −1.0) |
| P3 | G-e by H's F: mean A+, mean A− | 1.60 to 1.69 | 1.639, 1.609 |
| | G-e's share above H's 95% point (7.13) | 1% to 10% | 6.5% (13 of 200) |
| P4 | noise strength maps, G-u and P: correlation | 0.9 or more | 0.982 |
| | their ratio at its 10% and 90% points | 0.9 to 1.1 | 0.972, 1.033 |

Every band of P1 is within 3.3 combined standard errors as well as within 2% (the largest, 3.2, at 1,000 to 1,499,
where the generator's skies are 0.10% above Planck's).

**Reported, deciding nothing.** G-e's band ratios are G-u's to four places. By H's F, Planck's skies have mean A+ and
A− 1.644 and 1.644 and 7.0% above H's 95% point; G-u has 1.638, 1.609 and 6.5%, as G-e (the uneven noise changes
nothing here). The marginalised A− at its 50%, 95% and 99% points: G-e 4.32, 7.45, 8.90; G-u 4.31, 7.44, 8.99; P 4.43,
7.53, 10.00. Two small leanings, inside the bars, are worth knowing before these skies are used:

- *Skewness.* At every blur the generator's skies are a little less skewed towards hot than Planck's, by 2.0 to 2.3
  standard errors. The three blurs are measured on the same skies, so this is one leaning, not three. The two sets
  differ in their noise as well as in how the sky was made, so where it comes from is not known.
- *Mean A−.* By H's F the generator's skies have mean A− 1.609 against Planck's 1.644, while their mean A+ is alike
  (1.639 and 1.644). A− is the side of the Hawking excess: a null made of the generator's skies would sit a little
  lighter on that side than one made of Planck's, and a sky judged against it would look a little more unusual there.
  Whether 0.035 is more than chance is not measured here (the result keeps each set's mean, not each sky's); the
  kept slopes would settle it in a look.

**So:** by the rule set before the run (prereg §6), the generator's skies may stand in for Planck's in this project's
registered tests, with fresh seeds for each test, lensed and with uneven noise. Next in the plan (D39) is R, the plan
for the rings search, which comes to the owner first. Planck's 400 files (240 GB) are still on the external drive: the
preregistration says they are deleted after, and they wait for the owner's word, since the look above would use them
no further (it needs only the kept slopes) but nothing else is lost by keeping them a while.

## D43 — A look after S1: is the generator's lighter A− real?

**Date:** 2026-12-20  
**Why:** S1 held with a leaning reported (D42): by H's F the generator's skies have mean A− 1.609, Planck's 1.644. I
recommended settling it before the generator's skies serve as a null; the owner's word on 2026-12-20: "Can you pick
this research back up".

**Written before it is run. A look at the slopes S1 kept: it makes no sky, reads nothing of the real sky, and claims
nothing.** `experiments/s1_looks.py aminus`: every sky's A+ and A− at each of the 52 annuli by F from the H2 null, as
S1 judged them, H's own skies each by F from the other 698; then each sky's mean over the 52 annuli. Four sets: H (699:
FFP10's textures 300 to 999 but 970, with this project's even noise), G-e (200: the generator's skies, with the same
even noise), G-u (the same skies with uneven noise) and P (Planck's realizations 0 to 199, with Planck's noise).

- **The comparison that answers it: G-e against H.** They share this project's noise and differ only in how the sky
  was made. The difference of the two sets' mean A−, in combined standard errors (each set's from its skies' spread),
  with a rank test (Mann–Whitney) as a check that does not lean on the mean.
- **How it is read.** Within 2 standard errors: no evidence; S1's 1.609 was chance. Beyond 3: the generator's skies are
  lighter on the hot-centred side than FFP10's, a property of the generator, recorded; a registered Hawking-type test on
  them would have to allow for it (none is planned: the Hawking points are closed, D38), and the rings (R) do not read
  this statistic. Between 2 and 3: a leaning that 200 skies do not settle; more of the generator's skies would, about
  two minutes each, made only if a use for them arises.
- **Also reported.** P against H (does Planck's noise in place of this project's move A±?); G-u against G-e, sky by
  sky (does uneven noise?); the same for A+; the difference annulus by annulus (where it lies: the smallest annuli are
  the finest scales, near the beam); the marginalised A− of each set against H's own (quantiles, the share above H's
  95% point, a Kolmogorov–Smirnov test); and whether H's A± recomputed here equal the H2 null's stored ones.
- **Expected.** H's own mean near π²/6 (1.645) by construction; G-e at 1.609 and P at 1.644 again (S1's numbers, now
  sky by sky). How many standard errors G-e's 0.035 is, I do not know before the look; my guess is 2 to 3.

### What the look found (added 2026-12-20)

Run from a clean tree at d1a9219 (`docs/data/fresh-skies/s1/look-aminus.json` and its log, committed as they came out;
33 minutes, the governor holding it to about two-thirds of a core). H's A± recomputed here equal the H2 null's stored
ones exactly.

**The generator's lighter A− was chance.** Each sky's mean A− over the 52 annuli: G-e 1.609 ± 0.033 (the standard error
of the set's mean), H's own 1.645 ± 0.019. The difference, −0.036, is 0.94 combined standard errors; the rank test gives
p = 0.38. Mean A+: −0.16 standard errors. The marginalised A−: 6.5% of G-e above H's 95% point, against 5%;
Kolmogorov–Smirnov p = 0.30. Annulus by annulus, G-e's mean A− lies a little below H's at most of the 52 (by 0.4
standard errors on average) and beyond 3 at one ((0, 0.05), −3.06), as a set of 52 correlated annuli may. My guess of 2
to 3 standard errors was wrong: one sky's mean A− spreads by about 0.5, so a set of 200 has a standard error of 0.033,
larger than I had assumed.

**Also.** Planck's skies sit on H (mean A− −0.02 standard errors, A+ −0.02; Kolmogorov–Smirnov p = 0.81): Planck's
own noise in place of this project's moves nothing here. The uneven noise moves nothing either: G-u less G-e, sky by
sky, is −0.00005 ± 0.0003 in mean A− and −0.0003 ± 0.0002 in mean A+.

**So** D42's leaning in A− is withdrawn as a leaning: by the Hawking statistic the generator's skies are like FFP10's,
as far as 200 skies tell. The leaning in skewness (2.0 to 2.3 standard errors, D42) stands as reported; this look did
not address it.

**What it shows about S1's P3 bar.** P3 required G-e's mean A+ and A− each between 1.60 and 1.69, "H2's N1 bar". N1 set
that band for 700 skies, whose mean has a standard error of 0.019, so it spans ±2.3 standard errors. For S1's 200 skies
the standard error is about 0.034 and the band spans ±1.3: a set made exactly like H would miss it on one side or the
other about one time in three. P3 held, so no verdict changes, and a narrow bar passed is not weaker evidence; but a
miss would have stopped the stage about one time in three for nothing. A lesson for later preregistrations: **a bar
taken from another stage is sized again for the new number of skies.**

## D44 — R: the rings plan, drafted for the owner's go

**Date:** 2026-12-20  
**Why:** the fresh-skies plan's stage R comes after S1 (D39), which held (D42, D43). The owner's word on 2026-12-20:
"Can you pick this research back up".

`docs/plan-rings.md`, a draft, and the reading behind it, `docs/rings-reading.md`: eighteen papers, read from their
texts, with the quotes it leans on checked. It covers two claims, both cited by their claimants today.

- **The circles.** Gurzadyan and Penrose's concentric low-variance circles (2010 to 2013): 352 centres with three or
  more low rings on WMAP. Every reply reproduced them and found them ordinary; on Planck that was twice, with simpler
  skies than this project's.
- **The ring-type structures.** An, Meissner and Nurowski's (2012 to 2018). On Planck 2015, their A− at 8° ranks
  above 99.7% of Gaussian skies made without noise. No one has rebuilt them.

**The stages.**
- R0 builds both, checked against theory and against the published numbers for simulated skies.
- R1 is a look on the generator's skies, with the open choices fixed by stated rules.
- R2 is the preregistration. Then the claims' published numbers are reproduced on their own maps, and Planck 2018
  SMICA is read, registered, against fresh skies.
- R3 is checks; R4 is the account.

What is known in advance: the real sky's weak largest scales (D3, D21) and the Cold Spot (D19, D21).

**What it changes in D39's plan.** D39 named R as Penrose's low-variance rings only. The reading found a second ring
claim cited beside it: never rebuilt, and read with the same tail statistic as the Hawking points. The plan takes
both. If the owner wants the circles alone, R narrows to them.

**A line of the fresh-skies plan made exact.** Its R paragraph says "a 2024 re-analysis of Planck found none once a few
bright spots were set aside". That paper is Bodnia et al., first posted in 2022 and revised in January 2024. The spots
were set aside on WMAP; on Planck the common mask did the same (`docs/rings-reading.md` §5). A note is added there.

**Awaiting the owner's go:** R0 and R1, on this machine. Nothing of the real sky is read before R2's preregistration
is agreed.

**The owner's answer, 2026-12-20:** "Great, continue the research now", after the report that asked for his go on R0
and R1 with both claims. So R0 and R1 go ahead, on this machine, with both claims as the plan recommends. Merging
`fresh-skies` and `rings`, and deleting Planck's 400 simulated skies, still wait for his word.

## D45 — R0: the two ring statistics built

**Date:** 2026-12-20  
**Why:** the owner's go for R0 and R1 (D44).

**Written before it is built. It claims nothing and reads nothing of the real sky, only masks.**
`cmb_analysis/rings.py` holds both statistics. Both rest on one routine: exact sums over the pixels whose centres lie
in rings about a set of centres. The sums run over many skies at once, built as the Hawking statistic's are, in sparse
chunks.

- **The circles.** This follows Gurzadyan & Penrose 2013, as DeAbreu, Contreras & Scott 2015 rebuilt it.
  - **Centres.** The 8,064 pixel centres of the Nside 32 grid with |b| ≥ 20° (Galactic).
  - **Rings.** 28 rings [R, R + 0.5°), for R = 2.5° to 16° in steps of 0.5°, read at Nside 512.
  - **Spread.** In each ring, σ = √(mean T² − (mean T)²) over the kept pixels (the 1/n of their appendix B).
  - **Low.** A ring is low if its σ is at least 15 µK below the mean of the centre's σ over its 28 rings, the ring
    itself included.
  - **Counting.** A run of adjacent low rings counts once. A centre counts if it has at least three separate low
    rings, and, separately, at least four.
  - **Left to R1, each by a stated rule.** The smoothing (DeAbreu et al.: 20′); the mask (|b| < 20° alone, or with
    the common mask); whether a ring must keep a least share of its pixels.
- **The ring-type structures.** This follows An, Meissner & Nurowski 2018.
  - **Centres.** Their rule: the Nside 64 points whose 0.42 rad disc overlaps the masks by less than 1%. The masked
    share is measured on a grid of Nside 256, as for the Hawking directions.
  - **I.** For γ = 0.10 to 0.34 rad in steps of 0.04, and ε = 0.08: I is the mean temperature over the kept pixels of
    the inner annulus [γ − ε, γ), less that of the outer [γ, γ + ε). It is read at Nside 1024 on the map with its
    multipoles above 1,500 cut. Every edge lies on a grid of 0.04 rad from 0.02 to 0.42, so ten bands give every
    annulus.
  - **Normalised.** Î = I/σ_γ, with σ_γ the spread of the map's I over its centres.
  - **A±.** F_γ comes from the reference skies' Î, pooled; that equals their distributions averaged, since every sky
    has the same centres. A± follow with a = 10,000, by the tail code the Hawking stages use.
- **The twist.** This follows Gurzadyan & Penrose 2013, as its table fixes it. Each ring of constant Galactic
  colatitude Θ (in degrees) is turned by SΘ/90 degrees in longitude. It is done on each HEALPix ring by the Fourier
  shift, which smooths nothing and is the same for every map.

**Checks.** None of them reads the real sky.
1. **Ring sums** against brute force, on a small map with holes. The circles' logic (low rings, runs, counts)
   against hand-made profiles. A twist and its inverse give back a band-limited map.
2. **Theory for Gaussian skies,** without a mask:
   - the mean of a ring's variance against Moss, Scott & Zibin's eq. 2, from the spectrum;
   - the variance of I against its formula from the spectrum, Σ (2ℓ + 1)/(4π) C_ℓ (w_ℓ,in − w_ℓ,out)², where w is a
     Legendre polynomial averaged over each annulus.
3. **Published numbers for simulated skies:**
   - DeAbreu et al.'s count of special directions, over Gaussian skies made their way (Planck's best-fit spectrum,
     20′, Nside 512, no noise, |b| < 20°): about 105 to 385, peaking near 200, read off their figure 2.
   - An et al.'s rule on Planck 2015's 70 GHz point-source mask and the 2015 Galactic-plane masks. Which Galactic mask
     they used is not stated; the one that gives their 14,924 centres is named.
   - The spread of I on skies made their way (13′, ℓ ≤ 1500, Nside 2048 brought to 1024, no noise), against their
     figure 3: about −85 to +58 µK at (0.14, 0.08), read off.

The masks are fetched from ESA's archive and checked against IRSA's sizes. Seeds come from the building range (1 to
9,999).

### What R0 found (added 2026-12-20)

Built at e101617: 130 tests pass, 8 of them new. Checked from that tree, and the mask variants from d37efb5 (one
command added). The results are in `docs/data/rings/r0/` with their log, committed as they came out; they took 21
minutes on one core, under the governor.

**A fault in the record.** The results after the first say the tree was "dirty". The only files then not committed
were R0's own earlier results in `docs/data/rings/r0/`, and no tracked file changed while the checks ran: they ran
from 14:38 to 14:59, and the next commit came at 15:00. The fault is mine: the check script asked for the tree's state
when each result was written, not when its run began. R1's script asks at the start, and sets the stage's own results
apart.

1. **The exact sums** match brute force. The circles' logic, the claim's annuli and the twist (its direction, its
   size, and its inverse) pass their tests.
2. **Theory.**
   - A full ring's mean variance on Gaussian skies (20′, Nside 512; ten skies, about 400 centres) is 0.997 to 1.012 of
     Moss et al.'s formula across the 28 rings. On average it is 0.5% above, 1.1 standard errors; the rings share
     their skies, so they move together.
   - The variance of I (5′, ℓ ≤ 1,500; eight skies, about 300 centres) is 0.97 to 1.04 of its formula. Every γ is
     within one standard error.
3. **DeAbreu et al.'s simulated count.** Over 100 Gaussian skies made their way, the special directions (at least
   three low rings) number 109 to 325, median 200.5. Their figure 2 shows about 105 to 385 over 1,000 skies, peaking
   near 200. With at least four low rings: 3 to 43, median 13.
4. **An et al.'s centres.** No 2015 mask gives their 14,924 with this measure of the overlap:

   | mask, with the 70 GHz point sources | centres |
   |---|---|
   | GAL070, unapodized | 15,897 (6.5% more) |
   | GAL060, unapodized | 11,711 |
   | GAL070, apodized by 2°, its edge cut at weight 0.999, 0.5 or 0 | 8,882 to 15,719 |
   | GAL070, apodized by 5°, its edge cut at those weights | 2,096 to 15,719 |

   Their count lies between these, and the paper does not say enough to recover it. R1 and R2 take GAL070
   unapodized with the 70 GHz point sources, the nearest of the stated kind. The reproduction in R2 states the
   difference.
5. **The spread of I.** On 20 skies made An et al.'s way (13′, ℓ ≤ 1,500, Nside 2048 brought to 1024, no noise;
   15,897 centres), I at (0.14, 0.08) runs from −84.7 to +81.4 µK, its middle 99.8% from −55.7 to +58.1. Their figure 3
   shows about −85 to +58. A sky's σ_γ there is 18.5 µK, falling from 21.5 at γ = 0.10 to 12.2 at 0.34.

So both statistics, as built, behave as the papers' own simulated skies did. R1 comes next.

## D46 — R1: a look at the ring statistics on the generator's skies

**Date:** 2026-12-20  
**Why:** the owner's go for R0 and R1 (D44); R0 built both statistics and checked them (D45).

**Written before it is run. A look on building seeds: it claims nothing and reads nothing of the real sky.**
`experiments/rings1.py`.

**The skies.**
- **G:** 100 of the generator's skies (seeds 8,001 to 8,100): lensed, this project's cosmology, uneven noise, SMICA's
  blur, Nside 2048. Each has the monopole and dipole of the common mask's kept sky taken away everywhere.
- **The circles' own kind:** DeAbreu et al.'s Gaussian skies, R0's seeds 7,821 to 7,870.
- **The ring-type structures' own kind:** 100 Gaussian skies made An et al.'s way for SMICA (seeds 8,101 to 8,200):
  the theory spectrum, a 5′ blur, ℓ ≤ 1,500, Nside 2048 brought to 1024, no noise.

**What is computed.**
- **The circles, as the claim's settings have them.**
  - The map is smoothed by 20′ more (with Nside 512's pixel window, as R0) and read at Nside 512.
  - Only pixels at |b| < 20° are cut.
  - The sky is twisted by S = 0, ±2°, ±5°, ±10° and ±20°, the twist the 2013 paper made. The counts of centres with
    at least three and at least four low rings are taken at each S, for G and for DeAbreu et al.'s kind.
- **The circles under the common mask** (a pixel at Nside 512 kept only if all of it is kept, and |b| ≥ 20°).
  - The rings are read keeping any share, and keeping at least half.
  - They are read from the whole map, and from the map with the masked sky set to zero before smoothing (the choice
    R2 must fix for data and null alike).
- **The ring-type structures, as R0 fixed them** (GAL070 with the 70 GHz point sources, 15,897 centres): I at the
  seven γ for G and for An et al.'s kind. Then A± in four combinations:
  - G judged by F from G, each sky leaving itself out;
  - An et al.'s kind judged by F from G;
  - An et al.'s kind judged by F from its own kind, each leaving itself out;
  - G judged by F from An et al.'s kind.
  - Also: how many centres the 1% rule leaves under the common mask.

**What it is for** (deciding nothing; it informs R2's preregistration, which comes to the owner):
1. **The circles' count on realistic skies,** against DeAbreu et al.'s kind, and how the mask and the zeroing move it.
2. **The twist:** do ordinary skies' counts fall as the claim's did? The 2013 paper's real-sky counts at S = 0, ±2,
   ±5, ±10, ±20 were 352, 107/116, 82/90, 62/70, 30/35 for three or more rings. If ordinary skies fall the same way,
   the twist argument says nothing about circles.
3. **The ring-type A± on realistic skies,** and whether skies made the claim's way sit differently under realistic F.
4. **The key number:** how often An et al.'s own procedure (F from their kind of sky, A− at γ = 0.14) would put a
   realistic sky above 99.7% of theirs. If far more often than 0.3%, their null, not the sky, made the excess.
5. **The time per sky,** to size R2's null.

### What R1 found (added 2026-12-20)

Run from a clean tree at f84e789, from 15:07 to 20:23; every command recorded the tree clean. The results are
`docs/data/rings/r1/look.json`, with the circles' counts, the ring-type summary, the make step's times and the log,
committed as they came out. The 100 generator skies took 3 hours 9 minutes (about 108 s each under the governor), the
circles 45 minutes, and the ring-type sums 81 minutes.

1. **The circles' count.** These use the claim's settings: the |b| < 20° cut, 8,064 centres, no twist.
   - The generator's skies give 186 special directions at the median, 129 to 270 at 5% and 95%.
   - DeAbreu et al.'s kind gives 202, 148 to 290, so the generator's skies give about 7% fewer.
   - DeAbreu et al.'s count on Planck's real Commander map, 166, lies inside the generator's spread.
   - Under the common mask the median is 219 (144 to 307) with every ring read, and 164 (105 to 240) when a ring must
     keep at least half its pixels. Rings that are mostly masked add spurious lows.
   - Setting the masked sky to zero before smoothing changes nothing on these skies (162 against 164).
2. **The twist.** Here the twist is done exactly: the map is turned along each ring by the Fourier shift, and nothing
   is smoothed.
   - Ordinary skies' counts do not fall. Pooled over the skies, N3(S)/N3(0) is 0.99 to 1.02 at every S from ±2° to
     ±20°, for the generator's skies and DeAbreu et al.'s kind alike. Single skies run from 0.86 to 1.22.
   - N4 behaves the same within its noise: 0.93 to 1.09, pooled.
   - The 2013 paper's real WMAP sky fell to 0.30 to 0.33 of its count at ±2°, and to 0.09 to 0.10 at ±20°, for three
     rings or more.
   - So an ordinary sky twisted exactly keeps its count. The 2013 fall comes either from circular structure in the
     real sky or from the paper's way of twisting, whose resampling is not described. R2 can tell the two apart on the
     real sky.
3. **The ring-type structures.**
   - I spreads alike on the generator's skies and on An et al.'s kind: 21.4 down to 12.1 µK from γ = 0.10 to 0.34,
     against 21.5 down to 12.1.
   - Judged by its own F (each sky leaving itself out), each kind's mean A± is 1.71 to 1.90. A sky's mean over the 14
     cells (seven γ, both tails) averages 1.77 ± 0.14 against π²/6 = 1.645, 0.9 standard errors. One sky's mean
     spreads by 1.43: A is heavy-tailed. Its largest over the 14 cells, T, has median 9.4, 95% point 40 and 99% point
     60.
   - Across kinds the means move further: An et al.'s kind judged by the generator's F gives 1.0 to 4.2. But 100 skies
     of a statistic this heavy-tailed cannot say in which cells that is more than chance.
4. **The key number.** Rank the generator's skies as An et al. ranked the real sky: A− at γ = 0.14 among skies of
   their kind, judged by their kind's F.
   - The ranks spread evenly: 0.02, 0.21, 0.53, 0.73 and 0.91 at the 5, 25, 50, 75 and 95% points.
   - One sky in 100 ranks at or above 99%, and none above all 100: as many as chance gives.
   - So skies made their way, Gaussian and without noise, are not too light for this statistic. Their 99.7% was not
     made by their null; only the real sky can say what made it.
5. **For R2's size.**
   - An et al.'s 1% rule leaves 6,998 centres under the common mask, and 15,897 under GAL070 with the 70 GHz point
     sources.
   - A sky takes about 2.5 minutes in all, so 1,000 take about 40 core-hours.

## D47 — R2: the preregistration, drafted for the owner's go

**Date:** 2026-12-20  
**Why:** the rings plan (D44): R2's preregistration comes to the owner after R0 (D45) and R1 (D46).

`docs/prereg/r2.md`, a draft. Nothing of the real sky is read and no registered sky is made until he agrees it. It has
the shape H2 had: R2a makes the null and checks it, then the code is frozen; R2b, on his go, reads the real sky once.
- **The null.** 1,000 fresh skies from the generator, seeds 87,001 to 88,000, claimed in the ledger by the draft.
  About 40 core-hours: two days here under the governor, or a pod at a few dollars, its cost agreed first.
- **The check of the null (N1).** The mean ring-type A± within 3.3 standard errors of π²/6, sized for 1,000 skies (D43's
  lesson; R1 makes the band about 1.50 to 1.79).
- **First, the claims' own numbers reproduced on their own maps.** WMAP's W band and Planck 2015 for the circles;
  Planck 2015's 70 GHz and SMICA maps for the ring-type structures. These are reported and decide nothing.
- **Then the registered reading** of Planck 2018 SMICA, with three primary tests, each at 0.05 (the owner's threshold
  for Hawking points):
  - the circles' count, N3;
  - their circularity, R: how the count falls under an exact twist, against how it falls for ordinary skies (R1: they
    stay near one, where the 2013 paper's real sky fell to a third);
  - the ring-type structures marginalised over their seven radii and both tails, T.
  The claims' own readings (N4; A− at γ = 0.14) are judged by the same threshold beside the primary tests. Reported,
  deciding nothing: the Cold Spot set aside, the largest scales taken away, the centres that carry any signal read in
  the other maps, and An et al.'s twist.

**Awaiting the owner's go** on the draft, and on where the null is made: here, or on a pod.

**The owner's answer, 2026-12-21:** "Go ahead for all, compute on pod". So R2 is agreed as drafted, its null made on a
pod at a price he confirms before the launch; `fresh-skies` and `rings` are merged into `main`; and Planck's 400
simulated skies (realizations 0 to 199, texture and noise, fetched for S1) are deleted from the external drive, their
SHA-256 kept (`docs/data/fresh-skies/s1/fetched-sha256.tsv`), as S1's preregistration said (§9).

## D48 — R2a: the null made, N1 holds, and the code frozen for the owner's go

**Date:** 2026-12-21  
**Why:** the owner's go on R2 (D47, his answer). The null was made on a pod at the price he confirmed before the
launch: cpu5m with 32 vCPU at $2.08 an hour, with a 5-hour cap.

**The pods** (`docs/data/rings/r2/pod/`: the launches, the pull, the workers' logs, memory and the pod's `done.json`; the
SSH commands, with their hosts, are left out).

- **The first launch** (2keppakyi7yjhh, 09:21) stopped at the pod's own tests.
  - One of 129 failed. It was unnamed, since the setup then reported only the count, and the launcher terminated the
    pod after 3 minutes, at about $0.11.
  - A clean clone here passes every test, and on the second pod the same tests passed four times, so the failure looks
    intermittent. Its cause is unknown.
  - The setup now names a failed test (0ed31be), and finding none is no longer an error under `set -e` (2eb0dc1; the
    launcher's retries took it up).
- **The second launch** (qwe0tyeeqt0tht, 09:28) staged 2eb0dc1 and passed its small test (two skies, building seeds 1
  and 2).
  - It made the 1,000 skies with 24 workers from 09:41 to 12:03.
  - Each worker used about 9.7 GB, together close to the pod's 256 GB, and none was killed (`memory.log`).
  - The puller brought everything home (2.1 GB), and the pod deleted itself at 12:06.
  - The cost: about 2.6 hours at $2.08, about $5.48; with the first launch, about $5.59.

**Checked here.**
- **The same numbers on this machine.** Seed 87,001, made again here at be8a51f, gave statistics identical to the
  pod's: N3 and N4 (206, 13); with the low multipoles taken away (76, 0); the twist's eighteen counts; and every I, to
  0 µK.
- **The code that makes a null sky** is the same at be8a51f as at 2eb0dc1: be8a51f changed `experiments/rings2.py` only
  after `cmd_done`.
- **The ring geometry** the sums use was built again here from the code (35 GB), rather than pulled.

**N1 holds.** `judge-null` ran here from 13:24 to 13:34, under the governor.
- The mean A± over the 1,000 skies and 14 cells, each sky judged by F from the other 999, is 1.6617 ± 0.0495.
- That is 0.34 standard errors from π²/6; the bar is 3.3.
- The null's digest: `5b261fce62be6985bcd53ab506b97b2283a0eb99f64f3088a2f1d511ee395db5`.

**What the null shows** (reported; nothing of the real sky read):
- **N3:** median 173, from 77 to 352; p ≤ 0.05 would need 253 or more.
- **R:** median 0.998, spread 0.067, lowest of the 1,000 0.783; p ≤ 0.05 would need 0.8957 or less.
  - An exact twist leaves ordinary skies' counts where they were, as R1 found on 100 skies (D46).
  - The 2013 paper's real sky fell to 0.30 to 0.33 at ±2°.
- **T:** median 7.92; p ≤ 0.05 would need more than 34.52. **A− at 0.14:** median 0.12; p ≤ 0.05 would need more than
  7.82.

**After the null, before the freeze** (at 65e6b99):
- **`null-table`** writes the null's record to `docs/data/rings/r2/`, as the preregistration's §10 asks: each sky's
  counts and R (`null-skies.tsv`), and every sky's A± (`null-statistics.npz`).
- **The reading refuses** a copy of the null's A± other than that one.
- **Memory.** The first stand-in was killed by systemd-oomd at 14:20, at 13.5 GB.
  - Most of that was the page cache of the ring-type geometry. The geometry is 35 GB and is read again on every pass,
    on a machine of about 30 GB, with other sessions' jobs beside it.
  - So the reading now takes the null one variant at a time, and the other maps one at a time.
  - R2b's commands drop each geometry file from the cache once it is read. That is two lines in `cached_sums`, off for
    the null's commands; nothing computed changes.
  - The reproductions put each of An et al.'s skies straight into the array the sums read.
- **The code ran on stand-ins** at the frozen commit, with every centre:
  - the reading on seed 8,000 against this null, in 27 minutes paced by the governor, at a peak of 5.5 GB:
    ordinary on every test (N3's p 0.24, R's 0.11, T's 0.36);
  - the reproductions on seed 5, with four skies of An et al.'s kind for each blur, in ten minutes at a peak of
    4.6 GB: they ran through.
- **SMICA's half-mission maps** hold a value at every pixel. Their missing pixels are read as they are, since §8 asks
  for the same code for every map; this is said in the freeze.

**The freeze:** `docs/freeze-rings.md`, at 65e6b99, with the null's digest.

**Awaiting the owner's go** on the freeze and on R2b, in this order:
1. **The reproductions** (`reproduce`): four maps fetched, and 400 skies of An et al.'s kind made here under the
   governor. The result is committed before anything else.
2. **The reading** (`read`), once.
