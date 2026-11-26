# Preregistration: stage 0 — are our empty skies like the real one?

**Written:** 2026-11-25, before any of it is built (`docs/decisions.md` D1). Every number below is set by a stated
rule. The run is made from the commit that follows this one, on seeds nobody has looked at.

## 1. What this stage decides

Every later stage sets its thresholds on simulated empty skies. If those skies differ from the real one in how strong
the texture is at each size, every threshold is wrong and a search will report chance as signal, or miss a signal.
So before any method is built, the empty skies are compared with the real sky on a fixed list of statistics.

This is one of the three places where the real sky is read before the last stage (`docs/plan.md`, rule 1). It is read
here only to be compared with the model, never to set anything.

## 2. Working maps: how any sky is brought to a coarse grid

Stages 1 to 3 work on coarse maps. A coarse map is a full map smoothed and resampled. Planck's own analyses use fixed
pairs of grid and smoothing, and so do we. *Rule: Planck's pairs.*

| name | grid (Nside) | pixels | smoothing (FWHM) | waves kept (multipole up to) |
|---|---|---|---|---|
| base | 256 | 786,432 | 40′ | 767 |
| w128 | 128 | 196,608 | 80′ | 383 |
| w64 | 64 | 49,152 | 160′ | 191 |
| w32 | 32 | 12,288 | 320′ | 95 |
| w16 | 16 | 3,072 | 640′ | 47 |

*Rule for the waves kept: three times Nside, less one, the most the grid can hold.*

**From the full map to the base.** In order:
1. Take away the average of the unmasked pixels, then set every masked pixel to zero. *Why first: the cleaned map is
   thousands of µK wrong along the Galactic plane, and smoothing an unmasked map would spread that outwards.*
2. Split the map into waves, up to multipole 767.
3. Multiply each wave by (the new smoothing × the new grid's pixel factor) ÷ (the map's own blur × its own pixel
   factor). The map's own blur is the `INT_BEAM` table in the SMICA file. That table is zero at multipoles 0 and 1,
   so there the blur is taken as 1.
4. Rebuild the map on the base grid.

**The base mask.** The full mask goes through steps 2 to 4 as if it were a map. The result, called **w**, says for
each base pixel what share of the sky that fed it was unmasked. A base pixel is kept if w is at least 0.9.
*Rule: Planck's threshold.* So a kept pixel near the mask's edge is up to 10% weaker than it would be on a whole sky.

**From the base to the coarser maps.** The masked base map (masked pixels at zero, average of the kept pixels taken
away) goes through the same steps 2 to 4 with the base's smoothing and pixel factor in place of the full map's. The
base mask goes through them too, and a coarse pixel is kept if its value is at least 0.9.

Real and simulated skies go through exactly the same code from the base down.

## 3. The empty sky

An empty sky is made on the base grid from one seed.

- **The background.** One random wave for every multipole 2 to 767 and every m, with the strength the best-fit model
  gives (Planck's file `COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt`, column
  TT), then multiplied by the base smoothing and the base pixel factor. Stream `sky`.
- **The instrument noise.** One random wave for the same multipoles, with the strength of the noise in the full map,
  then multiplied by the same factor as in step 3 above. The noise's strength is measured from half of the
  difference of the two half-mission maps, outside the common mask and the half-mission missing-pixel mask, divided
  by the share of sky used, and averaged over bands of multipoles of width max(4, a fifth of the multipole). Stream
  `noise`. It can be switched off, and is then not drawn.
- **The mask's edge.** The map built from those waves is multiplied by w, then masked pixels are set to zero and the
  average of the kept pixels is taken away. *Why: the real base map was masked before it was smoothed, which weakens
  it near the mask's edge by the share w. Multiplying by w copies that at no cost.* Whether the copy is good enough
  is one of the things checked (the edge statistic below).

Nothing else is random.

## 4. What an empty sky leaves out

Leftover emission from the Galaxy and from faint point sources. The way the noise is stronger near the ecliptic plane
than near its poles (the empty sky's noise is the same everywhere). Anything in the real sky that is not a Gaussian
random texture with the model's strengths. At these smoothings the noise is about one part in ten thousand of the
variance, so the second omission cannot matter here. It will at full resolution, which is stage 4's business.

## 5. The statistics

All are computed by one function from a masked base map, so the real sky and every simulated sky are treated alike.

**Twenty-eight that decide the stage:**

- **Band strengths (8).** The masked base map is split into waves and the squared strength is averaged over each
  band of multipoles, each multipole counted by its number of waves: 2–4, 5–9, 10–19, 20–39, 40–79, 80–149,
  150–249, 250–399. *Rule: bands that double, stopping where the base smoothing has removed 98% of the strength.*
- **For each of the five working maps (20):**
  - *spread:* the standard deviation of the kept pixels;
  - *skewness* and *kurtosis* of the kept pixels (third and fourth moments about the mean, over the spread cubed and
    to the fourth, the kurtosis less 3);
  - *edge:* the spread of the kept pixels whose mask share is below 0.99, divided by the spread of those at 0.99 or
    above. If either group has fewer than 50 pixels the statistic is **not tested** for that map.

**One more that decides it, by a different rule:**

- **Noise.** The spread of the real half-mission half-difference, brought to the base grid like any map (with the
  missing-pixel mask as well), divided by the average spread of 200 simulated noise-only skies under the same mask.

**Reported, deciding nothing:** the share of sky each working mask keeps, and the real and average simulated value
of every statistic.

## 6. The run

- **10,000 empty skies**, seeds 10,001 to 20,000, each giving its 28 statistics. *Rule: enough that a 3-sigma edge
  is marked by 13 skies on each side.*
- **300 stand-in skies** for the predictions of §8: seeds 20,001 to 20,300.
- **200 noise-only skies:** the first 200 seeds of the 10,000, noise stream only.
- One core, on this machine, under the governor. The cost is measured on seeds 1 to 20 before the run starts.
- From a clean tree, with numerical warnings as errors.

## 7. The pass rule

For each of the 28 statistics, count how many of the 10,000 simulated values lie below the real one.

- The real value is **outside** if fewer than 14 simulated values lie below it, or fewer than 14 above. That is the
  central 99.73%, three sigma.
- It is **beyond all** if no simulated value lies below it, or none above.

**The stage passes if** no statistic is beyond all, at most one is outside, and the noise ratio is between 0.85 and
1.15. *Rule for the count: with 28 statistics, one outside by chance happens about once in fourteen runs; two is
rare. Rule for the noise: it is a part in ten thousand of the variance, so 15% is ample.* A statistic that is not
tested counts as neither.

## 8. Predictions

- **P1.** The real sky passes.
- **P2. The check does not cry wolf.** Each of 100 stand-in skies drawn from the model itself (seeds 20,001 to
  20,100), put in the real sky's place, is judged by §7 without the noise rule. At least 96 pass.
- **P3. The check has teeth.** 100 stand-ins whose background is 5% stronger in squared strength at every multipole
  (seeds 20,101 to 20,200). At least 95 fail.
- **P4. It catches a plausible mistake.** 100 stand-ins built without the base grid's pixel factor on the background
  (seeds 20,201 to 20,300). At least 95 fail.

## 9. Known in advance

The real sky has less large-scale strength than the model's average. Planck reports the spread on the coarsest grids
as low at about the 1% level, and earlier in this project the spread of the map smoothed to 10° measured 31.8 µK
against the model's 38.8 µK. So the spread at w16 and w32, and the bands 2–4 and 5–9, are expected on the low side,
somewhere around two sigma. That is a known property of our sky and does not by itself fail the stage.

## 10. If it does not pass

Nothing is adjusted and re-run until it passes. The failing statistics are reported as they came out.

- If the only statistics outside are spreads at w16 or w32, or the bands below multipole 10, all on the low side,
  that is the known large-scale deficit and no fault of the simulator. The stage stops for the owner to choose
  between keeping the model's strengths (thresholds for the largest patterns then come out cautious) and replacing
  the model's strengths at the largest scales by the measured ones.
- Anything else is a fault in the empty skies or in the working maps. It is diagnosed on seeds below 10,000, the fix
  is written here as a dated amendment, and the run is repeated on seeds that have not been used.

If P2, P3 or P4 fails, the check itself is at fault and P1's result is not relied on until it is mended.

## 11. What is kept

`docs/data/stage0/`: the 28 statistics of every simulated sky, the real sky's values and their counts, the verdicts
of the 300 stand-ins, and a manifest. `cmb_analysis/inputs/`: the model's strengths, the map's blur, the measured
noise strengths and the working masks, which every later stage builds its skies from. The real sky's working maps
stay on the local disk and are not put in the repository.

## Amendment 1 (2026-11-26): the check's own tests on 1,000 stand-ins each

**Written:** 2026-11-26, after run 1 and its diagnosis (`docs/decisions.md` D2), before the repeat is built or run.
Sections 1 to 11 stand as they were written and are not edited. Where this amendment differs from them, it governs
the repeat.

**What run 1 showed.** P1, P2 and P4 held. P3 did not: 94 of 100 stand-ins made 5% too strong failed, where at least
95 were predicted. By §10 the check is then at fault, and P1 is not relied on until it is mended.

**What the diagnosis found** (not registered: run 1's table, and new skies on building seeds 1 to 2,000). The pass
rule fails a sky drawn from the model 1.6% of the time, and a sky made 5% too strong 97.4% of the time (9,731 of
10,000 and 979 of 1,000). So the rule is as sharp as P3 took it to be, and the fault is in §8: 100 stand-ins are too
few for bars this near the true rates. A sound check misses "95 of 100" one time in twenty, and a check catching
only 93% would clear it 29 times in 100. §8's bars were also set by judgment, with no rule stated.

**The change, and the only one.** P2, P3 and P4 are each tested on 1,000 stand-ins in place of 100. The bars are the
same shares as in §8. *Rule for 1,000: enough that a check two points under its bar clears it less than one time in
100. 500 are too few (4 times in 100); 1,000 do (6 times in 1,000 for P3, 3 in 1,000 for P2).*

The working maps (§2), the empty sky (§3), the 28 statistics and the noise ratio (§5) and the pass rule (§7) are not
changed. A 29th statistic that the diagnosis tried is not added (D2 says why).

**The repeat (run 2).** The whole run again, on seeds nobody has looked at:

- 10,000 empty skies, seeds 30,001 to 40,000;
- 3,000 stand-ins: seeds 40,001 to 41,000 for P2, 41,001 to 42,000 for P3, 42,001 to 43,000 for P4;
- 200 noise-only skies: the first 200 seeds of the 10,000, noise stream only;
- one core, on this machine, under the governor, from a clean tree, with numerical warnings as errors. 13,000 skies
  at a quarter of a second each: about 55 minutes.

**Predictions for run 2.**

- **P1.** The real sky passes (§7, with the noise rule). This is not a second test of the real sky: its 28 values
  are the same numbers as in run 1, and only the table they are placed in is new. It shows whether run 1's verdict
  hung on its particular 10,000 skies.
- **P2.** Of the 1,000 stand-ins drawn from the model, at least 960 pass.
- **P3.** Of the 1,000 stand-ins made 5% too strong, at least 950 fail.
- **P4.** Of the 1,000 stand-ins built without the base grid's pixel factor, at least 950 fail.

What the diagnosis leads me to expect: about 984 pass in P2 (give or take 4), about 974 fail in P3 (give or take 5),
and all 1,000 fail in P4.

**Stage 0 passes if all four hold in run 2.**

**If one does not, nothing further is run.** If it is P1, §10 applies as written. If P2, P3 or P4 misses on 1,000
stand-ins, the check's rate really is on the wrong side of its bar, and the stage stops for the owner to choose
between a sharper check and a larger excess as the least the check is asked to see.

**What is kept,** beyond §11: each stand-in's 28 statistics and its verdict, so that a miss can be read without
making the skies again. Run 2's results go to `docs/data/stage0/run2/`; run 1's are in `docs/data/stage0/run1/`.
