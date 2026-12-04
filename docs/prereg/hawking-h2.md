# Preregistration: Hawking points H2 — the claim's test, on realistic skies, read once

**Written:** 2026-12-02, after H0 (D28) and H1's two looks (D29, D30), on the owner's word to draft it. **A draft for
his go:** nothing is fetched or run until he agrees it. Every number below is set by a stated rule before any of it is
made, and nothing of the real sky has been read with this statistic.

**Agreed:** 2026-12-03, by the owner: "Agree on the directions rule and let's go 0.05". The decision has one threshold,
at 0.05 (§7), where the draft had two.

## 1. What H2 decides

The claim (An, Meissner, Nurowski & Penrose 2020) is that the real sky holds more small discs with a hot centre,
falling off outward, than a sky without them would: an excess of strongly negative slopes of temperature against
distance over annuli, at 99.98% at two annuli. The reply (Jow & Scott 2020) found the same at those annuli but 87% once
all the annuli tried were allowed for. H1 found that neither number can be carried to another pipeline (D29), and that
Gaussian simulated skies, which both used, give this statistic too light a tail (D30).

H2 asks the same question once, with every choice fixed first:

- **The primary test (the reply's reading, allowing for every annulus):** is the real sky's marginalised A− beyond
  what realistic skies give?
- **The claim's reading, repeated:** is its A− at the claim's own two annuli beyond what realistic skies give?

It decides **whether this test finds an excess of hot-centred annuli on the real sky** (§7). It does not decide
whether Hawking points exist: an excess would say the sky is unusual for this statistic, not why.

## 2. Two steps, each ending with the owner's go

- **H2a, the null.** 700 of Planck's own simulated skies, fresh, made as the real sky is, with the frozen statistic.
  One check of the null (§6). Nothing of the real sky is read. Then the code is frozen (`docs/freeze-hawking.md`) and
  the stage stops for the owner.
- **H2b, the real sky, once.** On his go: the real sky's map read once by the frozen code, which refuses to run if
  any code has changed since the freeze, if the tree is not clean, or if it has run before. Its result is written as it
  comes out and committed before anything else.

## 3. The statistic (`cmb_analysis/hawking.py`, D28; built and checked in H0)

- **The map:** SMICA 2018, full resolution (Nside 2048, `I_STOKES` of `COM_CMB_IQU-smica_2048_R3.00_full.fits`), in µK,
  its SHA-256 checked against `data/SOURCES.tsv`. The claim used Planck's 70 GHz map of 2015 and the reply this one;
  SMICA is the cleaner map of the background, and the 70 GHz map is among the checks (§8).
- **The mask:** the common mask (`COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits`, kept where above ½), as in every stage
  of this project. Not SMICA's own: its holes leave slivers of sky whose annuli give the most extreme slopes (D29).
- **Every map, real or simulated,** has the monopole and dipole of its kept pixels taken away (`healpy.remove_dipole`
  over the kept pixels; neither changes a slope by more than a trace).
- **The slopes:** the least-squares slope of temperature against distance over each annulus's kept pixels (the
  reply's eq. 1), exactly, at the reply's 52 annuli (r1 from 0 to 0.04 rad in steps of 0.005; ε from 0.01 to 0.08 in
  steps of 0.01; r1 + ε ≤ 0.08).
- **The directions:** the pixel centres of the Nside 64 grid whose disc of radius 0.08 rad (the pixels with centres
  within it) is at least 99% kept: **22,002** directions. An annulus counts for a direction only if at least 90% of
  its pixels are kept, which drops 0.02% of direction-annulus pairs, none at the claim's two annuli. *Rule: the reply's
  disc rule, read either way, either keeps directions whose annuli the mask cuts, which makes the test one of the mask's
  edges (D29), or keeps too few for a sky this finely masked. This keeps every annulus whole or nearly so, at the
  outermost reach of the 52.*
- **A+ and A−** at each annulus (the reply's eqs 2 and 3, b = 10,000), with F the distribution of the null skies'
  slopes at that annulus over all their directions, estimated as (the number below, or above, + ½) / (their number +
  1). **A null sky is judged by F made from the other 699** (leaving its own slopes out, exactly); the real sky by F
  made from all 700. *Rule: so that every sky judged is judged by an F it is not part of, as the real sky is.*
- **The marginalised A−** (eq. 4): the largest over the 52 annuli. **The claim's statistic:** the larger of A− at
  (0.01, 0.02) and (0.01, 0.03), one number, so that its probability allows for the claim's two annuli.

## 4. The null skies

| what | source | count |
|---|---|---|
| the texture | Planck's 2018 end-to-end simulations for SMICA, texture realizations 300 to 999 (`dx12_v3_smica_cmb_mc_NNNNN_raw.fits`), never fetched | 700 |
| the noise | this project's noise at full resolution (`skies.full_waves(seed, sky=False)`), seeds 85,001 to 85,700, realization r with seed 84,701 + r | 700 |

*Rules.*

- **Planck's own texture,** because H1 found its tail of this statistic heavier than a Gaussian sky's (D30): a null
  of Gaussian skies would make the real sky look more unusual than it is.
- **This project's noise,** because Planck's 300 noise realizations are spent, and H1 found that noise changes nothing
  in this statistic where annuli are whole (D29, points 2 and 4). It is drawn to the real map's measured strength.
- **700,** every unspent texture realization. The smallest probability the test can give is 1/701 = 0.0014.

Each file is fetched from ESA's archive to the external drive, kept only at its exact size, and its SHA-256 recorded
(`scripts/fetch_sims.sh`, with a new option to fetch the texture alone, since noise realizations stop at 299). About
423 GB; at this machine's present 5.5 MB/s about 21 hours.

**Where.** On this machine, from a clean tree, with numerical warnings as errors, as governed units. The slopes of
700 skies at 22,002 directions take about five hours of one core. A small test of every part, on building seeds and
realizations 0 and 1 (spent), is made first, and the run only if it passes.

## 5. The probabilities

For each statistic T (the marginalised A−, the claim's statistic, and every one reported in §8), the probability of a
sky at least as extreme as the real one is

    p = (1 + the number of null skies with T at least the real sky's) / 701.

## 6. H2a's check of the null (a prediction; it decides whether H2b may go on)

- **N1.** The mean of A+ and of A− over the 700 null skies and the 52 annuli, each judged by F from the other 699,
  is between **1.60 and 1.69**. *(π²/6 = 1.645 if F is right. H1's skies judged by F from their own kind gave 1.642 to
  1.644 (D29); judged across kinds, 1.54 to 1.89 (D30). 1.60 to 1.69 holds a null of one kind and refuses a mixture.)*

If N1 does not hold, nothing is frozen: what came out is reported and the stage stops for the owner.

## 7. The decision (H2b)

From the marginalised A−'s probability p, with one threshold (the owner's choice, 2026-12-03):

- **p ≤ 0.05: this test finds an excess** of hot-centred annuli on the real sky. The checks (§8) then say whether it
  is the microwave background.
- **p > 0.05: this test finds no excess.**

The p itself is reported, beside the conventional 3σ (0.0027) for comparison. **The claim's reading** is judged by the
same threshold from the claim's statistic's p. It is reported beside the primary
test and does not replace it: the claim chose its two annuli on this same sky (in another map of it), so no later test
at those annuli escapes that choice; only the marginalised test does.

*What each side expects.* If the claim is right, both probabilities are small: the claim's 99.98% would give the
claim's statistic p at the floor, 0.0014. If the reply is right, the marginalised p is near 0.13 or above, and higher
still on Planck's skies than on its Gaussian ones (D30).

## 8. Reported, deciding nothing

- **A+**, the same way (an excess of cold-centred annuli), and each annulus's A− and A+ with its probability.
- **The real sky's most significant points:** the five most negative normalised slopes (a over the null's spread at
  that annulus) at the annulus giving the marginalised A−, and at (0.01, 0.02) and (0.01, 0.03): place, value, and the
  share of null skies whose most negative value at that annulus is more extreme. The same at the two points both papers
  name, (θ, φ) = (2.219, 0.012) and (0.204, 2.405).
- **The checks on those points:** their slope in NILC, SEVEM and Commander, and in SMICA's two half-mission maps, each
  against SMICA's, in units of the spread of that map's slope differences from SMICA over all directions; and in
  Planck's 70 GHz (the claim's map), 143 and 217 GHz maps, with each map and SMICA brought to the coarser one's blur
  over the whole sky before masking (D15's lesson).
- **The reply's setting, repeated on the real sky:** SMICA's own mask, all 49,152 directions (the rule as written)
  and the other reading, F from H1's 200 skies of the reply's kind (D29): the real sky's A− at the claim's two
  annuli and marginalised, and its two most significant points, beside the reply's 8.46, 6.25 and its two points. This
  is not a test (H1 showed the reply's pipeline cannot be matched); if the points agree, the two pipelines see the same
  features.

## 9. If something does not hold

Nothing is adjusted and re-run until it holds. What came out is reported as it came out, and the stage stops for the
owner with it. The real sky is read once.

## 10. What is kept

`docs/data/hawking/h2/`: H2a's null (the A± of every null sky at every annulus, the null's spread at each annulus, the
check N1 judged, a manifest, and the fetched files' SHA-256); H2b's result as it came out. The null skies' slopes (about
3 GB) stay on the local disk, and can be made again, bit for bit, from the code, Planck's files and the seeds.

## Amendment 1 (2026-12-04, before the null was checked or anything of the real sky read)

**Realization 970 cannot be had.** ESA's archive refuses `dx12_v3_smica_cmb_mc_00970_raw.fits` (HTTP 401) every time,
while its neighbours come whole; ten tries over two passes. No unspent realization can stand in for it (300 to 999 are
all this test's, 0 to 299 spent). So the null is **the 699 others**: each judged by F from the other 698, the real sky
by F from all 699, and p = (1 + the number of null skies at least the real sky's) / 700, whose floor is 0.0014 as
before. Seed 85,671, which would have been 970's noise, is not used. Nothing else changes. The 670 null skies made
before this (realizations 300 to 969, at 7727abd) are kept: the code that makes a null sky is unchanged; only the list
of realizations is.
