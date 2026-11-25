#!/usr/bin/env python
"""Pack the reduced Planck data and the page sources into one HTML file.

    python -I scripts/build_explorer.py DERIVED_DIR SRC_DIR OUT_DIR

Writes OUT_DIR/planck-data-explorer.html (opens on its own in a browser) and
OUT_DIR/planck-data-explorer.page.html (the same page without the outer
<html> wrapper, for publishing). Reads only DERIVED_DIR, never the raw files.
"""
import base64
import datetime
import json
import math
import re
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord

NB = 72            # histogram bins shown on the page
FREQS = ["030", "044", "070", "100", "143", "217", "353", "545", "857"]


# ---------------------------------------------------------------- helpers

def nice_ceil(x):
    if not (x > 0):
        return 1.0
    k = 10.0 ** math.floor(math.log10(x))
    for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if m * k >= x * 0.999:
            return float(m * k)
    return float(10 * k)


def nice_floor(x):
    if not (x > 0):
        return 0.0
    k = 10.0 ** math.floor(math.log10(x))
    for m in (10, 8, 6, 5, 4, 3, 2.5, 2, 1.5, 1.2, 1):
        if m * k <= x * 1.001:
            return float(m * k)
    return float(k)


def sig(x, n=5):
    """Round to n significant digits (keeps the JSON small)."""
    if x is None or isinstance(x, str):
        return x
    x = float(x)
    if x == 0 or not math.isfinite(x):
        return 0.0 if x == 0 else None
    d = n - 1 - int(math.floor(math.log10(abs(x))))
    r = round(x, d)
    return int(r) if d <= 0 else r


def sigs(a, n=5):
    return [sig(v, n) for v in np.asarray(a, dtype=float).tolist()]


def robust_sigma(a):
    a = a[np.isfinite(a)]
    lo, hi = np.percentile(a, [16, 84])
    return float(hi - lo) / 2.0


def degrade(a, nside_out):
    nside_in = int(round(math.sqrt(a.size / 12)))
    if nside_in == nside_out:
        return a
    return a.reshape(-1, (nside_in // nside_out) ** 2).mean(axis=1, dtype=np.float64).astype(np.float32)


class Packer:
    def __init__(self, derived):
        self.derived = Path(derived)
        self.blobs = {}
        self.layers = {}
        self.bytes = 0
        self.masks = {}

    def load(self, rel):
        return np.load(self.derived / rel)

    def keep(self, which, nside):
        key = (which, nside)
        if key not in self.masks:
            base = self.load(f"maps/mask_{which}_n256.npy")
            if which.startswith("hm_"):      # half-mission work also needs the common mask
                base = np.minimum(base, self.load(f"maps/mask_{which[3:]}_n256.npy"))
            self.masks[key] = degrade(base, nside) > 0.999
        return self.masks[key]

    # ---- encoding
    def _store(self, lid, raw):
        z = zlib.compress(raw, 9)
        self.blobs[lid] = base64.b64encode(z).decode("ascii")
        self.bytes += len(z)
        return len(z)

    def encode_i16(self, lid, values, step):
        peak = float(np.nanmax(np.abs(values)))
        if peak / step > 32000:
            step = peak / 32000
        step = float(f"{step:.4g}")
        q = np.round(values / step)
        bad = ~np.isfinite(values)
        q = np.clip(np.nan_to_num(q), -32767, 32767).astype(np.int32)
        q[bad] = -32768
        best = None
        for delta in (0, 1):
            d = np.diff(q, prepend=0) if delta else q
            b = d.astype(np.int16).view(np.uint8).reshape(-1, 2)
            raw = b[:, 0].tobytes() + b[:, 1].tobytes()
            z = len(zlib.compress(raw, 6))
            if best is None or z < best[0]:
                best = (z, delta, raw)
        size = self._store(lid, best[2])
        return {"codec": "i16", "step": step, "delta": best[1], "bytes": size}

    def encode_u8(self, lid, values):
        q = np.clip(np.round(values * 255), 0, 255).astype(np.uint8)
        size = self._store(lid, q.tobytes())
        return {"codec": "u8", "step": 1 / 255, "delta": 0, "bytes": size}

    # ---- display
    def display(self, arr, kind, stretch, keep, fixed=None):
        fixed = dict(fixed or {})
        ref = arr[keep] if keep is not None else arr
        ref = ref[np.isfinite(ref)]
        allv = arr[np.isfinite(arr)]
        a = None
        if kind == "mask":
            return {"lo": 0.0, "hi": 1.0, "a": None}
        if kind == "div":
            if stretch == "lin":
                r = nice_ceil(3.0 * robust_sigma(ref))
            else:
                a = nice_ceil(1.5 * robust_sigma(ref))
                p = np.percentile(allv, [0.02, 99.98])
                r = nice_ceil(max(abs(p[0]), abs(p[1])))
            lo, hi = -r, r
            if fixed.pop("asym", False):
                lo = -nice_ceil(abs(p[0])) if p[0] < 0 else 0.0
        else:
            p = np.percentile(allv, [0.1, 99.9])
            lo, hi = (nice_floor(p[0]) if p[0] > 0 else 0.0), nice_ceil(p[1])
            if stretch == "asinh":
                a = nice_ceil(float(np.median(ref)) - lo) if np.median(ref) > lo else nice_ceil(robust_sigma(ref))
        out = {"lo": lo, "hi": hi, "a": a}
        out.update(fixed)
        return out

    @staticmethod
    def to_u(v, stretch, a):
        return v if stretch == "lin" else np.arcsinh(v / a)

    def hist_from_array(self, arr, keep, disp, stretch):
        ulo, uhi = (self.to_u(np.float64(disp[k]), stretch, disp["a"]) for k in ("lo", "hi"))
        def one(v):
            v = v[np.isfinite(v)]
            uu = self.to_u(v.astype(np.float64), stretch, disp["a"])
            idx = np.floor((uu - ulo) / (uhi - ulo) * NB).astype(np.int64)
            return {"c": np.bincount(idx[(idx >= 0) & (idx < NB)], minlength=NB).tolist(),
                    "under": int((idx < 0).sum()), "over": int((idx >= NB).sum())}
        h = {"all": one(arr)}
        if keep is not None:
            h["keep"] = one(arr[keep])
        return h

    def hist_from_fine(self, fine, conv, disp, stretch):
        nf = len(fine["all"])
        t = fine["tlo"] + (np.arange(nf) + 0.5) * (fine["thi"] - fine["tlo"]) / nf
        v = fine["scale"] * np.sinh(t) * conv
        ulo, uhi = (self.to_u(np.float64(disp[k]), stretch, disp["a"]) for k in ("lo", "hi"))
        idx = np.floor((self.to_u(v, stretch, disp["a"]) - ulo) / (uhi - ulo) * NB).astype(np.int64)
        out = {}
        for key in ("all", "keep"):
            if key not in fine:
                continue
            c = np.asarray(fine[key], dtype=np.int64)
            ok = (idx >= 0) & (idx < NB)
            out[key] = {"c": np.bincount(idx[ok], weights=c[ok], minlength=NB).astype(np.int64).tolist(),
                        "under": int(c[idx < 0].sum()), "over": int(c[idx >= NB].sum())}
        return out

    @staticmethod
    def stats_from_facts(facts, conv):
        out = {"n_bad": facts.get("n_bad", 0)}
        for key in ("all", "keep"):
            f = facts.get(key)
            if not f or not f.get("n"):
                continue
            out[key] = {"n": f["n"], "min": sig(f["min"] * conv), "max": sig(f["max"] * conv),
                        "mean": sig(f["mean"] * conv), "std": sig(f["std"] * conv),
                        "p16": sig(f["pct"]["16"] * conv), "p50": sig(f["pct"]["50"] * conv), "p84": sig(f["pct"]["84"] * conv)}
        return out

    @staticmethod
    def stats_from_array(arr, keep):
        def one(v):
            v = v[np.isfinite(v)].astype(np.float64)
            p = np.percentile(v, [16, 50, 84])
            return {"n": int(v.size), "min": sig(v.min()), "max": sig(v.max()), "mean": sig(v.mean()),
                    "std": sig(v.std()), "p16": sig(p[0]), "p50": sig(p[1]), "p84": sig(p[2])}
        out = {"n_bad": int((~np.isfinite(arr)).sum()), "all": one(arr)}
        if keep is not None:
            out["keep"] = one(arr[keep])
        return out

    # ---- one layer
    def add(self, lid, rel, *, unit, kind="div", stretch="lin", conv=1.0, facts=None, keep=None,
            nside_out=None, div=32, fixed=None, shape=None, origin="file", native=None):
        arr = self.load(rel).astype(np.float64) * conv
        if shape is None:
            if nside_out:
                arr = degrade(arr.astype(np.float32), nside_out).astype(np.float64)
            nside = int(round(math.sqrt(arr.size / 12)))
            keep_arr = self.keep(keep, nside) if keep else None
            geom = {"nside": nside}
        else:
            keep_arr = None
            geom = {"w": shape[1], "h": shape[0]}
            arr = arr.ravel()
        layer = {"unit": unit, "kind": kind, "stretch": stretch, "origin": origin, **geom}
        if kind == "mask":
            layer.update(self.encode_u8(lid, arr))
            layer.update(self.display(arr, kind, stretch, None))
            layer["stats"] = {"kept": sig(facts["kept_fraction"], 6), "n": facts["n"], "n_kept": facts["n_kept"]} if facts else {"kept": sig(float(arr.mean()), 6)}
        else:
            ref = arr[keep_arr] if keep_arr is not None else arr
            layer.update(self.encode_i16(lid, arr, robust_sigma(ref) / div))
            disp = self.display(arr, kind, stretch, keep_arr, fixed)
            layer.update(disp)
            layer["hist"] = self.hist_from_array(arr, keep_arr, disp, stretch)
            layer["stats"] = {"shown": self.stats_from_array(arr, keep_arr)}
            if facts and "all" in facts:
                layer["stats"]["native"] = self.stats_from_facts(facts, conv)
        if native:
            layer["native"] = native
        self.layers[lid] = layer
        return layer


# ---------------------------------------------------------------- page data

def build(derived):
    D = Path(derived)
    J = {p.stem: json.loads(p.read_text()) for p in D.glob("*.json")}
    P = Packer(derived)
    uK, uK2 = 1e6, 1e12

    # --- cleaned CMB map
    sm = J["smica"]
    cols = sm["columns"]
    P.add("smica.I_STOKES", sm["maps"]["I_STOKES"], unit="µK", conv=uK, facts=cols["I_STOKES"], keep="int", div=64, fixed={"lo": -300.0, "hi": 300.0})
    P.add("smica.I_STOKES_INP", sm["maps"]["I_STOKES_INP"], unit="µK", conv=uK, facts=cols["I_STOKES_INP"], keep="int", nside_out=128, fixed={"lo": -300.0, "hi": 300.0})
    for c in ("Q_STOKES", "U_STOKES", "Q_STOKES_INP", "U_STOKES_INP"):
        P.add(f"smica.{c}", sm["maps"][c], unit="µK", conv=uK, facts=cols[c], keep="pol")
    for c in ("TMASK", "PMASK", "TMASKINP", "PMASKINP"):
        P.add(f"smica.{c}", sm["maps"][c], unit="", kind="mask", facts=cols[c])
    for key, rel in sm["smoothed"].items():
        comp, fw = key.split("_s")
        if comp != "I" and fw == "600":
            continue
        P.add(f"smica.{comp}_STOKES.s{fw}", rel, unit="µK", conv=uK, keep="int" if comp == "I" else "pol", origin="made")

    # --- half-mission difference
    hm = J["halfmission"]
    for c in ("I_STOKES", "Q_STOKES", "U_STOKES"):
        k = "hm_int" if c[0] == "I" else "hm_pol"
        P.add(f"hm.{c}", hm["maps"][c], unit="µK", conv=uK, facts=hm["columns"][c], keep=k, nside_out=64, origin="made")
        P.add(f"hm.{c}.rms", hm["rms_maps"][c], unit="µK", conv=uK, keep=k, kind="seq", origin="made", native="rms")

    # --- masks
    mk = J["masks"]
    P.add("mask_int.TMASK", mk["int"]["map256"], unit="", kind="mask", facts=mk["int"])
    P.add("mask_pol.PMASK", mk["pol"]["map256"], unit="", kind="mask", facts=mk["pol"])
    P.add("miss_int.TMASK", mk["hm_int"]["map"], unit="", kind="mask", facts=mk["hm_int"])
    P.add("miss_pol.PMASK", mk["hm_pol"]["map"], unit="", kind="mask", facts=mk["hm_pol"])

    # --- frequency maps
    fr = J["freq"]
    for f in FREQS:
        e = fr[f]
        real = {n.upper(): n for n in e["columns"]}
        mjy = f in ("545", "857")
        iu, vu = ("MJy/sr", "(MJy/sr)²") if mjy else ("µK", "µK²")
        ic, vc = (1.0, 1.0) if mjy else (uK, uK2)
        P.add(f"f{f}.I_STOKES", e["maps"][real["I_STOKES"]], unit=iu, conv=ic, facts=e["columns"][real["I_STOKES"]], keep="int",
              kind="seq" if mjy else "div", stretch="asinh", fixed=None if mjy else {"a": 50.0, "asym": True})
        for c in ("Q_STOKES", "U_STOKES"):
            if c in real:
                P.add(f"f{f}.{c}", e["maps"][real[c]], unit=iu, conv=ic, facts=e["columns"][real[c]], keep="pol", stretch="asinh")
        P.add(f"f{f}.HITS", e["maps"][real["HITS"]], unit="samples", facts=e["columns"][real["HITS"]], keep="int", kind="seq", stretch="asinh")
        if f == "143":
            P.add(f"f{f}.II_COV", e["maps"][real["II_COV"]], unit=vu, conv=vc, facts=e["columns"][real["II_COV"]], keep="int", kind="seq", stretch="asinh")
            for c in ("QQ_COV", "UU_COV"):
                P.add(f"f{f}.{c}", e["maps"][real[c]], unit=vu, conv=vc, facts=e["columns"][real[c]], keep="pol", kind="seq", stretch="asinh")
            for c in ("IQ_COV", "IU_COV", "QU_COV"):
                P.add(f"f{f}.{c}", e["maps"][real[c]], unit=vu, conv=vc, facts=e["columns"][real[c]], keep="pol")

    # --- one field at full resolution
    cu = J["cutouts"]
    npx = cu["field"]["npx"]
    P.add("cut.smica_I", cu["maps"]["smica_I"], unit="µK", conv=uK, shape=(npx, npx), fixed={"lo": -300.0, "hi": 300.0})
    P.add("cut.smica_Q", cu["maps"]["smica_Q"], unit="µK", conv=uK, shape=(npx, npx))
    P.add("cut.hmdiff_I", cu["maps"]["hmdiff_I"], unit="µK", conv=uK, shape=(npx, npx), fixed={"lo": -300.0, "hi": 300.0}, origin="made")
    P.add("cut.f143_I", cu["maps"]["f143_I"], unit="µK", conv=uK, shape=(npx, npx))

    data = {"layers": P.layers}

    # --- files and their structure
    files = {}
    for name, info in J["headers"].items():
        entry = {"bytes": info["bytes"]}
        if "hdus" in info:
            entry["hdus"] = info["hdus"]
            entry["peek"] = J["peek"].get(name, [])
        else:
            entry["lines"], entry["head"] = info["lines"], info["head"]
        files[name] = entry
    data["files"] = files

    # --- power spectra
    sp = J["spectra"]
    def cols_of(key, names):
        rows = np.array(sp[key]["rows"])
        return {n: sigs(rows[:, i]) for i, n in enumerate(names)}
    spectra = {}
    for k in ("tt", "te", "ee"):
        spectra[k] = {"full": cols_of(f"{k}_full", ["l", "d", "lo", "hi"]),
                      "binned": cols_of(f"{k}_binned", ["l", "d", "lo", "hi", "fit"])}
    spectra["bb"] = cols_of("bb_lowl", ["l", "d", "e"])
    th = np.array(sp["theory"]["rows"])
    spectra["theory"] = {n: sigs(th[:, i]) for i, n in enumerate(["l", "tt", "te", "ee", "bb", "pp"])}
    spectra["params"] = [{"name": r["name"], "value": sig(r["value"], 7), "latex": r["latex"]} for r in sp["params"]["rows"]]
    spectra["params_head"] = sp["params"]["head"]
    spectra["first_lines"] = {k: sp[k]["first_line"] for k in sp if k != "params"}

    # --- beam table, the map's own spectra, and noise
    hz = J["harmonics"]
    lmax = hz["lmax"]
    ell = np.arange(lmax + 1)
    beam_i = np.array(sm["beam"]["int"])
    beam_p = np.array(sm["beam"]["pol"])
    pw = np.array(hz["pixwin_2048"])
    fac = ell * (ell + 1) / (2 * np.pi) * 1e12
    thl = th[:, 0].astype(int)
    th_tt = np.zeros(4097); th_ee = np.zeros(4097); th_bb = np.zeros(4097)
    th_tt[thl], th_ee[thl], th_bb[thl] = th[:, 1], th[:, 3], th[:, 4]
    m_tt, n_tt = np.array(hz["map"]["TT"]), np.array(hz["noise"]["TT"])
    m_ee, n_ee, n_bb = np.array(hz["map"]["EE"]), np.array(hz["noise"]["EE"]), np.array(hz["noise"]["BB"])
    with np.errstate(divide="ignore", invalid="ignore"):
        est_tt = (m_tt - n_tt) / (beam_i[: lmax + 1] * pw) ** 2 * fac
        est_ee = (m_ee - n_ee) / (beam_p[: lmax + 1] * pw) ** 2 * fac
    edges = [2, 10, 30] + list(range(60, 1501, 30))
    est = {"l": [], "lo": [], "hi": [], "tt": [], "ee": []}
    for a, b in zip(edges[:-1], edges[1:]):
        est["l"].append(sig((a + b - 1) / 2)); est["lo"].append(a); est["hi"].append(b - 1)
        est["tt"].append(sig(est_tt[a:b].mean())); est["ee"].append(sig(est_ee[a:b].mean()) if b <= 1021 else None)
    spectra["estimate"] = est
    nb_edges = list(range(2, 30, 4)) + list(range(30, lmax + 1, 25))
    sn = {"l": [], "tt_signal": [], "tt_noise": [], "ee_signal": [], "ee_noise": []}
    win_i, win_p = (beam_i[: lmax + 1] * pw) ** 2, (beam_p[: lmax + 1] * pw) ** 2
    for a, b in zip(nb_edges[:-1], nb_edges[1:]):
        sn["l"].append(sig((a + b - 1) / 2))
        sn["tt_signal"].append(sig((th_tt[a:b] * win_i[a:b]).mean())); sn["tt_noise"].append(sig((n_tt[a:b] * fac[a:b]).mean()))
        sn["ee_signal"].append(sig((th_ee[a:b] * win_p[a:b]).mean())); sn["ee_noise"].append(sig((n_ee[a:b] * fac[a:b]).mean()))
    spectra["signal_noise"] = sn
    data["spectra"] = spectra

    L = np.arange(len(beam_i))
    def fwhm_of(b):
        sel = (b > 0.05) & (b < 0.95) & (L > 50)
        slope = np.polyfit(L[sel] * (L[sel] + 1.0), np.log(b[sel]), 1)[0]
        return float(np.degrees(np.sqrt(-2 * slope)) * 60 * 2.3548)
    step = 8
    data["beam"] = {"l": L[::step].tolist(), "int": sigs(beam_i[::step], 4), "pol": sigs(beam_p[::step], 4),
                    "first": {"int": sigs(beam_i[:4], 6), "pol": sigs(beam_p[:4], 6)},
                    "fwhm_int": sig(fwhm_of(beam_i), 3), "fwhm_pol": sig(fwhm_of(beam_p), 3),
                    "half_l": int(L[(beam_i < 0.5) & (L > 2)][0]), "rows": len(beam_i),
                    "int_last": int(L[beam_i > 1e-3][-1]), "pol_last": int(L[beam_p > 1e-3][-1])}

    # --- typical size of signal and noise at different smoothing scales (uK)
    def gauss(fwhm_arcmin, n):
        s = math.radians(fwhm_arcmin / 60) / 2.3548
        l = np.arange(n)
        return np.exp(-0.5 * l * (l + 1) * s * s)
    cl_tt = np.zeros(4097); cl_p = np.zeros(4097)
    l4 = np.arange(4097)
    with np.errstate(divide="ignore", invalid="ignore"):
        cl_tt[2:] = th_tt[2:] * 2 * np.pi / (l4[2:] * (l4[2:] + 1.0))
        cl_p[2:] = (th_ee[2:] + th_bb[2:]) * 2 * np.pi / (l4[2:] * (l4[2:] + 1.0))
    w4 = (2 * l4 + 1) / (4 * np.pi)
    wl = (2 * ell + 1) / (4 * np.pi)
    scales = []
    hmc = hm["columns"]
    for fw in (5, 10, 30, 60, 120, 300, 600):
        if fw == 5:
            b_tot_i, b_tot_p = beam_i * np.pad(pw, (0, 4097 - pw.size), constant_values=pw[-1]), beam_p * np.pad(pw, (0, 4097 - pw.size), constant_values=pw[-1])
            t_noise = hmc["I_STOKES"]["keep"]["std"] * 1e6
            p_noise = 0.5 * (hmc["Q_STOKES"]["keep"]["std"] + hmc["U_STOKES"]["keep"]["std"]) * 1e6
        else:
            b_tot_i = b_tot_p = gauss(fw, 4097)
            extra = gauss(math.sqrt(fw * fw - 25.0), lmax + 1)
            t_noise = math.sqrt(float((wl * n_tt * extra ** 2).sum())) * 1e6
            p_noise = math.sqrt(float((wl * 0.5 * (n_ee + n_bb) * extra ** 2).sum())) * 1e6
        scales.append({"fwhm": fw,
                       "t_signal": sig(math.sqrt(float((w4 * cl_tt * b_tot_i ** 2).sum())), 3), "t_noise": sig(t_noise, 3),
                       "p_signal": sig(math.sqrt(float((w4 * 0.5 * cl_p * b_tot_p ** 2).sum())), 3), "p_noise": sig(p_noise, 3)})
    data["scales"] = scales

    # --- numbers quoted in the text
    total = sum(f["bytes"] for f in files.values())
    c_all, c_keep = cols["I_STOKES"]["all"], cols["I_STOKES"]["keep"]
    inp = None
    data["facts"] = {
        "n_files": len(files), "total_bytes": total,
        "fsky_int": mk["int"]["kept_fraction"], "fsky_pol": mk["pol"]["kept_fraction"],
        "fsky_both": mk["both"]["int_and_pol"], "fsky_hm_int": mk["both"]["hm_int"], "fsky_hm_pol": mk["both"]["hm_pol"],
        "miss_int": mk["hm_int"]["kept_fraction"], "miss_pol": mk["hm_pol"]["kept_fraction"],
        "smica_tmask": cols["TMASK"]["kept_fraction"], "smica_pmask": cols["PMASK"]["kept_fraction"],
        "smica_tmaskinp": cols["TMASKINP"]["kept_fraction"], "smica_pmaskinp": cols["PMASKINP"]["kept_fraction"],
        "tmask_differs": cols["TMASK"]["differs_from_common_mask"],
        "t_std_keep": c_keep["std"] * 1e6, "t_std_all": c_all["std"] * 1e6, "t_min_all": c_all["min"] * 1e6, "t_max_all": c_all["max"] * 1e6,
        "q_std_keep": cols["Q_STOKES"]["keep"]["std"] * 1e6, "u_std_keep": cols["U_STOKES"]["keep"]["std"] * 1e6,
        "qinp_std_keep": cols["Q_STOKES_INP"]["keep"]["std"] * 1e6,
        "t_noise": hmc["I_STOKES"]["keep"]["std"] * 1e6, "q_noise": hmc["Q_STOKES"]["keep"]["std"] * 1e6, "u_noise": hmc["U_STOKES"]["keep"]["std"] * 1e6,
        "monopole_uK": sm["monopole_dipole"]["monopole"] * 1e6, "dipole_uK": sm["monopole_dipole"]["dipole_amplitude"] * 1e6,
        "cutout": cu["field"], **noise_by_latitude(P, hm),
        "built": datetime.date.today().isoformat(),
        "page_bytes_maps": P.bytes,
    }
    data["facts"] = {k: (sig(v, 6) if isinstance(v, float) else v) for k, v in data["facts"].items()}

    # --- frequency-channel header values
    chan = {}
    for f in FREQS:
        name = fr[f]["file"]
        keys = next(h for h in J["headers"][name]["hdus"] if h["index"] == 1).get("keys", {})
        cf = fr[f]["columns"]
        real = {n.upper(): n for n in cf}
        chan[f] = {"file": name, "nside": fr[f]["nside"],
                   "centre": float(keys.get("RESTFRQ", keys.get("RESTFREQ", 0))), "bandwidth": float(keys.get("BNDWID", 0)),
                   "hits_median": cf[real["HITS"]]["all"]["pct"]["50"], "hits_max": cf[real["HITS"]]["all"]["max"],
                   "ii_cov_median": cf[real["II_COV"]]["keep"]["pct"]["50"]}
    data["channels"] = chan

    # --- places on the sky (Galactic degrees)
    def gal(ra, dec):
        c = SkyCoord(ra=ra * u.deg, dec=dec * u.deg, frame="icrs").galactic
        return [round(float(c.l.deg), 2), round(float(c.b.deg), 2)]
    data["landmarks"] = [
        {"name": "Galactic centre", "lb": [0.0, 0.0], "kind": "galaxy"},
        {"name": "Large Magellanic Cloud", "lb": gal(80.894, -69.756), "kind": "galaxy", "place": "left"},
        {"name": "Small Magellanic Cloud", "lb": gal(13.187, -72.829), "kind": "galaxy"},
        {"name": "Andromeda (M31)", "lb": gal(10.685, 41.269), "kind": "galaxy"},
        {"name": "Orion Nebula", "lb": gal(83.822, -5.391), "kind": "galaxy"},
        {"name": "Coma cluster", "lb": gal(194.953, 27.981), "kind": "galaxy"},
        {"name": "North ecliptic pole", "lb": gal(270.0, 66.5607), "kind": "scan"},
        {"name": "South ecliptic pole", "lb": gal(90.0, -66.5607), "kind": "scan"},
        {"name": "Cold Spot", "lb": [209.0, -57.0], "kind": "cmb", "place": "below"},
    ]
    data["candidates"] = [
        {"id": 2, "lb": [208.0, -57.3], "radius": 6.4, "sign": "cold", "note": "the Cold Spot"},
        {"id": 3, "lb": [320.8, -33.0], "radius": 6.5, "sign": "hot", "note": ""},
        {"id": 7, "lb": [185.7, -79.0], "radius": 4.6, "sign": "cold", "note": ""},
        {"id": 10, "lb": [269.1, -77.2], "radius": 4.2, "sign": "cold", "note": ""},
    ]
    return data, P.blobs, P


def noise_by_latitude(P, hm):
    """Median noise per file pixel near the ecliptic poles and near the ecliptic plane (uK)."""
    import healpy as hp
    out = {}
    l, b = hp.pix2ang(128, np.arange(12 * 128 * 128), nest=True, lonlat=True)
    beta = np.abs(SkyCoord(l=l * u.deg, b=b * u.deg, frame="galactic").barycentrictrueecliptic.lat.deg)
    for c, key in (("I_STOKES", "t"), ("Q_STOKES", "q")):
        r = P.load(hm["rms_maps"][c]) * 1e6
        keep = P.keep("hm_int" if key == "t" else "hm_pol", 128)
        out[f"{key}_noise_pole"] = float(np.median(r[keep & (beta > 75)]))
        out[f"{key}_noise_plane"] = float(np.median(r[keep & (beta < 15)]))
    return out


# ---------------------------------------------------------------- output

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap">')


def main():
    derived, src, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    data, blobs, packer = build(derived)
    template = (src / "template.html").read_text()
    css = (src / "style.css").read_text()
    js = "\n".join((src / n).read_text() for n in ("healpix.js", "colormap.js", "decode.js", "sky.js", "chart.js", "area.js", "content.js", "app.js"))
    js = re.sub(r"\nif \(typeof module !== \"undefined\"\)[^\n]*", "", js)
    assert "</script" not in js.lower()
    node = shutil.which("node")
    if node:                                   # catch a syntax slip before it reaches a browser
        check = subprocess.run([node, "--check", "-"], input=js, text=True, capture_output=True)
        if check.returncode:
            sys.exit("JavaScript does not parse:\n" + check.stderr[:800])

    used = set(re.findall(r"[\"'`]((?:smica|hm|mask_int|mask_pol|miss_int|miss_pol|cut|f\d{3})\.[A-Za-z_0-9.]+)[\"'`]", (src / "content.js").read_text()))
    missing = sorted(i for i in used if i not in data["layers"])
    if missing:
        print("WARNING: content.js names layers that do not exist:", missing)

    data_json = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    blob_tags = "\n".join(f'<script type="application/x-planck-blob" id="blob-{k}">{v}</script>' for k, v in blobs.items())
    title = re.search(r"<title>(.*?)</title>", template).group(1)
    body = (template.replace("{{CSS}}", css).replace("{{FONTS}}", FONTS)
            .replace("{{DATA}}", f'<script type="application/json" id="planck-data">{data_json}</script>')
            .replace("{{BLOBS}}", blob_tags).replace("{{JS}}", f"<script>\n{js}\n</script>"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "planck-data-explorer.page.html").write_text(body)
    standalone = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                  '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                  '</head>\n<body>\n' + body + "\n</body>\n</html>\n")
    (out / "planck-data-explorer.html").write_text(standalone)

    sizes = sorted(((v["bytes"], k) for k, v in data["layers"].items()), reverse=True)
    print(f"layers: {len(sizes)}; map bytes {packer.bytes / 1e6:.2f} MB; data json {len(data_json) / 1e6:.2f} MB; "
          f"js {len(js) / 1e3:.0f} KB; css {len(css) / 1e3:.0f} KB; page {len(standalone.encode()) / 1e6:.2f} MB ({title})")
    print("largest:", ", ".join(f"{k} {b / 1e3:.0f}K" for b, k in sizes[:6]))


if __name__ == "__main__":
    main()
