"""Stage 4b: realistic skies (docs/prereg/stage4b-look.md).

    python -W error::RuntimeWarning -m experiments.stage4b inputs RAW_DIR              the noise to multipole 4096
    python -W error::RuntimeWarning -m experiments.stage4b reduce SIMS_DIR FIRST LAST  Planck's simulated skies, brought to the finer map

`inputs` reads the two half-mission maps (their difference only, which holds the noise and not the sky) and the masks,
and writes `cmb_analysis/inputs/noise_tt_full.txt`, kept in the repository. `reduce` brings each of Planck's simulated
skies to the finer map exactly as the real sky will be brought, as the files arrive, and keeps the results on the local
disk under `data/derived/working/planck/`. The real sky's map is not read.
"""
import cmb_analysis  # noqa: F401  (first: it pins the thread counts)

import json
import sys
import time
from pathlib import Path

import numpy as np
import healpy as hp

from cmb_analysis import harness, inputs, manifest, skies, working
from experiments import stage0

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "data" / "derived" / "working" / "stage4b"
PLANCK = ROOT / "data" / "derived" / "working" / "planck"
OUT = ROOT / "docs" / "data" / "stage4b"
RAW = ROOT / "data" / "raw"

FINE = "w512s"                                       # the bank's map: the finer map, not cut (D10)
SIM_BYTES = 603_987_840                              # every simulated sky's file: two header blocks and the table
KINDS = ("cmb", "noise")                             # texture and noise, in the files' own words


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sim_name(kind, i):
    return f"dx12_v3_smica_{kind}_mc_{i:05d}_raw.fits"


def reduced_path(kind, i):
    return PLANCK / f"{kind}_{i:05d}_{FINE}.npy"


# ---------------------------------------------------------------- inputs

def cmd_inputs(raw):
    """The noise's strength in the full map up to multipole 4096, measured as `noise_tt.txt` was: half of the
    difference of the two half-mission maps, outside the common mask and the missing-pixel mask, divided by the share
    of sky used, averaged over bands of width max(4, a fifth of the multipole)."""
    raw = Path(raw)
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    lmax = skies.FULL_LMAX
    keep_hm = (stage0.column(raw / stage0.MASK, "TMASK") > 0.5) & (stage0.column(raw / stage0.MISSING, "TMASK") > 0.5)
    half = (stage0.column(raw / stage0.HALVES[0], "I_STOKES") - stage0.column(raw / stage0.HALVES[1], "I_STOKES")) * 0.5e6
    noise = stage0.smooth_noise(hp.alm2cl(working.waves(working.masked(half, keep_hm), lmax)) / keep_hm.mean())
    np.savetxt(inputs.HERE / "noise_tt_full.txt", np.column_stack([np.arange(lmax + 1), noise]), fmt=["%d", "%.9e"],
               header="multipole N_l in uK^2  (instrument noise in the full cleaned map, from the half-mission half-difference, "
                      "measured as noise_tt.txt was, up to multipole 4096; used above where noise_tt_fine.txt stops)")
    inputs.noise_strength.cache_clear()
    fine = inputs.noise_strength(FINE)
    ratio = noise[2: fine.size] / fine[2:]
    manifest.write(OUT / "inputs_manifest.json", settings={"lmax": lmax}, seeds=None, started=started,
                   extra={"noise_against_the_finer_table": [float(ratio.min()), float(ratio.max())],
                          "noise_at": {str(l): float(noise[l]) for l in (1000, 1535, 2000, 3000, 4000)},
                          "raw_files": [*stage0.HALVES, stage0.MASK, stage0.MISSING]})
    say(f"noise to multipole {lmax}: over the finer table, multipoles 2 to {fine.size - 1}: {ratio.min():.4f} to {ratio.max():.4f}")
    say("at 1000, 1535, 2000, 3000, 4000: " + " ".join(f"{noise[l]:.3e}" for l in (1000, 1535, 2000, 3000, 4000)))


# ---------------------------------------------------------------- Planck's simulated skies

def read_sim(path):
    """A simulated sky's intensity in µK, RING order, after checking that the file is what it should be."""
    from astropy.io import fits
    if path.stat().st_size != SIM_BYTES:
        raise ValueError(f"{path.name}: {path.stat().st_size} bytes, not {SIM_BYTES}")
    with fits.open(path, memmap=True) as h:
        head = h[1].header
        if head["NSIDE"] != skies.FULL_NSIDE or head["ORDERING"].strip() != "RING" or head["TUNIT1"].strip() != "K_CMB" \
                or head["TTYPE1"].strip() != "INTENSITY":
            raise ValueError(f"{path.name}: not a RING map of Nside 2048 in K_CMB")
        m = np.asarray(h[1].data["INTENSITY"], dtype=np.float64).ravel() * 1e6
    if not np.isfinite(m).all():
        raise ValueError(f"{path.name}: values that are not finite")
    return m


def cmd_reduce(sims, first, last, wait_hours=6.0):
    """Bring realizations FIRST to LAST to the finer map as they arrive. A file is taken once it has its full size;
    one that never arrives is reported and skipped after `wait_hours`."""
    sims = Path(sims)
    PLANCK.mkdir(parents=True, exist_ok=True)
    keep_full = harness.full_mask(RAW / stage0.MASK)
    log = PLANCK / "reduced.tsv"
    if not log.exists():
        log.write_text("file\tmap\trms_uK\tseconds\tcommit\n")
    commit = manifest.tree_state()
    say(f"reduce realizations {first} to {last} from {sims}; the commit is {commit['commit'][:10]}{' (not clean)' if commit['dirty'] else ''}")
    for i in range(first, last + 1):
        for kind in KINDS:
            out, path = reduced_path(kind, i), sims / sim_name(kind, i)
            if out.exists():
                continue
            waited = 0.0
            while not (path.exists() and path.stat().st_size == SIM_BYTES):
                if waited > wait_hours * 3600:
                    say(f"GAVE UP waiting for {path.name}")
                    break
                time.sleep(20)
                waited += 20
            if not (path.exists() and path.stat().st_size == SIM_BYTES):
                continue
            t = time.time()
            m = harness.reduce_full(read_sim(path), keep_full, FINE)
            tmp = out.with_suffix(".part.npy")
            np.save(tmp, m)
            tmp.rename(out)
            with log.open("a") as f:
                f.write(f"{path.name}\t{out.name}\t{m.std():.4f}\t{time.time() - t:.1f}\t{commit['commit'][:10]}{'+' if commit['dirty'] else ''}\n")
        if (i + 1) % 10 == 0:
            say(f"reduced up to realization {i}")
    say("reduce: done")


def planck_sky(i, kinds=KINDS):
    """Planck's simulated sky i on the finer map: its texture plus its noise, each brought down as the real sky is."""
    return sum(np.load(reduced_path(kind, i)) for kind in kinds)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "inputs" and len(sys.argv) == 3:
        cmd_inputs(sys.argv[2])
    elif command == "reduce" and len(sys.argv) == 5:
        cmd_reduce(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else:
        sys.exit(__doc__)
