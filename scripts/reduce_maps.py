#!/usr/bin/env python
"""Reduce the Planck 2018 files to small arrays and facts for the explorer page.

    python -I scripts/reduce_maps.py RAW_DIR OUT_DIR [stage ...]

Stages (default: all, in this order):
    headers      structure of every FITS file (HDUs, header cards, columns)
    peek         the first few rows of every table
    spectra      the power-spectrum text files, parsed
    masks        the two common masks
    smica        the cleaned CMB map: every column, plus smoothed versions
    halfmission  half-mission difference maps (a noise estimate)
    freq         the nine frequency maps
    cutouts      one small field at full resolution
    harmonics    power spectra of the map and of its noise estimate
    sim          one random sky drawn from the best-fit spectrum

Each stage writes OUT_DIR/<stage>.json and arrays under OUT_DIR/maps/.
Every map is HEALPix, NESTED ordering, Galactic coordinates, as in the files,
and stays in the file's own unit (K_CMB or MJy/sr). Nothing here changes the
raw files.
"""
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
from astropy.io import fits
import healpy as hp

BAD_BELOW = -1.0e30          # Planck marks missing pixels with -1.6375e30
PCT = [0.1, 1, 5, 16, 25, 50, 75, 84, 95, 99, 99.9]
NFINE = 2048                 # bins of the fine histogram kept for each column

SMICA = "COM_CMB_IQU-smica_2048_R3.00_full.fits"
HM1 = "COM_CMB_IQU-smica_2048_R3.00_hm1.fits"
HM2 = "COM_CMB_IQU-smica_2048_R3.00_hm2.fits"
MASK_INT = "COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits"
MASK_POL = "COM_Mask_CMB-common-Mask-Pol_2048_R3.00.fits"
MISS_INT = "COM_Mask_CMB-HM-Misspix-Mask-Int_2048_R3.00.fits"
MISS_POL = "COM_Mask_CMB-HM-Misspix-Mask-Pol_2048_R3.00.fits"
FREQ = {
    "030": "LFI_SkyMap_030_1024_R3.00_full.fits",
    "044": "LFI_SkyMap_044_1024_R3.00_full.fits",
    "070": "LFI_SkyMap_070_1024_R3.00_full.fits",
    "100": "HFI_SkyMap_100_2048_R3.01_full.fits",
    "143": "HFI_SkyMap_143_2048_R3.01_full.fits",
    "217": "HFI_SkyMap_217_2048_R3.01_full.fits",
    "353": "HFI_SkyMap_353_2048_R3.01_full.fits",
    "545": "HFI_SkyMap_545_2048_R3.01_full.fits",
    "857": "HFI_SkyMap_857_2048_R3.01_full.fits",
}
SPECTRA = {
    "tt_full": "COM_PowerSpect_CMB-TT-full_R3.01.txt",
    "tt_binned": "COM_PowerSpect_CMB-TT-binned_R3.01.txt",
    "te_full": "COM_PowerSpect_CMB-TE-full_R3.01.txt",
    "te_binned": "COM_PowerSpect_CMB-TE-binned_R3.02.txt",
    "ee_full": "COM_PowerSpect_CMB-EE-full_R3.01.txt",
    "ee_binned": "COM_PowerSpect_CMB-EE-binned_R3.02.txt",
    "bb_lowl": "COM_PowerSpect_CMB-low-ell-BB-full_R3.01.txt",
    "theory": "COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt",
}
PARAMS = "COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum_R3.01.txt"

T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


# ---------------------------------------------------------------- reading

class Table:
    """One binary-table HDU held in memory; columns come back as native float32."""

    def __init__(self, path, hdu=1):
        self.hdul = fits.open(path, memmap=False)
        self.hdu = self.hdul[hdu]
        self.data = self.hdu.data
        self.names = list(self.data.columns.names)
        self.header = self.hdu.header

    def has(self, name):
        return any(n.upper() == name.upper() for n in self.names)

    def col(self, name):
        real = next(n for n in self.names if n.upper() == name.upper())
        a = self.data[real].astype(np.float32).ravel()
        bad = a < BAD_BELOW
        nbad = int(bad.sum())
        if nbad:
            a[bad] = np.nan
        return a, nbad

    def close(self):
        self.hdul.close()
        self.data = None


def read_one(path, name, hdu=1):
    t = Table(path, hdu)
    a, nbad = t.col(name)
    t.close()
    return a, nbad


# ---------------------------------------------------------------- reducing

def degrade(a, nside_out):
    """Average the pixels of a NESTED map down to nside_out (ignoring NaN)."""
    nside_in = hp.npix2nside(a.size)
    if nside_in == nside_out:
        return a.astype(np.float32)
    k = (nside_in // nside_out) ** 2
    b = a.reshape(-1, k)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        m = np.nanmean(b, axis=1, dtype=np.float64)
    return m.astype(np.float32)


def describe(a, keep=None):
    """Exact count/min/max/mean/std, percentiles from a regular 1-in-16 subsample."""
    v = a if keep is None else a[keep]
    fin = np.isfinite(v)
    if not fin.all():
        v = v[fin]
    if v.size == 0:
        return {"n": 0}
    sub = v[::16] if v.size > 4_000_000 else v
    q = np.percentile(sub, PCT)
    return {
        "n": int(v.size),
        "min": float(v.min()),
        "max": float(v.max()),
        "mean": float(v.mean(dtype=np.float64)),
        "std": float(v.std(dtype=np.float64)),
        "pct": {str(p): float(x) for p, x in zip(PCT, q)},
    }


def fine_hist(a, keep, scale):
    """Histogram in t = asinh(value / scale), NFINE bins from min to max.

    Fine enough that the page builder can re-bin it to any display range
    without going back to the 50-million-pixel column.
    """
    t = np.arcsinh(a / np.float32(scale))
    fin = np.isfinite(t)
    lo, hi = float(t[fin].min()), float(t[fin].max())
    if hi <= lo:
        hi = lo + 1e-6
    idx = ((t - lo) * (NFINE / (hi - lo))).astype(np.float32)
    idx = np.where(fin, idx, -1).astype(np.int32)
    np.clip(idx, -1, NFINE - 1, out=idx)
    h_all = np.bincount(idx[idx >= 0], minlength=NFINE)
    out = {"scale": float(scale), "tlo": lo, "thi": hi, "all": h_all.tolist()}
    if keep is not None:
        sel = idx[keep]
        out["keep"] = np.bincount(sel[sel >= 0], minlength=NFINE).tolist()
    return out


def column_facts(a, nbad, keep):
    """Everything the page says about one column at full resolution."""
    full = describe(a)
    facts = {"n_bad": nbad, "all": full}
    if keep is not None:
        facts["keep"] = describe(a, keep)
    ref = facts.get("keep", full)
    p = ref.get("pct")
    if p:
        scale = max((p["84"] - p["16"]) / 2.0, 1e-30)
        if full["max"] > full["min"]:
            facts["hist"] = fine_hist(a, keep, scale)
    return facts


def save_map(out, key, arr):
    path = out / "maps" / f"{key}.npy"
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, np.asarray(arr, dtype=np.float32))
    return f"maps/{key}.npy"


def write_json(out, stage, obj):
    (out / f"{stage}.json").write_text(json.dumps(obj))
    log(f"wrote {stage}.json")


def common_masks(raw, nside=2048):
    """Boolean keep-masks (True = usable sky) at the requested Nside."""
    mi, _ = read_one(raw / MASK_INT, "TMASK")
    mp, _ = read_one(raw / MASK_POL, "PMASK")
    if nside != 2048:
        mi, mp = degrade(mi, nside), degrade(mp, nside)
    return mi > 0.999, mp > 0.999


def halfmission_masks(raw):
    """Common masks with the pixels that one half of the mission never observed removed too."""
    keep_i, keep_p = common_masks(raw)
    hi, _ = read_one(raw / MISS_INT, "TMASK")
    hp_, _ = read_one(raw / MISS_POL, "PMASK")
    return keep_i & (hi > 0.999), keep_p & (hp_ > 0.999)


# ---------------------------------------------------------------- stages

def stage_headers(raw, out):
    files = {}
    for path in sorted(raw.iterdir()):
        info = {"bytes": path.stat().st_size}
        if path.suffix == ".fits":
            hdus = []
            with fits.open(path, memmap=True) as hdul:
                for i, hdu in enumerate(hdul):
                    h = hdu.header
                    entry = {
                        "index": i,
                        "kind": type(hdu).__name__,
                        "name": hdu.name or h.get("EXT-NAME", ""),
                        "cards": [str(c).rstrip() for c in h.cards],
                    }
                    if getattr(hdu, "columns", None) is not None and i > 0:
                        entry["rows"] = int(h["NAXIS2"])
                        entry["row_bytes"] = int(h["NAXIS1"])
                        entry["columns"] = [
                            {
                                "name": c.name,
                                "format": str(c.format),
                                "unit": (c.unit or "").strip(),
                                "comment": (h.comments.get(f"TTYPE{k + 1}", "") if hasattr(h.comments, "get") else h.comments[f"TTYPE{k + 1}"]),
                            }
                            for k, c in enumerate(hdu.columns)
                        ]
                        for key in ("NSIDE", "ORDERING", "COORDSYS", "PIXTYPE", "POLCCONV", "BAD_DATA",
                                    "FREQ", "RESTFRQ", "RESTFREQ", "BNDWID", "METHOD", "AST-COMP",
                                    "PROCVER", "DATE"):
                            if key in h:
                                v = h[key]
                                entry.setdefault("keys", {})[key] = v if isinstance(v, (int, float)) else str(v).strip()
                    hdus.append(entry)
            info["hdus"] = hdus
        else:
            lines = path.read_text().splitlines()
            info["lines"] = len(lines)
            info["head"] = lines[:6]
        files[path.name] = info
        log("header", path.name)
    write_json(out, "headers", files)


def stage_spectra(raw, out):
    res = {}
    for key, name in SPECTRA.items():
        lines = (raw / name).read_text().splitlines()
        header = lines[0].lstrip("#").split()
        rows = np.array([[float(x) for x in ln.split()] for ln in lines[1:] if ln.strip()])
        res[key] = {"file": name, "columns": header, "rows": rows.tolist(), "first_line": lines[0]}
        log("spectrum", name, rows.shape)
    params = []
    plines = (raw / PARAMS).read_text().splitlines()
    for ln in plines:
        parts = ln.split()
        if len(parts) >= 4 and parts[0].isdigit():
            params.append({"index": int(parts[0]), "value": float(parts[1]), "name": parts[2], "latex": " ".join(parts[3:])})
    res["params"] = {"file": PARAMS, "rows": params, "head": plines[:3], "lines": len(plines), "text": plines}
    write_json(out, "spectra", res)


def stage_masks(raw, out):
    res = {}
    for key, name, col in (("int", MASK_INT, "TMASK"), ("pol", MASK_POL, "PMASK"),
                           ("hm_int", MISS_INT, "TMASK"), ("hm_pol", MISS_POL, "PMASK")):
        a, nbad = read_one(raw / name, col)
        vals, counts = np.unique(a[::64], return_counts=True)
        res[key] = {
            "file": name,
            "column": col,
            "n": int(a.size),
            "n_bad": nbad,
            "kept_fraction": float(a.mean(dtype=np.float64)),
            "n_kept": int((a > 0.5).sum()),
            "distinct_values_in_sample": [float(v) for v in vals[:8]],
            "map": save_map(out, f"mask_{key}_n128", degrade(a, 128)),
            "map256": save_map(out, f"mask_{key}_n256", degrade(a, 256)),
        }
        log("mask", key, res[key]["kept_fraction"])
    ki, kp = common_masks(raw)
    hi, hp_ = halfmission_masks(raw)
    res["both"] = {"int_and_pol": float((ki & kp).mean()), "hm_int": float(hi.mean()), "hm_pol": float(hp_.mean())}
    write_json(out, "masks", res)


def smooth_ladder(out, prefix, I, Q, U, fwhm_native_arcmin, ladder_t, ladder_p, lmax=600, nside_out=128):
    """Smoothed copies of an (I, Q, U) set at Nside 2048, sampled at nside_out."""
    maps = [hp.reorder(np.nan_to_num(m).astype(np.float64), n2r=True) for m in (I, Q, U)]
    log("  map2alm, lmax", lmax)
    alm = hp.map2alm(maps, lmax=lmax, pol=True, iter=1)
    res = {}
    for fwhm in sorted(set(ladder_t) | set(ladder_p)):
        extra = np.sqrt(max(fwhm ** 2 - fwhm_native_arcmin ** 2, 0.0))
        bl = hp.gauss_beam(np.radians(extra / 60.0), lmax=lmax, pol=True)
        sm = [hp.almxfl(alm[i], bl[:, i]) for i in range(3)]
        t, q, u = hp.alm2map(sm, nside_out, lmax=lmax, pol=True)
        if fwhm in ladder_t:
            res[f"I_s{fwhm}"] = save_map(out, f"{prefix}_I_s{fwhm}_n{nside_out}", hp.reorder(t, r2n=True))
        if fwhm in ladder_p:
            res[f"Q_s{fwhm}"] = save_map(out, f"{prefix}_Q_s{fwhm}_n{nside_out}", hp.reorder(q, r2n=True))
            res[f"U_s{fwhm}"] = save_map(out, f"{prefix}_U_s{fwhm}_n{nside_out}", hp.reorder(u, r2n=True))
        log("  smoothed to", fwhm, "arcmin")
    return res


def stage_smica(raw, out):
    keep_i, keep_p = common_masks(raw)
    t = Table(raw / SMICA)
    res = {"file": SMICA, "columns": {}, "maps": {}}
    held = {}
    for name in t.names:
        a, nbad = t.col(name)
        is_mask = "MASK" in name.upper()
        is_pol = name.upper().startswith(("Q_", "U_", "PMASK"))
        if is_mask:
            facts = {"n_bad": nbad, "kept_fraction": float(a.mean(dtype=np.float64)), "n_kept": int((a > 0.5).sum()), "n": int(a.size)}
            ref = keep_p if is_pol else keep_i
            facts["differs_from_common_mask"] = int(((a > 0.5) != ref).sum())
            res["maps"][name] = save_map(out, f"smica_{name}_n128", degrade(a, 128))
        else:
            facts = column_facts(a, nbad, keep_p if is_pol else keep_i)
            nside = 256 if name.upper().startswith("I_") else 128
            res["maps"][name] = save_map(out, f"smica_{name}_n{nside}", degrade(a, nside))
            # Smoothed copies start from the inpainted temperature (so the Galaxy does not
            # smear over the sky) and from the plain Q and U (their inpainted versions are
            # already heavily filtered, so they are a different thing).
            if name.upper() in ("I_STOKES_INP", "Q_STOKES", "U_STOKES"):
                held[name.upper()[0]] = a
        if name.upper() == "I_STOKES":
            low = degrade(a, 64).astype(np.float64)
            frac = degrade(keep_i.astype(np.float32), 64)
            low[frac < 0.9] = hp.UNSEEN
            mono, dip = hp.fit_dipole(hp.reorder(low, n2r=True))
            amp = float(np.linalg.norm(dip))
            lon, lat = hp.vec2ang(dip, lonlat=True)
            res["monopole_dipole"] = {"monopole": float(mono), "dipole_amplitude": amp,
                                      "dipole_l": float(lon[0]), "dipole_b": float(lat[0]),
                                      "note": "fit at Nside 64 over pixels at least 90% inside the common mask"}
        res["columns"][name] = facts
        log("smica", name, "bad", nbad)
    # beam transfer function (second table in the file)
    b = t.hdul[2].data
    res["beam"] = {"int": b["INT_BEAM"].astype(float).tolist(), "pol": b["POL_BEAM"].astype(float).tolist()}
    t.close()
    res["smoothed"] = smooth_ladder(out, "smica", held["I"], held["Q"], held["U"], 5.0,
                                    ladder_t=[60, 120, 300, 600, 1200], ladder_p=[60, 300, 600])
    write_json(out, "smica", res)


def stage_halfmission(raw, out):
    keep_i, keep_p = halfmission_masks(raw)
    t1, t2 = Table(raw / HM1), Table(raw / HM2)
    res = {"files": [HM1, HM2], "names": t1.names, "columns": {}, "maps": {}, "hm1": {}, "hm2": {}}
    for name in t1.names:
        a1, n1 = t1.col(name)
        a2, n2 = t2.col(name)
        keep = keep_p if name.upper().startswith(("Q", "U")) else keep_i
        res["hm1"][name] = {"n_bad": n1, **describe(a1, keep)}
        res["hm2"][name] = {"n_bad": n2, **describe(a2, keep)}
        hd = (a1 - a2) * np.float32(0.5)
        res["columns"][name] = column_facts(hd, int(np.isnan(hd).sum()), keep)
        res["maps"][name] = save_map(out, f"hmdiff_{name}_n128", degrade(hd, 128))
        # how strong the noise is in each part of the sky: the spread of the half-difference in blocks of 256 pixels
        res.setdefault("rms_maps", {})[name] = save_map(out, f"hmrms_{name}_n128", np.sqrt(degrade(hd * hd, 128)))
        log("half-mission", name, "bad", n1, n2)
    t1.close()
    t2.close()
    write_json(out, "halfmission", res)


def stage_freq(raw, out):
    res = {}
    masks = {}
    for freq, fname in FREQ.items():
        t = Table(raw / fname)
        nside = int(t.header["NSIDE"])
        if nside not in masks:
            masks[nside] = common_masks(raw, nside)
        keep_i, keep_p = masks[nside]
        entry = {"file": fname, "nside": nside, "columns": {}, "maps": {}}
        for name in t.names:
            up = name.upper()
            a, nbad = t.col(name)
            pol = up[0] in "QU" or up in ("IQ_COV", "IU_COV")
            entry["columns"][name] = column_facts(a, nbad, keep_p if pol else keep_i)
            if up == "I_STOKES":
                entry["maps"][name] = save_map(out, f"f{freq}_{up}_n128", degrade(a, 128))
            elif up in ("Q_STOKES", "U_STOKES", "HITS", "II_COV") or freq == "143":
                entry["maps"][name] = save_map(out, f"f{freq}_{up}_n64", degrade(a, 64))
            log("freq", freq, name, "bad", nbad)
        t.close()
        res[freq] = entry
    write_json(out, "freq", res)


def gnomonic_pixels(l0, b0, npx, arcmin_per_px, nside=2048):
    """NESTED pixel index for each cell of a small flat image centred on (l0, b0).

    North is up and Galactic longitude increases to the left, as on the sky
    seen from inside.
    """
    l, b = np.radians(l0), np.radians(b0)
    centre = np.array([np.cos(b) * np.cos(l), np.cos(b) * np.sin(l), np.sin(b)])
    east = np.array([-np.sin(l), np.cos(l), 0.0])
    north = np.array([-np.sin(b) * np.cos(l), -np.sin(b) * np.sin(l), np.cos(b)])
    step = np.radians(arcmin_per_px / 60.0)
    off = (np.arange(npx) - (npx - 1) / 2.0) * step
    xi = -off[None, :]          # column to the right = smaller longitude
    eta = -off[:, None]         # row downwards = smaller latitude
    v = centre[None, None, :] + xi[..., None] * east + eta[..., None] * north
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    return hp.vec2pix(nside, v[..., 0], v[..., 1], v[..., 2], nest=True)


def stage_cutouts(raw, out):
    field = {"name": "Cold Spot", "l": 209.0, "b": -57.0, "npx": 400, "arcmin_per_px": 1.5}
    pix = gnomonic_pixels(field["l"], field["b"], field["npx"], field["arcmin_per_px"])
    res = {"field": field, "maps": {}}
    for key, fname, col in (
        ("smica_I", SMICA, "I_STOKES"),
        ("smica_Q", SMICA, "Q_STOKES"),
        ("f143_I", FREQ["143"], "I_STOKES"),
        ("f857_I", FREQ["857"], "I_STOKES"),
    ):
        a, _ = read_one(raw / fname, col)
        res["maps"][key] = save_map(out, f"cut_{key}", a[pix])
        log("cutout", key)
    a1, _ = read_one(raw / HM1, "I_STOKES")
    a2, _ = read_one(raw / HM2, "I_STOKES")
    res["maps"]["hmdiff_I"] = save_map(out, "cut_hmdiff_I", ((a1 - a2) * np.float32(0.5))[pix])
    write_json(out, "cutouts", res)


def stage_harmonics(raw, out, lmax=2000):
    keep_i, keep_p = common_masks(raw)
    f_i, f_p, f_ip = float(keep_i.mean()), float(keep_p.mean()), float((keep_i & keep_p).mean())

    def prep(a, keep):
        m = np.where(keep & np.isfinite(a), a, 0).astype(np.float64)
        m -= m.sum() / keep.sum() * keep          # remove the mean of the kept sky
        return hp.reorder(m, n2r=True)

    def spectra(I, Q, U):
        cl = hp.anafast([prep(I, keep_i), prep(Q, keep_p), prep(U, keep_p)], lmax=lmax, iter=0, pol=True)
        return {"TT": (cl[0] / f_i).tolist(), "EE": (cl[1] / f_p).tolist(),
                "BB": (cl[2] / f_p).tolist(), "TE": (cl[3] / f_ip).tolist()}

    res = {"lmax": lmax, "fsky_int": f_i, "fsky_pol": f_p, "unit": "K_CMB^2",
           "note": "pseudo-spectra of the masked map divided by the kept sky fraction; no beam or pixel correction"}
    t = Table(raw / SMICA)
    I, Q, U = (t.col(n)[0] for n in ("I_STOKES", "Q_STOKES", "U_STOKES"))
    t.close()
    log("spectra of the full map")
    res["map"] = spectra(I, Q, U)
    del I, Q, U
    t1, t2 = Table(raw / HM1), Table(raw / HM2)
    hd = [(t1.col(n)[0] - t2.col(n)[0]) * np.float32(0.5) for n in ("I_STOKES", "Q_STOKES", "U_STOKES")]
    t1.close()
    t2.close()
    log("spectra of the half-mission difference")
    keep_i, keep_p = halfmission_masks(raw)
    f_i, f_p, f_ip = float(keep_i.mean()), float(keep_p.mean()), float((keep_i & keep_p).mean())
    res["fsky_int_hm"], res["fsky_pol_hm"] = f_i, f_p
    res["noise"] = spectra(*hd)
    res["pixwin_2048"] = hp.pixwin(2048, lmax=lmax).tolist()
    write_json(out, "harmonics", res)


def stage_sim(raw, out):
    lines = (raw / SPECTRA["theory"]).read_text().splitlines()[1:]
    rows = np.array([[float(x) for x in ln.split()] for ln in lines if ln.strip()])
    ell = rows[:, 0].astype(int)
    lmax = 767
    cl = np.zeros(lmax + 1)
    sel = ell <= lmax
    cl[ell[sel]] = rows[sel, 1] * 2 * np.pi / (ell[sel] * (ell[sel] + 1.0)) * 1e-12   # D_l in uK^2 -> C_l in K^2
    np.random.seed(20261124)
    alm = hp.synalm(cl, lmax=lmax)
    res = {"seed": 20261124, "lmax": lmax, "maps": {}}
    native = hp.gauss_beam(np.radians(5.0 / 60.0), lmax=lmax)
    pw = hp.pixwin(256, lmax=lmax)
    res["maps"]["I"] = save_map(out, "sim_I_n256", hp.reorder(hp.alm2map(hp.almxfl(alm, native * pw), 256, lmax=lmax), r2n=True))
    for fwhm in (60, 120, 300, 600, 1200):
        bl = hp.gauss_beam(np.radians(fwhm / 60.0), lmax=lmax)
        res["maps"][f"I_s{fwhm}"] = save_map(out, f"sim_I_s{fwhm}_n128", hp.reorder(hp.alm2map(hp.almxfl(alm, bl), 128, lmax=lmax), r2n=True))
    write_json(out, "sim", res)


def stage_peek(raw, out, nrows=8):
    """The first few rows of every table, exactly as stored, to show what a row looks like."""
    res = {}
    for path in sorted(raw.glob("*.fits")):
        tables = []
        with fits.open(path, memmap=True) as hdul:
            for i, hdu in enumerate(hdul):
                if i == 0 or getattr(hdu, "columns", None) is None:
                    continue
                d = hdu.data[:nrows]
                tables.append({"hdu": i, "names": list(d.columns.names),
                               "rows": [[float(d[n][k]) for n in d.columns.names] for k in range(len(d))]})
        res[path.name] = tables
        log("peek", path.name)
    write_json(out, "peek", res)


STAGES = {
    "peek": stage_peek,
    "headers": stage_headers, "spectra": stage_spectra, "masks": stage_masks, "smica": stage_smica,
    "halfmission": stage_halfmission, "freq": stage_freq, "cutouts": stage_cutouts,
    "harmonics": stage_harmonics, "sim": stage_sim,
}


def main():
    raw, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    todo = sys.argv[3:] or list(STAGES)
    for name in todo:
        log("=== stage", name)
        STAGES[name](raw, out)
    log("done")


if __name__ == "__main__":
    main()
