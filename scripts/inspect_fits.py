"""Print the structure of FITS files: HDUs, header cards, table columns.

    python -I scripts/inspect_fits.py FILE [FILE ...]
"""
import sys
from astropy.io import fits

for path in sys.argv[1:]:
    print("=" * 100)
    print(path)
    with fits.open(path, memmap=True) as hdul:
        for i, hdu in enumerate(hdul):
            hdr = hdu.header
            print(f"--- HDU {i}: {type(hdu).__name__} name={hdu.name!r} cards={len(hdr)}")
            for card in hdr.cards:
                print("   ", str(card).rstrip())
            if hasattr(hdu, "columns") and hdu.columns is not None:
                print("    columns:")
                for c in hdu.columns:
                    print(f"      {c.name:16s} format={c.format!s:8s} unit={c.unit!s}")
                print(f"    rows={hdr.get('NAXIS2')} row_bytes={hdr.get('NAXIS1')}")
