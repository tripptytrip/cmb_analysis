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
