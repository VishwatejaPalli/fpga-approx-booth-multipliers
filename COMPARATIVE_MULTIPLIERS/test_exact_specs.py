#!/usr/bin/env python3
"""Verify exact PP-column truncation (Frustaci et al. 2020 [22] fixed/dynamic truncation),
AxBM1/AxBM2 (Waris et al. 2021 [34] LSB-truncated/LUT approx), and RAD64 (Leon et al. 2018 [19])
against Guo et al. (IEEE TVLSI 2026) Table VII over the exact 1M V1 outer-product dataset.
"""
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA_1M = ROOT / 'v1_raw_projects' / 'ABM_16x16_F18' / 'sim' / 'random_signed_16bit_numbers.txt'


def signed_arr(x, bits):
    s = 1 << (bits - 1)
    y = x & ((1 << bits) - 1)
    return np.where(y >= s, y - (1 << bits), y)


def metrics(p, ex, lbl, tgt):
    e = p - ex
    ae = np.abs(e)
    nz = ex != 0
    red = ae[nz] / np.abs(ex[nz])
    med = float(np.mean(ae))
    nmed4 = (med / float(1 << 31)) * 1e4
    mred = float(np.mean(red) * 100.0)
    pred = float(np.mean(red <= 0.02) * 100.0)
    print(f'  {lbl:38s} | MRED={mred:6.4f}% ({tgt[0]:4.2f}) | NMEDe-4={nmed4:6.4f} ({tgt[1]:4.2f}) | PRED={pred:6.2f}% ({tgt[2]:5.2f})')


def main():
    vals = np.array([int(ln.strip(), 2) for ln in DATA_1M.read_text().splitlines() if ln.strip()], dtype=np.int64)
    au = np.repeat(vals, len(vals))
    bu = np.tile(vals, len(vals))
    a = signed_arr(au, 16)
    b = signed_arr(bu, 16)
    ex = a * b

    # 1) Baugh-Wooley / AND-array partial-product column truncation (dropping columns < T, no/with bias)
    print('=== Frustaci [22] Partial-Product Column Truncation (drop bits < T) ===')
    for T, tgt in [(14, (0.14, 0.08, 99.33)), (16, (0.62, 0.39, 98.21))]:
        # Exact BW rows masked at column T
        mask = (~((1 << T) - 1)) & 0xFFFFFFFF
        p_raw = np.zeros_like(ex)
        for i in range(16):
            bi = (bu >> i) & 1
            if i < 15:
                # row = a[14:0]*bi + (~(a[15]*bi))<<15
                row_lo = (au & 0x7FFF) * bi
                row_hi = (1 ^ (((au >> 15) & 1) & bi)) << 15
                row = (row_lo | row_hi) << i
            else:
                # row = (~(a[14:0]*bi)) + (a[15]&bi)<<15
                row_lo = ((au & 0x7FFF) * bi) ^ 0x7FFF
                row_hi = (((au >> 15) & 1) & bi) << 15
                row = (row_lo | row_hi) << 15
            p_raw += (row & mask)
        p_raw = signed_arr((p_raw + 0x80010000) & 0xFFFFFFFF, 32)
        metrics(p_raw, ex, f'BW PP-trunc T={T} (uncomp)', tgt)
        # Try Frustaci error-compensation constant (add average carry from truncated cols)
        c_est = int(round(np.mean(ex - p_raw)))
        # Also power-of-2 / single-bit constant rounded to column T
        c_bit = (c_est >> T) << T
        metrics(p_raw + c_est, ex, f'BW PP-trunc T={T} (+mean={c_est})', tgt)
        metrics(p_raw + c_bit, ex, f'BW PP-trunc T={T} (+bit={c_bit})', tgt)
        # Also try keeping column T-1 (dynamic truncation with h=1) and shifting/dropping!
        mask1 = (~((1 << (T - 1)) - 1)) & 0xFFFFFFFF
        p_h1 = np.zeros_like(ex)
        for i in range(16):
            bi = (bu >> i) & 1
            if i < 15:
                row = ((au & 0x7FFF) * bi | ((1 ^ (((au >> 15) & 1) & bi)) << 15)) << i
            else:
                row = (((au & 0x7FFF) * bi) ^ 0x7FFF | ((((au >> 15) & 1) & bi) << 15)) << 15
            p_h1 += (row & mask1)
        p_h1 = signed_arr((p_h1 + 0x80010000) & 0xFFFFFFFF, 32)
        metrics(p_h1, ex, f'BW PP-trunc T-1={T-1} (1 extra col)', tgt)

    # 2) AxBM1 / AxBM2 (Waris et al. 2021 [34]): check AxE1 / AxE2 applied to ALL 6 R8 rows!
    print('\n=== AxBM1 / AxBM2 (Waris et al. 2021 [34]) — ALL rows & k rows ===')
    b_ext = bu | (np.where((bu >> 15) & 1, 0x3, 0) << 16)
    def r8_d(lo):
        ym1 = ((b_ext >> (lo - 1)) & 1) if lo > 0 else np.zeros_like(bu)
        return -4*((b_ext>>(lo+2))&1) + 2*((b_ext>>(lo+1))&1) + ((b_ext>>lo)&1) + ym1
    digits = [r8_d(lo) for lo in (0, 3, 6, 9, 12, 15)]
    # Check AxE1 (+-3 -> +-4) on lower 1..3 rows AND exact column trunc!
    for k in (1, 2, 3):
        for fn_name, fn in [
            ('AxE1(+-3->+-4)', lambda d: np.where(d == 3, 4, np.where(d == -3, -4, d))),
            ('AxE2(+3->+4,-3->-2)', lambda d: np.where(d == 3, 4, np.where(d == -3, -2, d))),
            ('AxE2(+3->+2,-3->-4)', lambda d: np.where(d == 3, 2, np.where(d == -3, -4, d))),
        ]:
            p = np.zeros_like(ex)
            for idx, (d, lo) in enumerate(zip(digits, (0, 3, 6, 9, 12, 15))):
                dd = fn(d) if idx < k else d
                p += (a * dd) << lo
            metrics(p, ex, f'{fn_name} k={k} (no T)', (0.35, 0.20, 99.05))
            # Check radix-8 PP-column truncation T=15 (common in AxBM2!)
            mask15 = (~((1 << 15) - 1)) & 0xFFFFFFFF
            pt = np.zeros_like(ex)
            for idx, (d, lo) in enumerate(zip(digits, (0, 3, 6, 9, 12, 15))):
                dd = fn(d) if idx < k else d
                pt += (((a * dd) << lo) & mask15)
            pt = signed_arr(pt & 0xFFFFFFFF, 32)
            metrics(pt, ex, f'{fn_name} k={k} T15', (0.39, 0.23, 98.88))

    # 3) Check Radix-64 (6-bit LSB group in Leon et al. [19]!) -> PP0 uses b[5:0] (6 bits!), PP1..PP5 use R4 on b[15:5]
    print('\n=== RAD64 (Leon [19]): 6-bit LSB Radix-64 nearest-pow2 + 5x R4 ===')
    d6 = -32*((b_ext>>5)&1) + 16*((b_ext>>4)&1) + 8*((b_ext>>3)&1) + 4*((b_ext>>2)&1) + 2*((b_ext>>1)&1) + (b_ext&1)
    # Round d6 in [-32..31] to nearest signed power of two (+-1,2,4,8,16,32 or 0)
    def nearest_pow2_signed(x):
        out = np.zeros_like(x)
        sgn = np.sign(x)
        mag = np.abs(x)
        # thresholds midpoints: 0,1,2,4,8,16,32 -> cutoffs 0.5, 1.5, 3, 6, 12, 24
        pm = np.where(mag == 0, 0,
             np.where(mag <= 1, 1,
             np.where(mag <= 2, 2,
             np.where(mag <= 5, 4,
             np.where(mag <= 11, 8,
             np.where(mag <= 23, 16, 32))))))
        return sgn * pm
    p_r64 = a * nearest_pow2_signed(d6)
    for lo in (6, 8, 10, 12, 14):
        ym1 = (b_ext >> (lo - 1)) & 1
        d4 = -2*((b_ext>>(lo+1))&1) + ((b_ext>>lo)&1) + ym1
        p_r64 += (a * d4) << lo
    metrics(p_r64, ex, 'RAD64: 1xR64(pow2) + 5xR4', (0.14, 0.30, 99.48))
    # Also try 8-bit Radix-256? Wait check nearest pow2 of d6 + drop LSBs
    # Or R4 approx: Leon's Table II: 6-bit RAD64 = 1xR4? No, 6-bit R64 with MSB-biased pow2:
    p_r64b = a * np.where(np.abs(d6) == 0, 0, np.sign(d6) * (1 << np.floor(np.log2(np.maximum(np.abs(d6), 1))).astype(np.int64)))
    for lo in (6, 8, 10, 12, 14):
        ym1 = (b_ext >> (lo - 1)) & 1
        d4 = -2*((b_ext>>(lo+1))&1) + ((b_ext>>lo)&1) + ym1
        p_r64b += (a * d4) << lo
    metrics(p_r64b, ex, 'RAD64: 1xR64(floor pow2) + 5xR4', (0.14, 0.30, 99.48))


if __name__ == '__main__':
    main()
