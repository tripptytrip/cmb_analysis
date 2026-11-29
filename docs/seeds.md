# The seed ledger

Every simulated sky is made from a numbered seed. A seed that has been looked at is spent: registered runs always use
seeds nobody has seen. This table is the record.

| seeds | used for | state |
|---|---|---|
| 1 – 9,999 | building, tests, timing and first looks | open for any unregistered use; never for a registered run |
| 10,001 – 20,000 | stage 0, run 1: the empty skies the real sky is compared with (`docs/prereg/stage0.md` §6) | spent 2026-11-25 |
| 20,001 – 20,300 | stage 0, run 1: stand-in skies for predictions P2, P3 and P4 | spent 2026-11-25 |
| 20,301 – 30,000 | not used | open |
| 30,001 – 40,000 | stage 0, run 2: the empty skies of the repeat (`docs/prereg/stage0.md`, amendment 1) | spent 2026-11-26 |
| 40,001 – 43,000 | stage 0, run 2: stand-in skies for P2, P3 and P4, 1,000 each | spent 2026-11-26 |
| 43,001 – 50,000 | not used | open |
| 50,001 – 52,000 | stage 1: set A, the spread of each method's output (`docs/prereg/stage1.md` §9) | spent 2026-11-26 |
| 52,001 – 54,000 | stage 1: set B, the baseline's threshold | spent 2026-11-26 |
| 54,001 – 56,000 | stage 1: set C, planting and false alarms | spent 2026-11-26 |
| 56,001 – 56,002 | stage 1: the places of the planted patterns, and which pairs are checked by planting for real | spent 2026-11-26 |
| 56,003 – 60,000 | not used | open |
| 60,001 – 62,000 | stage 3: set A, the spread of every method's output (`docs/prereg/stage3.md` §5) | spent 2026-11-28 |
| 62,001 – 64,000 | stage 3: set B, the thresholds | spent 2026-11-28 |
| 64,001 – 65,000 | stage 3: set C, planting and false alarms | spent 2026-11-28 |
| 65,001 – 65,002 | stage 3: the places of the planted patterns, and which pairs are checked by planting for real | spent 2026-11-28 |
| 65,003 – 70,000 | not used | open |
| 70,001 – 71,000 | stage 4a: set A, the spread of every method's output (`docs/prereg/stage4a.md` §5). Finer skies, from streams of their own | spent 2026-11-29 |
| 71,001 – 73,000 | stage 4a: set B, the thresholds | spent 2026-11-29 |
| 73,001 – 73,500 | stage 4a: set C, planting and false alarms | spent 2026-11-29 |
| 73,501 – 73,502 | stage 4a: the places of the planted patterns, and which pairs are checked by planting for real | spent 2026-11-29 |

Registered ranges are added above as each preregistration claims them.

## Planck's simulated skies

Planck's 2018 end-to-end simulations for SMICA (`dx12_v3_smica_cmb_mc_NNNNN_raw.fits` and
`dx12_v3_smica_noise_mc_NNNNN_raw.fits`) are numbered realizations, and are kept in the same way: one that has been
looked at is spent for registered use. A simulated sky is texture realization i plus noise realization i.

| realizations | used for | state |
|---|---|---|
| 0 – 59 | stage 4b's first look (`docs/prereg/stage4b-look.md`) | claimed 2026-11-29 |
| 60 – 299 | kept for stage 4b's registered run | not looked at |
| 300 – 999 (texture only) | not fetched | open |
