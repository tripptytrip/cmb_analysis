# Preregistration: stage 4b — do realistic skies do to the bank what ours do?

**Written:** 2026-11-29, after stage 4b's first look (`docs/prereg/stage4b-look.md`, `docs/decisions.md` D11, which
claim nothing) and before the registered run. Every number below is set by a stated rule. The run is made on seeds,
and on Planck's simulated skies, that nobody has looked at.

## 1. What this stage decides

The bank of six (D10) and its calibration come from our own simulated skies. The look found, on building seeds and
60 of Planck's own simulated skies, that Planck's skies behave like ours for the bank, that how the mask gets in
changes nothing the bank finds, and that the likeness check on the finer map must be made with skies brought down
the way the real sky is. This run tests that on fresh skies, and makes the check with the real sky. It decides four
things.

1. **Whether our skies calibrate the bank for realistic skies** (Planck's).
2. **Whether the short way of masking our skies can stand for the bank.**
3. **Whether the bank needs a filter added for the theory's two shapes.**
4. **Whether the real sky is like our skies at the finer map,** as stage 0 asked at the coarser ones.

The real sky is read once, here, for its likeness statistics only. It is never put through the bank.

## 2. What stays as it was

The bank of six and its setting (D10): the finer map (Nside 512, 20′) not cut; the filters for the sharp disk and
the 0.25° blur reading to multipole 1024 on Nside 512, the other four to 256 on Nside 128; thresholds shared out by
radius, one factor for the bank. The found rule, hidden and clear, the cells a method searches, the
strength-to-find and the half-found strength (`docs/prereg/stage3.md` §3). The theory's two shapes as the look
defined them (`docs/prereg/stage4b-look.md` §5): the rounded ramp, and the squared start.

**The calibration is stage 4a's registered run's** (`docs/data/stage4/run1/`): the spreads from seeds 70,001 to
71,000, worked out again, and the highest scores of seeds 71,001 to 73,000 as that run kept them, used again only if
two skies worked out again here give the same bits; the theory's two filters' own highest scores on the same skies
are worked out here. *Why: it is the calibration of the bank that went forward. Those seeds are spent as test data;
here they only set the thresholds, as they did in 4a.*

## 3. The skies

- **Planck's simulated skies:** realizations 60 to 299, texture plus noise (`docs/seeds.md`). Brought down to the
  finer map exactly as the real sky is.
- **Our planting skies,** made the short way, as the calibration's.
- **Our skies made both ways:** the same seeds made the short way and the long way.
- **The likeness table and its stand-ins, made the long way** (D11): the real sky is brought down the long way, and
  skies brought down the short way differ from it by 2% and 6% in the two top bands.
- **The real sky:** SMICA's cleaned map and its two half-mission maps, brought down to the finer map the long way,
  the halves' difference under the half-mission missing-pixel mask as well.

## 4. Sizes and seeds

| what | seeds or realizations | skies |
|---|---|---|
| the calibration: spreads; highest scores | 70,001 to 71,000; 71,001 to 73,000 | 1,000; 2,000 (stage 4a's run) |
| our planting skies | 74,001 to 74,300 | 300 |
| the places | seed 74,301 | 100 |
| the checks by planting for real | seed 74,302 | 100 in Planck's skies, 100 in ours |
| our skies made both ways | 74,401 to 74,600 | 200 |
| Planck's skies | realizations 60 to 299 | 240 |
| the likeness table, made the long way | 75,001 to 77,000 | 2,000 |
| its stand-ins, made the long way: as they are; 5% too strong; brought down without the finer grid's pixel factor | 77,001 to 77,300; 77,301 to 77,600; 77,601 to 77,900 | 300 each |
| noise-only skies | 77,901 to 78,100 | 200 |

*Rules for the sizes.*

- **Planck's skies:** all that are left, 240 of the 300 there are.
- **Our planting skies, 300:** as many as the look's, which fixed the half-found strengths to well under a point.
- **The places, 100:** at least 50 not hidden for every kind (the look had 41 to 55 of 60), and each kind's
  half-found strength known to about a point.
- **Our skies made both ways, 200:** twice the look's; the comparison is pair by pair, and the look's 100 knew it
  to 0.3% or better.
- **The likeness table, 2,000:** as the look's rehearsal, made the long way. A sky made the long way costs about
  twelve seconds, so the table cannot be stage 0's 10,000; stage 0's rule is scaled to it (§6, P5).
- **The stand-ins, 300 each:** far enough from the bars of P5 that a check as good as the look's clears them all
  but never (99 in 100 passed against a bar of 96; all failed against bars of 95).

**In parallel, without changing the answer,** in blocks of skies joined in order (D7).

**Where.** On a pod, from a clean tree, with numerical warnings as errors, made whole on one machine, its cost
agreed with the owner first. The pod fetches Planck's realizations 60 to 299, the common mask and the real sky's
files from the ESA archive itself; Planck's files are deleted on the pod once brought down, and the real sky's map
never comes back: only its statistics, in the result.

**No separate pilot.** The look ran this same code. What the run adds (the long-way table and stand-ins, the
checks by planting, the real sky's statistics) was proved on a small test with one of Planck's skies standing in
for the real one.

## 5. How the bars are set

**Stage 4a's rule:** each bar is the look's worst value moved further out, by 5%, or by three times the look's and
the run's uncertainties together where that is more, and rounded outward to two decimals. The look's uncertainties
were measured kind by kind (`docs/data/stage4b/look1/bars.json`, `experiments/stage4b_bars.py`). The run is larger
than the look in every set but one, so the two together are taken as 1.25 times the look's own.

The false-alarm bands are worked out from the sizes, as stage 3's P6 was. The likeness check's bars are stage 0's,
scaled to the table's size.

## 6. Predictions

Half-found strengths are over patterns that are not hidden.

- **P1. Planck's skies: what the bank finds.** For each of the 88 kinds, the bank's half-found strength in Planck's
  skies over its half-found strength in ours is between **0.93** and **1.06**. *(The look: 0.987 to 1.008.)*
- **P2. Planck's skies: false alarms.** Of Planck's 240 skies, between **3** and **21** reach the bank's
  thresholds. *(12 are expected. The count's own scatter is 3.4, and the thresholds' (set B, 2,000 skies) 1.1;
  together 3.6; 2.58 of those either way is 2.8 to 21.2, taken inward to whole skies. The look: 5 of 60.)*
- **P3. How the mask gets in.** For each of the 88 kinds, the bank's half-found strength in our skies made the long
  way over the same skies made the short way is between **0.94** and **1.06**. *(The look: 0.999 to 1.003.)*
- **P4. The theory's shapes.** For the rounded ramp and the squared start at every radius, the bank's half-found
  strength is at most **1.14** times their own matched filter's, searched. *(The look: 0.979 to 1.076.)*
- **P5. The likeness check on the finer map.**
  - (a) **The real sky passes:** its eight statistics placed among the 2,000 long-way skies' by stage 0's rule
    scaled to 2,000 (a statistic is outside if fewer than 3 skies lie beyond it on either side, beyond all if none
    does; the check passes if none is beyond all and at most one is outside); and the noise, the spread of the real
    half-mission half-difference deep inside its mask over the average spread of the 200 noise-only skies deep
    inside theirs, is between **0.85** and **1.15** (stage 0's).
  - (b) **It does not cry wolf:** at least **96%** of the 300 long-way stand-ins drawn from the model pass.
  - (c) **It has teeth:** at least **95%** of the 300 made 5% too strong fail, and at least **95%** of the 300
    brought down without the finer grid's pixel factor fail.
  *(The look, against a short-way table: 99 of 100 short-way stand-ins passed; all 200 wrong ones failed.)*
- **P6. False alarms on our planting skies.** Of the 300, between **5** and **25** reach the bank's thresholds.
  *(Worked out as P2's.)*
- **P7. The short cut is right.** In all 200 checks by planting for real, the pattern is not found at 0.995 of its
  worked-out strength and is found at 1.005.

## 7. What goes forward

- **Our skies calibrate the bank for realistic skies if P1 and P2 hold.**
- **The short way can stand for the bank if P3 holds.**
- **No filter is added for the theory's shapes if P4 holds.** If it does not, the owner decides whether one is.
- **The real sky is like our skies at the finer map if P5 holds.** If P5 (a) fails and (b) and (c) hold, what the
  real sky holds that our skies leave out is reported, statistic by statistic, and the stage stops for the owner.
  If (b) or (c) fails, the check is at fault and (a) is not relied on until it is mended.
- **P6 and P7 are the harness's own checks.** If either fails, no number from this run is relied on until it is
  mended, by a dated amendment and a repeat on unused seeds.

## 8. Reported, deciding nothing

Every half-found strength in µK; the oracle's ratios; the spreads and highest scores of every filter on every kind
of sky; how far each sky's highest score comes to the thresholds; Planck's skies and the paired short-way skies
placed in the long-way table (by the look, Planck's should pass and the short way's fail); the real sky's eight
statistics beside the table's; the share of patterns each method never finds.

## 9. If a prediction does not hold

Nothing is adjusted and re-run until it holds. What came out is reported as it came out, and the stage stops for
the owner with it.

## 10. What is kept

`docs/data/stage4b/run1/`: the settings, the calibration's checks, every half-found strength, the false alarms, the
checks by planting, the likeness table's and stand-ins' verdicts, the real sky's statistics (not its map), a
manifest, and the predictions judged (`predictions.json`, by `python -m experiments.stage4b judge run1`, from the
result alone). The strengths-to-find stay on the local disk.

## Before the run (2026-11-29): where the small test is made

§4 says the run's new parts were proved on a small test with one of Planck's skies standing in for the real one.
That test was started on this machine and could not get a core for over half an hour (other sessions' jobs held it,
and the governor kept it paused). So it is made on the run's own pod, by the same job, immediately before the run
(`cloud/s4b_run_job.sh`): the run starts only if the small test passes, and the small test's log comes back with the
run's. Nothing else changes.

## The first start of the run (2026-11-29): stopped without a result

The run was started at 18:31 UTC on an 8-core pod with 32 GB (the 16-core pod agreed was out of stock; the owner's
fallback). The small test passed on it first. At about 20:52, while Planck's files were still arriving (the fetch
took 4.8 hours, where the look's pod took under half an hour for a quarter of them) and being brought down beside
the run, four of the run's processes were killed for lack of memory, and the pool they belonged to went on waiting
for their lost work instead of stopping. I found it at 23:26 and stopped the pod at 23:28. It cost $2.00.

**Nothing was produced:** no result, no strength-to-find read out, no statistic of the real sky. The log holds only
progress lines and the calibration's checks (stage 4a's run's highest scores and thresholds came out bit for bit).

**Mended, before the run is made again:**

- a process that dies now stops the work at once, with an error (`cmb_analysis/blocks.py`, with a test);
- each process holds its squared outputs once instead of twice;
- the pod has 64 GB for seven processes, fetches Planck's files on two streams, and logs its memory once a minute.

The run is made again from the start, on the same seeds and the same Planck realizations, none of them looked at,
with the same bars. It is still made once: this start gave nothing to look at.

## The second start of the run (2026-11-29): stopped in its small test, without a result

The run was started again at 23:35 UTC on an 8-core pod with 64 GB and an 80 GB disk. At about 00:10, while the
small test was still running, the disk filled: Planck's files arrived on the two streams faster than the one
process bringing them down took them, and it took them in order, from 60 to 299, so the second stream's files (180
onward, about 50 realizations) waited on the disk. The small test stopped there ("no space left on device"), so the
run was not started. On the full disk the job could not mark its end either, so the pod waited out its hour for the
pull before it went: 95 minutes at $0.52 an hour, $0.83.

**Nothing was produced.** The run did not start. Realizations 60 to 99 were brought down to the finer map, as the
run does before it reads them, but nothing was read from them; the real sky's files were fetched (their sizes and
SHA-256 are in the job's log) and not read. The memory stayed within the pod's (no process was killed).

**Mended, before the run is made again:**

- each stream has its own process bringing its files down, and fetches at most three realizations ahead of it
  (`scripts/fetch_sims.sh`, `cloud/s4b_run_job.sh`); a stream simulated with a slow stand-in kept to three and did
  not stall;
- the small test's four realizations' files are deleted once it passes;
- at most twice as many blocks of skies as processes are in flight at once, which bounds the run's files of sums of
  squares (about 1.2 GB each) waiting on the disk (`cmb_analysis/blocks.py`, with a test); the blocks are joined in
  order as before, so the answer does not change;
- however the job ends, it deletes Planck's files, so that its end can be written; the puller also reads the job's
  end from its record, and lets the pod of a failed job go at once (`cloud/pull_run.sh`); a failed run stops the
  downloads at once;
- the pod's log records its disk, and its memory apart from the file cache, once a minute.

At most the run now needs about 57 GB of the 80: the real sky's files 3.6 GB, realizations 60 to 69 kept for the
arrival checks 12.1, files in flight 9.7, the brought-down skies 12.3, the sums of squares 16.5, its arrays about 3.

The run is made again from the start, on the same seeds and the same Planck realizations, none of them looked at,
with the same bars. It is still made once: neither start gave anything to look at.

## The third start of the run (2026-11-30): the run was made

The run was started again at 08:41 UTC on the same kind of pod, from a clean tree at 79cbcc5. The small test passed
at 09:12, and the run went on from it and ended at 14:30 with exit status 0. At most 27 GB of the 64 GB of memory
and 38 GB of the 80 GB disk were in use. Its results were committed as they came out (62b2e3e) and judged from the
result alone (cfa0c57): `docs/decisions.md` D12.
