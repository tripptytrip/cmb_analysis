# The freeze

**Frozen at commit** `79605d29ebd8af441030d636641121afe32b8729` (the code, `experiments/` and `cmb_analysis/`, as stage 7 will run it).

Everything stage 7 does with the real sky, written down before it is read once (`docs/plan.md`, stage 6; D13 to D16).
After the owner's go on this document nothing changes: stage 7 refuses to run if any code has changed since the
commit above, if the tree is not clean, or if it has been run before.

## 1. What stage 7 does, once

`python -W error::RuntimeWarning -m experiments.stage7 run`, on this machine, from a clean tree. It reads the real
sky's map and the common mask after checking their SHA-256 against `data/SOURCES.tsv` (section 7).

1. **The sky brought down** the long way to the finer map (Nside 512, smoothed to 20′, not cut), as stage 4b brought
   it down for its statistics: the average of the kept pixels taken away and the masked ones set to nothing at full
   resolution, the waves to multipole 1535 rescaled from SMICA's blur and grid to the finer map's, rebuilt.
2. **Scored by the frozen bank** (section 2): each member's output over its frozen spread, at every searched cell and
   radius.
3. **Hits and candidates.** A hit is a member, a radius and a cell whose score reaches the bank's frozen threshold
   there, of either sign. Hits are grouped by the plan's found rule: the hit furthest over its threshold first, and
   with it every hit whose centre lies within half its radius (never more than 5°) and whose radius is within a factor
   of 1.5; then the next hit left. Each group is one **candidate**: its strongest hit's member, radius, place and sign.
4. **The checks** (section 4), read off the frozen pass maps at the candidate's member, radius and cell.
5. **The band strengths** of each candidate, reported and deciding nothing (D16).
6. **The limits** (section 5).

Everything is written to `docs/data/stage7/run1/result.json` as it comes out, and committed before anything else.

## 2. The method

**The bank of six** (D10), on the finer map: matched filters for the sharp disk and for the disk blurred by 0.25°,
reading to multipole 1024 and scoring on Nside 512; and for the 1° edge, the 3° edge, the ramp and the bump, reading to
256 and scoring on Nside 128. Eleven radii each: 2, 3, 5, 7, 10, 15, 20, 30, 45, 60 and 90°. The theory's two shapes
(the rounded ramp, the squared start) have no member of their own: the bank needs at most 7% more for them than their
own filters would (D12). Agreement between methods plays no part (D8).

## 3. The frozen numbers (stage 6a, D14)

- **The spreads:** set A's, from 1,000 of our skies made the long way. `data/derived/working/pod/s6a-run/A.npz`;
  the SHA-256 of the arrays as kept: `b34873063a93790ceca8e165e3a469f2b26b98b8cb47989d56a048d4848d6d0a`
  (`experiments.stage6.spreads_digest`). Stage 7 checks it before reading them.
- **The thresholds:** set B's, from 2,000 more, shared out by radius, the bank's factor 1.168:
  `docs/data/stage6/run1/result.json`, under `frozen`.
- **The false-alarm rate:** 40 of 1,000 fresh empty skies give a candidate (4.0%, give or take 0.6%): about 1 empty
  sky in 25.
- **What the bank finds:** D14's two tables, for all 88 kinds, half of them and 95 of 100. No kind's patterns are
  never found.

## 4. The checks on a candidate (stage 6b, D15, D16)

There are thirteen verdicts: the twelve map comparisons below and the mask. Each passes a true pattern 99
times in 100, so all thirteen together at least 87 times in 100.

1. The same score in NILC, SEVEM and Commander as in SMICA.
2. The same score in SMICA's two half-mission maps.
3. The same score at 70, 100, 143 and 217 GHz as in SMICA; nothing unusual at 30 or 857 GHz.
4. The same score in WMAP's V and W maps (to multipole 256).
5. The disk not hidden (at least 70% clear), and the rim's band not more masked than 99% of places' are.

Each is a frozen verdict at every searched cell, member and radius, worked out from the real maps' differences (which
hold no CMB) and the mask, and kept in `data/derived/working/stage6/checks/passmaps.npz`, whose SHA-256 is in
`docs/data/stage6/checks/passmaps.json`; stage 7 checks it before reading them. Where a check reads only to
multipole 256 (30 GHz, WMAP), a candidate of a member reading to 1024 is read by the 1° edge's member, at the same
radius and the cell holding its centre.

**What the checks can and cannot say.** They separate the CMB from what is not the CMB: noise, leftover foregrounds,
the processing of one map. They cannot separate a pattern from a chance fluctuation of the CMB, which is in every map
too. Checks 1, 2 and 4 are sharp; check 3 is sharp only where the foregrounds are faint (D15). The band check cannot
separate them either (D16): each candidate's three band strengths are reported, and decide nothing.

## 5. What is reported

- **Every candidate:** its member, radius, place (galactic longitude and latitude), sign, score and how far over its
  threshold, how many hits it gathered, each check's verdict, and its band strengths.
- **How to read one.** A candidate that passes every check is the CMB at that place, pattern or fluctuation. On the
  false-alarm rate alone, an empty sky gives one about 1 time in 25; that is what a single candidate is to be weighed
  against, before anything else.
- **The limits, for every kind:** away from every candidate, no pattern of that shape and size, of either sign, at a
  place not hidden, as strong as the strength at which the frozen bank finds 95 of 100 (D14's second table), since
  such a pattern would have given a candidate 95 times in 100 and none is there.
- Anything that passes every check goes to stage 8 (the profile fit, polarisation, the owner's call).

## 6. What is known about the real sky beforehand

So that it is not mistaken for a finding:

- **The Cold Spot,** which the plan names: a cold region around galactic longitude 209° and latitude −57°, a few
  degrees across, found in WMAP's maps in 2004 with the wavelet the plan lists as M2, and seen again by Planck. The
  bank's bump or edge members may flag it as a cold candidate at radii of about 5° to 15°. If they do, it is reported
  as the Cold Spot, known before this search.
- **The low spread** stage 4b's check saw (D12): the real sky's pixels on the finer map spread 3% less than our
  skies' median (50 of 2,000 lower), the side on which Planck's own papers find the large-scale variance. If anything
  it makes a chance candidate rarer than 1 in 25.
- **Nothing else of the real sky has been read** by any method of this search. The explorer page has shown it (the
  plan's risk "we have already looked"); everything above was set on simulated skies.

## 7. The inputs

| file | SHA-256 |
|---|---|
| `COM_CMB_IQU-smica_2048_R3.00_full.fits` | `60952c645eb33d151905ddf5837477e15ca02a3261feca4ceca3c3feece4f9ac` |
| `COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits` | `23f49a3479073408b83a7f1bb2cca490d9be7f934b2e0e891524b6a1d06a5fc4` |
| the frozen spreads (as kept) | `b34873063a93790ceca8e165e3a469f2b26b98b8cb47989d56a048d4848d6d0a` |
| the pass maps (the verdicts) | `9ba83bf75bbcbfe508fdc41679ba220f0c3824e5ab36d76d9f1cb132c609596d` |

## 8. Tested before the freeze

The whole of stage 7 was run on a stand-in (`python -m experiments.stage7 test`, from a clean tree at 79605d2, in 160
seconds): Planck's simulated sky 1 (spent in stage 4b's look), with a sharp disk of 10° planted at +55.9 µK, its
95%-found strength, at galactic longitude 251.9° and latitude 39.5°. Every frozen input's SHA-256 was checked. It
gave two hits, grouped into one candidate: the sharp disk's member, 10°, score +8.34 (27% over its threshold), at
251.9°, 39.5°, passing all thirteen verdicts, its band strengths 51.8, 54.7 and 43.7 µK, each give or take about 11.
The stand-in sky gave no other candidate. (`data/derived/working/stage7/test.json`.)
