# Inputs: the real sky's measured statistics

Everything a simulated sky is built from. Made by `python -m experiments.stage0 inputs RAW_DIR` from the Planck 2018
files (listed with checksums in the data folder's `SOURCES.tsv`); the run that made them is recorded in
`docs/data/stage0/inputs_manifest.json`. The real sky's map is not here and is never put in the repository.

| file | what it is | made from |
|---|---|---|
| `COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt` | The best-fit model's strength at each multipole. Planck's file, unchanged. Column TT is used. | Planck Legacy Archive |
| `blur_smica.txt` | The cleaned map's own blur at each multipole, for temperature and polarisation | The second table of the SMICA map file |
| `noise_tt.txt` | The instrument noise's strength at each multipole, in µK², up to multipole 767 | Half of the difference of the two half-mission maps, outside the common mask and the missing-pixel mask, divided by the share of sky used and averaged over bands of width max(4, a fifth of the multipole) |
| `masks.npz` | For each working map, the share of unmasked sky behind each pixel, as a whole number out of 65,535. A pixel is kept at 0.9 or more. `base_hm` also removes the pixels one half of the mission missed. | The common temperature mask and the half-mission missing-pixel mask |

Maps are in HEALPix RING order.
