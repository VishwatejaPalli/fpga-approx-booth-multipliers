#!/usr/bin/env python3
"""Decode App_radix8/App_radix16 LUT6 INIT and analyze per-row/per-column error in ABM 16x16."""
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
from analyze_v1_errors import model_abm16, signed_arr, bit, lut6_vec

INIT_APP = 0x0E4C2A6816543270

print("=== Decoding INIT_APP = 0x0E4C2A6816543270 ===")
print("Inputs: (I0,I1,I2)=(b0,b1,b2), I3=a[i] (1A), I4=a[i-1] (2A), I5=tri_a[i] (3A)")
for b2 in (0, 1):
    for b1 in (0, 1):
        for b0 in (0, 1):
            # Test what function of (I3,I4,I5) it outputs
            vals = {}
            for name, fn in [
                ("0", lambda x1, x2, x3: 0),
                ("1", lambda x1, x2, x3: 1),
                ("+1A", lambda x1, x2, x3: x1),
                ("-1A(inv)", lambda x1, x2, x3: 1 - x1),
                ("+2A", lambda x1, x2, x3: x2),
                ("-2A(inv)", lambda x1, x2, x3: 1 - x2),
                ("+3A", lambda x1, x2, x3: x3),
                ("-3A(inv)", lambda x1, x2, x3: 1 - x3),
            ]:
                ok = True
                for i3 in (0, 1):
                    for i4 in (0, 1):
                        for i5 in (0, 1):
                            idx = b0 | (b1 << 1) | (b2 << 2) | (i3 << 3) | (i4 << 4) | (i5 << 5)
                            if ((INIT_APP >> idx) & 1) != fn(i3, i4, i5):
                                ok = False
                                break
                        if not ok:
                            break
                    if not ok:
                        break
                if ok:
                    vals[name] = True
            d_lo = -4 * b2 + 2 * b1 + b0
            d_hi = d_lo + 1
            r16_lo = -8 * b2 + 4 * b1 + 2 * b0
            r16_hi = r16_lo + 1
            print(f"  b2b1b0={b2}{b1}{b0} -> r8 exact=({d_lo:+d},{d_hi:+d}) | r16 exact=({r16_lo:+d},{r16_hi:+d}) | LUT outputs: {list(vals.keys())}")

# Wait! Notice for 000..111, App_radix8 maps:
# Compute exact error per (row, F) on train split (100k independent random 16-bit pairs)
train_file = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli' / 'v2_train_16bit_100k.txt'
vecs = np.array([int(line.strip(), 16) for line in train_file.read_text().splitlines() if line.strip()], dtype=np.uint64)
a_u = ((vecs >> 16) & 0xFFFF).astype(np.int64)
b_u = (vecs & 0xFFFF).astype(np.int64)
a_s = signed_arr(a_u, 16)
b_s = signed_arr(b_u, 16)
exact_p = a_s * b_s
nz = exact_p != 0

print("\n=== Check row-by-row exact Radix-8 restoration on v2_train_16bit_100k ===")
for F in (14, 16, 18, 20):
    base = model_abm16(a_u, b_u, F)
    err = base - exact_p
    med0 = np.mean(np.abs(err))
    mred0 = np.mean(np.abs(err[nz]) / np.abs(exact_p[nz])) * 100
    bias0 = np.mean(err)
    print(f"\nF={F}: base MED={med0:,.1f} bias={bias0:,.1f} MRED={mred0:.4f}% max={np.max(np.abs(err)):,}")

    # Test per-row exact restoration? First compute how many LUTs each row uses in App_radix8
    for row_idx, off in [(1, 4), (2, 7), (3, 10), (4, 13)]:
        n_app = max(0, min(17, F - off))
        if n_app > 0:
            # Estimate error contribution of row_idx App_radix8 directly:
            lo_b = off
            d = -4 * bit(b_u, lo_b + 2) + 2 * bit(b_u, lo_b + 1) + bit(b_u, lo_b) + bit(b_u, lo_b - 1)
            # In exact vs approx:
            # Look at decoded App_radix8 digit vs exact digit d
            # (Computed after decoding above)
            pass

# Also check mean error of d_app - d_exact for radix-8 and radix-16!
# Decode exact shift mapping of INIT_APP
d_map = {}
for b2 in (0, 1):
    for b1 in (0, 1):
        for b0 in (0, 1):
            for code, fn in [
                (0, lambda x1, x2, x3: 0),
                (1, lambda x1, x2, x3: x1),
                (-1, lambda x1, x2, x3: 1 - x1),
                (2, lambda x1, x2, x3: x2),
                (-2, lambda x1, x2, x3: 1 - x2),
                (3, lambda x1, x2, x3: x3),
                (-3, lambda x1, x2, x3: 1 - x3),
            ]:
                if all(((INIT_APP >> (b0 | (b1 << 1) | (b2 << 2) | (i3 << 3) | (i4 << 4) | (i5 << 5))) & 1) == fn(i3, i4, i5)
                       for i3 in (0, 1) for i4 in (0, 1) for i5 in (0, 1)):
                    d_map[(b2, b1, b0)] = code
print("\n=== Radix-8 encoding error table (bm1=0 vs bm1=1) ===")
total_err_r8 = 0
for (b2, b1, b0), d_app in d_map.items():
    for bm1 in (0, 1):
        d_ex = -4 * b2 + 2 * b1 + b0 + bm1
        diff = d_app - d_ex
        total_err_r8 += diff
        print(f"  b[+2:-1]={b2}{b1}{b0}{bm1}: d_ex={d_ex:+d}, d_app={d_app:+d}, err={diff:+d}")
print(f"Sum of r8 digit errors = {total_err_r8} (avg = {total_err_r8/16:+.4f} * A per row!)")

print("\n=== Radix-16 encoding error table (b0=0 vs b0=1) ===")
total_err_r16 = 0
for (b3, b2, b1), d_app in d_map.items():
    for b0 in (0, 1):
        d_ex = -8 * b3 + 4 * b2 + 2 * b1 + b0
        diff = 2 * d_app - d_ex
        total_err_r16 += diff
        print(f"  b[3:0]={b3}{b2}{b1}{b0}: d_ex={d_ex:+d}, 2*d_app={2*d_app:+d}, err={diff:+d}")
print(f"Sum of r16 digit errors = {total_err_r16} (avg = {total_err_r16/16:+.4f} * A)")
