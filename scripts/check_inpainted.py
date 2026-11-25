"""How do the *_INP columns of the SMICA file differ from the plain ones?

    python -I scripts/check_inpainted.py RAW_DIR
"""
import sys
from pathlib import Path
import numpy as np
import healpy as hp
from astropy.io import fits

raw = Path(sys.argv[1])
with fits.open(raw / "COM_CMB_IQU-smica_2048_R3.00_full.fits", memmap=False) as h:
    d = h[1].data
    col = {n: d[n].astype(np.float32) for n in d.columns.names}

for a, b, m in (("I_STOKES", "I_STOKES_INP", "TMASKINP"), ("Q_STOKES", "Q_STOKES_INP", "PMASKINP"), ("U_STOKES", "U_STOKES_INP", "PMASKINP")):
    diff = (col[b] - col[a]).astype(np.float64)
    inside = col[m] < 0.5
    same = diff == 0
    print(f"{b} vs {a}: identical in {same.mean() * 100:.3f}% of pixels; "
          f"identical outside its inpainting mask: {same[~inside].mean() * 100:.3f}%; inside: {same[inside].mean() * 100:.3f}%")
    print(f"   rms difference outside mask {diff[~inside].std() * 1e6:.3f} uK, inside {diff[inside].std() * 1e6:.3f} uK; "
          f"rms of {a} outside {col[a][~inside].std() * 1e6:.3f}, of {b} outside {col[b][~inside].std() * 1e6:.3f}")

lmax = 1200
ell = np.arange(lmax + 1)
for a, b in (("I_STOKES", "I_STOKES_INP"), ("Q_STOKES", "Q_STOKES_INP")):
    ca = hp.anafast(hp.reorder(col[a].astype(np.float64), n2r=True), lmax=lmax, iter=0)
    cb = hp.anafast(hp.reorder(col[b].astype(np.float64), n2r=True), lmax=lmax, iter=0)
    r = cb / ca
    print(f"power ratio {b}/{a} at l = 10, 50, 100, 200, 400, 800, 1200:", " ".join(f"{r[l]:.4g}" for l in (10, 50, 100, 200, 400, 800, 1200)))
    # Gaussian beam fit over the multipoles where the ratio is between 0.05 and 0.9
    sel = (r > 0.05) & (r < 0.9) & (ell > 20)
    if sel.sum() > 20:
        slope = np.polyfit(ell[sel] * (ell[sel] + 1.0), np.log(r[sel]), 1)[0]      # ln r = -l(l+1) sigma^2
        if slope < 0:
            sigma = np.sqrt(-slope)
            print(f"   looks like extra smoothing of FWHM {np.degrees(sigma) * 60 * 2.3548:.1f} arcmin (fit over {sel.sum()} multipoles)")
    np.save(f"/tmp/claude-1000/-home-michael/34e7efd2-0045-5c35-96c6-28dd306c2005/scratchpad/ratio_{b}.npy", r)
