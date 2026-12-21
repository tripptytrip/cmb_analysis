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
| 73,503 – 74,000 | not used | open |
| 74,001 – 74,300 | stage 4b: our planting skies (`docs/prereg/stage4b.md` §4) | spent 2026-11-30 |
| 74,301 – 74,302 | stage 4b: the places of the planted patterns, and which pairs are checked by planting for real | spent 2026-11-30 |
| 74,303 – 74,400 | not used | open |
| 74,401 – 74,600 | stage 4b: our skies made both ways, the short way and the long way, in pairs | spent 2026-11-30 |
| 74,601 – 75,000 | not used | open |
| 75,001 – 77,000 | stage 4b: the likeness table, made the long way | spent 2026-11-30 |
| 77,001 – 77,900 | stage 4b: the likeness check's stand-ins, made the long way: as they are (77,001 to 77,300), 5% too strong (77,301 to 77,600), without the finer grid's pixel factor (77,601 to 77,900) | spent 2026-11-30 |
| 77,901 – 78,100 | stage 4b: noise-only skies | spent 2026-11-30 |
| 78,101 – 80,000 | not used | open |
| 80,001 – 81,000 | stage 6a: set A, the frozen spreads, made the long way (`docs/prereg/stage6a.md` §4) | spent 2026-11-30 |
| 81,001 – 83,000 | stage 6a: set B, the frozen thresholds, made the long way | spent 2026-11-30 |
| 83,001 – 84,000 | stage 6a: set C, planting and false alarms, made the long way | spent 2026-11-30 |
| 84,001 – 84,002 | stage 6a: the places of the planted patterns, and which pairs are checked by planting for real | spent 2026-11-30 |
| 85,001 – 85,700 | Hawking points H2: the noise added to Planck's texture realizations 300 to 999, realization r with seed 84,701 + r (`docs/prereg/hawking-h2.md` §4); claimed by the draft 2026-12-02; 85,671 (realization 970, which the archive refuses) not used, amendment 1 | in use |
| 86,001 – 86,200 | S1: the generator's skies, each with uneven and with even noise (`docs/prereg/s1.md` §2); claimed by the draft 2026-12-05, agreed the same day | spent 2026-12-14 (D42) |
| 87,001 – 88,000 | R2: the null, the generator's skies for both ring statistics (`docs/prereg/r2.md` §4); claimed by the draft 2026-12-20, agreed 2026-12-21 | spent 2026-12-21 (D48) |

Registered ranges are added above as each preregistration claims them.

*Added 2026-11-30, after stage 4b's registered run:* its ranges (74,001 to 78,100) should have been entered here when
its preregistration claimed them on 2026-11-29; until now the preregistration's own table (§4) was their record.
Nothing else ever used them. The run also set its thresholds with stage 4a's sets A and B again (70,001 to 73,000),
as its preregistration says (§2); they were spent already.

*Added 2026-11-30, after stage 6a's registered run:* its ranges (80,001 to 84,002) were likewise entered only after
the run, the same slip (D14); its preregistration's own table (§4) was their record, and nothing else used them.

## Planck's simulated skies

Planck's 2018 end-to-end simulations for SMICA (`dx12_v3_smica_cmb_mc_NNNNN_raw.fits` and
`dx12_v3_smica_noise_mc_NNNNN_raw.fits`) are numbered realizations, and are kept in the same way: one that has been
looked at is spent for registered use. A simulated sky is texture realization i plus noise realization i.

| realizations | used for | state |
|---|---|---|
| 0 – 59 | stage 4b's first look (`docs/prereg/stage4b-look.md`) | spent 2026-11-29 |
| 60 – 299 | stage 4b's registered run (`docs/prereg/stage4b.md`) | spent 2026-11-30 |
| 300 – 999 (texture only) | Hawking points H2's null (`docs/prereg/hawking-h2.md` §4), fetched 2026-12-03; 970 refused by the archive (HTTP 401), so 699 (amendment 1) | in use |

*Added 2026-12-01:* realizations 0 to 99, already spent, are used again by the Hawking points look (D30), as a look
may use spent realizations.

*Added 2026-12-05:* realizations 0 to 199, all spent, are claimed again by S1's draft (`docs/prereg/s1.md`), a check
of the generator against Planck's skies, which a check may use them for.

*Added 2026-12-20:* S1 used them on 2026-12-14 (D42), and its registered run spent seeds 86,001 to 86,200.

*Added 2026-12-21:* the files of realizations 0 to 199 fetched for S1 are deleted again from the external drive, on the
owner's word (D47); their SHA-256 are in `docs/data/fresh-skies/s1/fetched-sha256.tsv`.
