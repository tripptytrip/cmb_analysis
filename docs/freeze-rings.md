# The freeze: the rings, R2

**Frozen at commit** `65e6b998e75158cf57bafe055036c3d572e8407f` (the code, `experiments/` and `cmb_analysis/`, as R2b will run it).

**The null's statistics, SHA-256** `5b261fce62be6985bcd53ab506b97b2283a0eb99f64f3088a2f1d511ee395db5` (the 1,000 null
skies' statistics, the arrays' bytes in seed order, as `experiments.rings2 judge-null` recorded it in
`docs/data/rings/r2/null.json`).

Everything R2b does with real skies, written down before any is read (`docs/prereg/r2.md`, agreed 2026-12-21; D44 to
D48). After the owner's go on this document nothing changes. Both of R2b's commands refuse to run if any code has
changed since the commit above or if the tree is not clean, and neither runs twice. The reading also refuses to run
before the reproductions are written, if the null's statistics are not the ones above, if the null's A± are not the
ones in `docs/data/rings/r2/null-statistics.npz`, or if a map or mask is not the file recorded in `data/SOURCES.tsv`
(each map is checked as it is loaded).

## 1. What R2b does, in order

Both steps run on this machine, from a clean tree, as `systemd-run` units under the governor. Each writes its result
as it comes out, and the result is committed before anything else.

### Step 1: the claims' own numbers on their own maps (reported, deciding nothing)

`python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 reproduce`

1. **The maps.** Four public maps, fetched to `data/raw/` and each kept only at the size its server or IRSA reports.
   Their SHA-256 is recorded in the result:
   - WMAP's 7-year W band (`wmap_band_imap_r9_7yr_W_v4.fits`, NASA's LAMBDA), the map DeAbreu et al. used;
   - Planck 2015's Commander and SMICA maps (`COM_CMB_IQU-commander-field-Int_2048_R2.01_full.fits`,
     `COM_CMB_IQU-smica-field-Int_2048_R2.01_full.fits`) and its 70 GHz map (`LFI_SkyMap_070_1024_R2.01_full.fits`),
     from ESA's archive.
2. **DeAbreu et al.'s count** (N3 and N4) on WMAP's W band and on Commander 2015, read as they read it:
   - the monopole and dipole of |b| ≥ 20° taken away;
   - 20′ more, and Nside 512's pixel window if the map is finer than Nside 512; read at Nside 512;
   - only |b| < 20° cut, and every ring read.

   It is set against their 228 and 166.
3. **An et al.'s percentages** (their table 2, the theoretical spectrum): A+ and A− at the seven γ for Planck 2015's
   70 GHz and SMICA maps.
   - **Each map, made their way:** the monopole and dipole of the common mask's kept sky taken away, ℓ ≤ 1,500, Nside
     1024 (from 2048 by averaging where the map is at 2048).
   - **The skies it is set against:** 200 of their kind for each map. Gaussian, from the theoretical spectrum, without
     noise, with their beam: 13′ for 70 GHz (building seeds 8,201 to 8,400) and 5′ for SMICA (8,401 to 8,600).
   - **The reading:** under R0's ring-type mask and about its 15,897 centres. The percentage is the share of their kind
     with A below the map's, each of their kind judged by F from the others.

Written to `docs/data/rings/r2/reproduce.json`. Any mismatch with the published numbers is reported with it, before the
reading.

### Step 2: the registered reading, once

`python -W error::RuntimeWarning -W ignore::SyntaxWarning -m experiments.rings2 read`, after step 1 is committed.

1. **The real sky.** Planck 2018 SMICA's `I_STOKES` (`COM_CMB_IQU-smica_2048_R3.00_full.fits`), in µK. The common mask
   is `COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits`. Both are checked against `data/SOURCES.tsv`.
2. **Its statistics**, by `prepared` and `statistics_of_batch`, the functions that made every null sky:
   - **The map.** The monopole and dipole fitted on the common mask's kept pixels are taken away everywhere.
   - **The circles' count, N3 and N4.**
     - The map is zeroed outside the common mask, given 20′ and Nside 512's pixel window, and read at Nside 512.
     - The centres are the 8,064 Nside 32 pixel centres with |b| ≥ 20°. The pixels read are those the common mask
       keeps whole, at |b| ≥ 20°.
     - A ring is read only if at least half its pixels are kept.
   - **The twist.** N3 at S = 0, ±2°, ±5°, ±10°, ±20° in the claim's own setting: the whole map, only |b| < 20° cut,
     every ring read. **R** is the mean of N3(S)/N3(0) over the eight S.
   - **The ring-type structures.**
     - I at γ = 0.10 to 0.34, in steps of 0.04, about R0's 15,897 centres.
     - The whole map is taken to ℓ ≤ 1,500 at Nside 2048 and brought to 1024, under GAL070 with the 70 GHz point
       sources.
     - Î = I/σ_γ, with the map's own spread. A+ and A− at each γ come from F made from all 1,000 null skies' Î.
     - **T** is the largest of the 14.
3. **The probabilities.** p = (1 + the number of null skies at least as extreme) / 1,001.
   - They are upward for N3, N4, A± and T, and downward for R.
   - The null skies' own A± are those `judge-null` made, each sky by F from the other 999.
4. **The decision** (§7: one threshold, 0.05, for each of the three primary tests):
   - **N3's p ≤ 0.05:** this test finds an excess of concentric low-variance circles.
   - **R's p ≤ 0.05:** this test finds that the real sky's circles fall with twisting more than ordinary skies' do.
   - **T's p ≤ 0.05:** this test finds an excess of ring-type structures, with the search allowed for.

   If the real sky is ordinary, at least one of three tests falls below 0.05 about one time in seven (1 − 0.95³ =
   0.14), and that is said with the result. The claims' own readings, N4 and A− at γ = 0.14, are judged by the same
   threshold and reported beside the primary tests; they do not replace them.
5. **Reported, deciding nothing** (§8):
   - N3 and N4 at each S in the twist's setting, with the null's quantiles of N3(S)/N3(0);
   - each γ's A+ and A− with its p;
   - **the Cold Spot:** A± at every γ, A− at 0.14 and T with the 433 ring-type centres within 15° of (209°, −57°) set
     aside, against the null with the same centres set aside;
   - **the largest scales:** N3, N4 and the ring-type statistics with the multipoles to ℓ = 7 taken away. The fit is on
     the common mask's kept pixels, and every null sky is treated alike;
   - **An et al.'s twist:** the ring-type statistics at S = 2°, 5° and 10°, against the null twisted alike. The map is
     zeroed outside the ring-type mask, map and mask are twisted together, and a pixel is kept where the twisted mask
     exceeds ½;
   - **the centres that carry it:**
     - which centres: the real sky's five with the most separate low rings, and its five with the most negative Î at
       0.14, with their places;
     - the same quantities at those centres in NILC, SEVEM, Commander and SMICA's two half-mission maps (Planck 2018);
     - how: each map is read by the same code under the same masks. The half-mission maps hold a value at every pixel
       (none unseen or zero, checked 2026-12-21 by reading only which pixels are finite). Their missing pixels
       (1,991,662, of which 1,606,505 are in the common mask's kept sky) are read as they are, since §8 asks for the same
       code. The Hawking read set them aside; an R3 check on any flagged centre would do the same.

Written to `docs/data/rings/r2/result.json`.

## 2. The null (R2a)

- **1,000 null skies, seeds 87,001 to 88,000.** They are the generator's skies (`lensed.lensed_sky`, this project's
  cosmology, A_L = 1, Planck's uneven noise).
  - **Where and when.** On a pod, at commit `2eb0dc1`, with 24 workers, from 09:41 to 12:03 on 2026-12-21. All 1,000
    were made (`docs/data/rings/r2/pod/`; D48).
  - **The same code at the frozen commit.** The code that makes and reads a null sky computes the same at the commit
    above. The commits since changed, in `experiments/rings2.py`:
    - the description at its head;
    - a switch, `FORGET_GEOMETRY`, set only by R2b's commands, with two lines in `cached_sums` that use it: each
      geometry file is dropped from the page cache after it is read, and nothing computed changes;
    - its code after `cmd_done`: the judging, the null's record, the reading and the reproductions.
  - **The same numbers here.** Seed 87,001, made again on this machine, gave statistics identical to the pod's.
- **N1 holds.**
  - The mean of A+ and A− over the 1,000 skies and the 14 cells, each sky judged by F from the other 999, is 1.6617,
    with a standard error of 0.0495.
  - That is 0.34 standard errors from π²/6 = 1.6449. The bar is 3.3 standard errors: 1.482 to 1.808.
- **The null's spread,** and what the real sky must reach for p ≤ 0.05:

  | statistic | the null | for p ≤ 0.05 |
  |---|---|---|
  | N3 | median 173 (mean 177, sd 42, from 77 to 352) | N3 ≥ 253 |
  | N4 | median 10 | N4 ≥ 22 |
  | R | median 0.998 (mean 1.002, sd 0.067, lowest 0.783) | R ≤ 0.8957 |
  | T | median 7.92 | T above 34.52 |
  | A− at 0.14 | median 0.12 | above 7.82 |

  - **N3(S)/N3(0) pooled over the 1,000 skies** is 0.985 to 1.005 at every S.
  - **The 2013 paper's real sky** fell to 0.30 to 0.33 at ±2° and to 0.09 to 0.10 at ±20°.
- **The files.**
  - `null.json`: N1, the quantiles and the digest.
  - `null-skies.tsv`: each sky's counts and R.
  - `null-statistics.npz`: each sky's A+ and A− at every γ for every variant. Its SHA-256 is
    `961068e6337954631f174d4cc47e1ddead50b1aeb06296e2aae66abb2813d7bf`, and the reading refuses a different copy.

## 3. What the code was tried on

Both of R2b's steps were run at the commit above on stand-ins: generator skies on building seeds in place of the real
maps, with every centre.
- **The reading** (`standin`) ran on seed 8,000 against this null. Its "other map" was the same sky with fresh noise.
  The result is in `docs/data/rings/r2/standin/standin-8000.json`. It was ordinary on every test:
  N3 205 (p = 0.24), R 0.923 (p = 0.11) and T 11.2 (p = 0.36); N4's p 0.49 and A−'s at 0.14 0.83.
- **The reproductions** (`reproduce-standin`) ran on seed 5 in place of the four maps, with four skies of An et al.'s
  kind for each blur (seeds 9,001 to 9,008). It ran through in ten minutes: the count, 133 and 8, on both stand-in
  maps (the WMAP one at Nside 512), and An et al.'s percentages, in steps of 25 with four skies
  (`docs/data/rings/r2/standin/reproduce-standin.json`).
- **Memory.** This machine has about 30 GB, so the reading takes the null one variant at a time and the other maps
  one at a time, and the geometry is not left in the page cache (D48). The first stand-in, without these, was killed by
  systemd-oomd.

## 4. What is known of the real sky beforehand

- **Never computed on a real map by this project:** neither ring statistic, on Planck 2018 SMICA or any other.
- **The claims' and replies' published numbers:**
  - Gurzadyan and Penrose's 352 centres with three or more low rings and 56 with four or more, on WMAP, in their own
    setting (2013).
  - DeAbreu et al.'s 228 (WMAP's 7-year W band) and 166 (Commander 2015), in theirs.
  - An et al.'s A− at γ = 0.14: 99.7% for the 70 GHz map against skies from the binned spectrum and 99.2% against the
    theoretical spectrum; 98.9% to 99.1% for SMICA, SEVEM and NILC.
- **This project's own earlier findings on the real sky:**
  - its largest scales are weak (D3, D21);
  - the Cold Spot came within 10° of the frozen bank's smooth member (D19);
  - the Hawking statistic (H2) found an excess of hot-centred annuli out to 0.08 rad, p = 0.0057 (D32). The ring-type
    structures read 0.06 to 0.42 rad, and measure inner less outer means rather than slopes.

## 5. The files

- **On disk, not in the repository:**
  - the real sky's map and mask, and the check maps, with their SHA-256 in `data/SOURCES.tsv`;
  - the reproductions' maps, with their SHA-256 in `reproduce.json` once fetched;
  - the null's statistics (`data/derived/rings/r2/null/`, about 2 GB; digest above), and the ring geometry the sums
    use (`data/derived/rings/r2/geometry/`, about 35 GB; made again here from the code, since the pod's was not pulled).
- **Can be made again:** the null skies' waves are not kept. They can be made again, bit for bit, from the code and
  the seeds.
