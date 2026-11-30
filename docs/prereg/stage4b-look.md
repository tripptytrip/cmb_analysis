# Stage 4b: realistic skies — the first look

**Not a preregistration.** A first look claims nothing. This file says what will be looked at and how, written on
2026-11-29 before any of this stage's code and before any of Planck's simulated skies is fetched, so that the look
is not shaped by what it finds. What it finds chooses what the registered run of 4b registers, and that run is made
on seeds and simulated skies nobody has looked at.

The owner gave the go on 2026-11-29 (`docs/decisions.md` D10): "4a stands, Merge, go on 4b", for 4b as D10
recommended it, including the two parts that needed his word (fetching 300 of Planck's simulated skies, and a
likeness check of our finer skies against the real sky).

## 1. What the stage is for

The bank of six (D10) and its calibration, the spread of every filter at every cell and the thresholds, come from
our own simulated skies. The real sky differs from them in three ways the bank could feel.

1. **How the mask gets in.** The real map is masked at full resolution and then smoothed. Our skies are smoothed
   first and then weakened by the smoothed mask (D9 calls it the short way). D9 argued that the short way errs on
   the careful side, and said that 4b would measure it.
2. **What the sky holds.** The real texture is lensed, the real noise is stronger near the ecliptic than near its
   poles, and the real map went through SMICA's processing. Planck's own simulated skies carry all of that.
3. **Whatever else the real sky holds** (leftover Galaxy, faint sources). Only the real sky can show it, and the
   bank must not see the real sky before stage 7. So it is compared through statistics only, as stage 0 did.

And one thing D9 asked for before the freeze: **the two shapes the theory names that are not among the six.**

## 2. What stays as it was

The bank of six and its setting (D10): the finer map (Nside 512, 20′) not cut; the filters for the sharp disk and
the 0.25° blur read to multipole 1024 on Nside 512, the other four to 256 on Nside 128; thresholds shared out by
radius, one factor for the bank. The found rule, hidden and clear, the cells a method searches, the strength-to-find
and the half-found strength, as in `docs/prereg/stage3.md` §3.

**The calibration** for the look is stage 4a's look's (`docs/data/stage4/look1/`): spreads from seeds 1 to 400,
thresholds from 1,001 to 2,000, our planting skies 2,001 to 2,300, 60 places from seed 21. The spreads were not kept
and are worked out again; the thresholds and our skies' strengths-to-find were kept, and are used again only if a
few skies worked out again here give the same bits.

## 3. Planck's simulated skies

**What they are.** Planck's 2018 end-to-end simulations (FFP10) for SMICA: realizations of the lensed texture, and
separately of the instrument noise, each put through SMICA's own processing to give a full-resolution map (Nside
2048, RING order, K_CMB), with I, Q and U. Files `dx12_v3_smica_cmb_mc_NNNNN_raw.fits` and
`dx12_v3_smica_noise_mc_NNNNN_raw.fits`, from the ESA archive. One simulated sky is texture realization i plus noise
realization i.

**Which.** Realizations 0 to 299 of each: 600 files of 604 MB. *Rule: the noise realizations stop at 299, and the
owner agreed to 300 (D10).* They are fetched in the order 0, 1, 2, … with the texture and the noise of each
realization one after the other.

- **The look uses realizations 0 to 59.** 60 to 299 are kept for the registered run, and recorded so in
  `docs/seeds.md`.
- The files as delivered are kept on the 8 TB drive, with their sizes and SHA-256 sums.

**How a simulated sky is brought to the finer map: exactly as the real sky will be.** The intensity (in µK), the
average of the pixels the common mask keeps taken away and the masked pixels set to zero, at full resolution; the
waves to multipole 1535; each wave rescaled from SMICA's blur and the full grid's pixel factor to the finer map's;
rebuilt on Nside 512; not cut. The texture and the noise are brought down separately and added, which is the same
thing since every step is linear.

**Checked on arrival:** each file's exact size, that it reads as a map of Nside 2048 in RING order in K_CMB, and,
on the first realizations, that its strength at each multipole is what the model and SMICA's blur say. *Why the
last: the files do not say which blur they carry.*

## 4. Our own skies, masked at full resolution

For the same seed, our sky made two ways:

- **the short way,** as every sky so far: the finer map's waves, weakened by the smoothed mask;
- **the long way,** as the real sky is: the same sky at full resolution (Nside 2048, waves to multipole 4096, with
  SMICA's blur and the full grid's pixel factor), masked there, then brought to the finer map as in §3.

The finer skies are drawn multipole by multipole (D9), so the waves of the full-resolution sky up to multipole 1535
are exactly those of the short way's sky: the two differ only in how the mask gets in, and in waves above 1535,
which reach the finer map only through the mask. The noise above multipole 1535 is measured from the half-mission
difference, as below it.

## 5. What is measured

On each kind of new sky (Planck's, and ours made the long way), with the calibration from our skies made the short
way:

1. **Spreads.** Each filter's output spread on the new skies over its spread on ours, cell by cell; reported as the
   median over cells in the clear (the filter's answer to its own pattern there 0.95 or more) and over cells near
   the edge (0.70 to 0.95), by filter and radius.
2. **Highest scores and false alarms.** Each new sky's highest score of each filter at each radius, as set B
   measures them; the median over skies, new over ours. And how far each new sky's highest score comes to the
   bank's thresholds: the share of new skies that reach one (1 in 20 is what the thresholds are set for), and the
   median.
3. **Found strengths.** The same patterns at the same places, planted in the new skies: the bank's half-found
   strength over its half-found strength in ours.

For our own skies made both ways the three are also taken pair by pair: the same sky, long way over short way.

4. **Patterns made the long way.** For the first 10 of the 60 places and all 66 kinds: the oracle's answer to the
   pattern, and the bank's push on its score at the cells that count, for the pattern made at full resolution and
   masked there, over the same made the short way. *Why only these: every planting above uses patterns made the
   short way, and this says whether that matters.*

5. **The theory's two shapes,** at the eleven radii, planted in our skies:
   - **the rounded ramp:** the ramp seen through a Gaussian blur 1° wide. *Rule: the smoothing length the theory
     gives (about 1°, Osborne, Senatore & Smith 2013; a ring 1.2 to 1.3° wide, Kleban, Levi & Sigurdson 2011).*
   - **the squared start:** the ramp squared, ((cos θ − cos R)/(1 − cos R))² inside R, nothing outside, 1 at the
     centre. *Rule: the middle of the range the simulations give for how the signal starts at the edge (a power
     of 1 to 2, Wainwright et al. 2014b).*

   For each: the bank's half-found strength over the mark's (the shape's own matched filter, searched, reading to
   256 like the ramp's), and the mark's over the oracle's. Their size is where they fall to half their central
   value, as for every shape.

6. **The likeness check, rehearsed.** Stage 0's kind of statistics, on the finer map:
   - the strength in four bands of multipoles, 250–399, 400–599, 600–799 and 800–1023, each multipole counted by its
     number of waves; *rule: the last band of stage 0, then bands of 200 to the top the bank reads;*
   - the spread, skewness and kurtosis of the pixels whose mask share is 0.9 or more, and the edge statistic (the
     spread of those under 0.99 over those at 0.99 or more);
   - and the noise: the spread of the half-mission half-difference brought to the finer map, over the average of
     200 noise-only skies.

   A sky's statistics are placed among those of 2,000 of our skies, and judged by stage 0's rule scaled to 2,000
   (a value is outside if fewer than 3 skies lie beyond it on either side; the check passes if none is beyond all
   and at most one is outside). The stand-ins, none of them the real sky: the 60 Planck skies; 100 of our skies made
   the long way; 100 of ours made the short way (does it cry wolf?); 100 made 5% too strong, and 100 made without
   the finer grid's pixel factor (has it teeth?).

**Reported beside them:** the spread of each new kind of sky's map itself, its pseudo-spectrum against ours, and the
time each step takes.

## 6. Sizes and seeds

| | what | seeds or realizations |
|---|---|---|
| calibration | spreads; thresholds | 1 to 400; 1,001 to 2,000 (4a's look) |
| our planting skies | | 2,001 to 2,300 (4a's look); 60 places, seed 21 |
| Planck's skies | | realizations 0 to 59 |
| our skies made both ways | spreads, highest scores, planting | 3,201 to 3,300 |
| the likeness table | | 4,001 to 6,000 |
| the likeness stand-ins | short way; 5% too strong; no pixel factor | 6,001 to 6,100; 6,101 to 6,200; 6,201 to 6,300 |
| | long way | 3,201 to 3,300 (as above) |

All building seeds (below 10,000). *Rule for the sizes: enough to see what each difference is to a point or so,
and no more; the registered run sizes its sets from what the look finds.*

## 7. Where

On this machine, one core at a time under the governor, while the files arrive. A pod only if the owner agrees to
its cost first.

## 8. What the look hands on

- Whether our skies, made the short way, can calibrate the bank for skies like Planck's and like the real one, and
  how near.
- Whether the short way can stand at the freeze, or skies must be made the long way.
- What the bank needs to find the theory's two shapes, against their own filters.
- Whether the likeness check on the finer map does what it should, ready to be registered.
- A proposal for the registered run of 4b: the predictions, their bars by rule, and the sizes, on Planck's
  realizations 60 to 299, fresh seeds, and the real sky's statistics once. Before it, the look's own uncertainty is
  measured, as stage 3 learned to (D7).

## After the look (2026-11-29)

The look was run as written, on a pod (the owner agreed; this machine could not give it a core), at 9dabcb2, in 160
minutes, for $1.01 (`docs/data/stage4b/look1/`). What it found is in `docs/decisions.md` D11. In a line: Planck's
skies behave like ours for the bank (0.987 to 1.008), how the mask gets in changes nothing the bank finds (0.999 to
1.003) but takes 2% and 6% off the two top bands of the likeness check, so the registered check is made with skies
brought down the long way; the bank needs at most 8% more than the theory's two shapes' own filters.

Two changes from §5 that the look itself made, before any number was seen: the noise skies are compared over the
pixels deep inside the mask in the registered run (the look compared them over all the pixels the mask keeps), so
that the real half-difference, under the half-mission mask, and our noise skies, under the common mask, are
compared over like pixels; and the pod job kept the files of the first ten realizations for the arrival checks.

The look's own uncertainty was measured before anything was registered on it (`experiments/stage4b_bars.py`,
`docs/data/stage4b/look1/bars.json`), and the judging of the registered run was tried on the look's result
(`docs/data/stage4b/look1/predictions.json`, which claims nothing: the bars were set from this same result).

