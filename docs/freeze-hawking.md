# The freeze: Hawking points H2

**Frozen at commit** `84bf1a7892a6b8ed1a8e270819551d5f6a725d0f` (the code, `experiments/` and `cmb_analysis/`, as H2b will run it).

**The null's slopes, SHA-256** `a093418b182fed6459d78369b39e7bf46bfdda620a03e252a45118c8d77801e6` (699 null skies, in order of realization, as `experiments.hawking2 check`
recorded it in `docs/data/hawking/h2/null.json`).

Everything H2b does with the real sky, written down before it is read once (`docs/prereg/hawking-h2.md`, with its
amendment 1; D27 to D31). After the owner's go on this document nothing changes: the read refuses to run if any code
has changed since the commit above, if the tree is not clean, if it has run before, if a map or mask is not the file
recorded in `data/SOURCES.tsv`, or if the null's slopes are not the ones above.

## 1. What H2b does, once

`python -W error::RuntimeWarning -m experiments.hawking2 read`, on this machine, from a clean tree.

1. **The real sky:** SMICA 2018's `I_STOKES` at full resolution, in µK, under the common mask (kept above ½), the
   monopole and dipole of its kept pixels taken away.
2. **Its slopes** at the 52 annuli about the 22,002 directions (the Nside 64 pixel centres whose 0.08 rad disc is at
   least 99% kept), an annulus counting only where at least 90% of its pixels are kept (`cmb_analysis/hawking.py`).
3. **A+ and A−** at every annulus, by F made from all 699 null skies' slopes there; the **marginalised A−** (the
   largest over the 52) and **the claim's statistic** (the larger A− at (0.01, 0.02) and (0.01, 0.03)).
4. **The probabilities:** p = (1 + the number of null skies at least the real sky's) / 700, the null skies' own values
   being those `check` made, each by F from the other 698.
5. **The decision** (§7, one threshold, the owner's choice): from the marginalised A−'s p, p ≤ 0.05 means this test
   finds an excess of hot-centred annuli on the real sky, above it none. The claim's reading is judged the same way
   from its statistic's p, reported beside it, and does not replace it.
6. **Reported, deciding nothing** (§8): A+ and every annulus's A± with its p; the five most negative normalised slopes
   (the slope over the null's spread at that annulus) at the annulus giving the marginalised A−, at (0.01, 0.02) and at
   (0.01, 0.03), with their places and the share of null skies whose most negative is more negative; the same at the
   two points both papers name, (θ, φ) = (2.219, 0.012) and (0.204, 2.405), whether or not they are among the
   directions; the checks on the points (section 3); and the reply's setting repeated (section 4).

Everything is written to `docs/data/hawking/h2/result.json` as it comes out, and committed before anything else.

## 2. The null (H2a)

- **699 null skies:** Planck's texture realizations 300 to 999 except 970, which ESA's archive refuses (amendment 1),
  each with this project's noise from seed 84,701 + r. Realizations 300 to 969 were made at 7727abd and the rest at
  84bf1a7; the code that makes a null sky is the same at both (the second changed only which realizations are listed).
- **N1 holds:** the mean of A+ and of A− over the 699 skies and the 52 annuli, each sky judged by F from the other 698,
  is 1.6450 and 1.6451 (bar 1.60 to 1.69; π²/6 = 1.645).
- **The null's spread of the statistics** (quantiles 0.5, 0.87, 0.95, 0.99): the marginalised A−
  4.36, 6.01, 7.13, 9.44; the claim's statistic
  1.97, 3.43, 4.03, 5.04; the marginalised A+
  4.36, 6.04, 7.34, 10.19. So the real sky's
  marginalised A− would need to be above about 7.1 for p ≤ 0.05.
- Directions counted at each annulus: 21,861 to 22,002 of 22,002.
- `null.json`'s own description ("700 … the other 699", realizations "[300, 999]") was written by code made before
  amendment 1; its numbers are the 699's (the realizations used are listed in `null-statistics.npz`, 970 not among them).

## 3. The checks on the points (reported, deciding nothing)

At each reported point and annulus, a map's slope minus SMICA's, in units of the spread of that difference over all
22,002 directions:

- **NILC, SEVEM and Commander**, as they are (they have SMICA's blur), under the common mask.
- **SMICA's two half-mission maps**, under the common mask with the half-missions' missing pixels, against SMICA's full
  map under the same.
- **70, 143 and 217 GHz**: each map and SMICA brought to one Gaussian blur over the whole sky before any mask (D15's
  lesson), a little coarser than the map's own beam, so that neither is sharpened: 14′ for 70 GHz (its own about 13′),
  8′ for 143 (about 7.3′) and 6′ for 217 (about 4.8′), from each map's own beam table (Planck's RIMO files) and its own
  grid's pixels, read to multipole 2048, 4000 and 4000. This is how §8's "brought to the coarser one's blur" is made.

## 4. The reply's setting, repeated (reported, deciding nothing)

SMICA's own mask (the TMASK column of the SMICA file), the mean of its kept pixels taken away as in H1, all 49,152
directions (the reply's rule as written) and its other reading (discs of 0.42 rad at most 1% masked, 15,906), with F
from H1's 200 skies of the reply's kind (D29; building seeds, their digest recorded in the result): the real sky's A− at
the claim's two annuli and marginalised, and its two most significant points at (0.01, 0.02), beside the reply's 8.46,
6.25 and its two points. Not a test: H1 found the reply's pipeline cannot be matched (D29).

## 5. What is known of the real sky beforehand

Nothing of the real sky has been read with this statistic by this project. What is known: the claim's and the reply's
published numbers (A− = 8.46 at (0.01, 0.02) and 6.25 at (0.01, 0.03) in the reply's pipeline; its most significant
points at (0.204, 2.405), 4.8σ, and (2.219, 0.012), 4.7σ); and, from this project's frozen bank, that its smooth member
at 2° to 5° saw nothing unusual on the real sky (D21, D27).

## 6. The files

The real sky's map and mask and the check maps, with their SHA-256 in `data/SOURCES.tsv` (not in the repository);
Planck's texture realizations 300 to 999 but 970, with their SHA-256 in the drive's own `SOURCES.tsv`; the null's slopes
on the local disk (`data/derived/working/hawking2/null/`, about 3 GB), digest above; H1's slopes likewise.
