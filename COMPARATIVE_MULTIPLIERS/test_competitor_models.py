#!/usr/bin/env python3
"""Verify exact candidate mathematical specifications of Table VII competitors
against Guo et al. (IEEE TVLSI 2026) Table VII (MRED%, NMED x 1e-4, PRED<=2%)
over the exact same 1,000,000-pair V1 outer-product dataset!

Table VII reference targets (16-bit signed, 1M uniform pairs):
  ABM1 [18]:          MRED=0.05%, NMED=0.11e-4, PRED=99.85%
  ABM2-C9 [18]:       MRED=0.07%, NMED=0.22e-4, PRED=99.68%
  RAD64 [19]:         MRED=0.14%, NMED=0.30e-4, PRED=99.48%
  Booth-Approx [33]:  MRED=0.06%, NMED=0.10e-4, PRED=99.57%
  AxBM1 [34]:         MRED=0.35%, NMED=0.20e-4, PRED=99.05%
  AxBM2 [34]:         MRED=0.39%, NMED=0.23e-4, PRED=98.88%
  Truncation-14 [22]: MRED=0.14%, NMED=0.08e-4, PRED=99.33%
  Truncation-16 [22]: MRED=0.62%, NMED=0.39e-4, PRED=98.21%
"""
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA_1M = ROOT / 'v1_raw_projects' / 'ABM_16x16_F18' / 'sim' / 'random_signed_16bit_numbers.txt'


def signed_arr(x, bits):
    s = 1 << (bits - 1)
    m = (1 << bits) - 1
    y = x & m
    return np.where(y >= s, y - (1 << bits), y)


def metrics(p, ex, label, tgt):
    e = p - ex
    ae = np.abs(e)
    nz = ex != 0
    red = ae[nz] / np.abs(ex[nz])
    med = float(np.mean(ae))
    nmed4 = (med / float(1 << 31)) * 1e4
    mred = float(np.mean(red) * 100.0)
    pred = float(np.mean(red <= 0.02) * 100.0)
    print(f'  {label:30s} | MRED={mred:6.4f}% (tgt {tgt[0]:4.2f}) | NMEDe-4={nmed4:6.4f} (tgt {tgt[1]:4.2f}) | PRED={pred:6.2f}% (tgt {tgt[2]:5.2f})')


def r8_digit(bu, lo):
    y0 = ((bu >> (lo - 1)) & 1) if lo > 0 else np.zeros_like(bu)
    y1 = (bu >> lo) & 1
    y2 = (bu >> (lo + 1)) & 1
    y3 = (bu >> (lo + 2)) & 1
    return -4 * y3 + 2 * y2 + y1 + y0


def test_axbm(a, bu, ex):
    print('\n--- Testing AxBM1 / AxBM2 (Waris et al. 2021 [34]) ---')
    # 16-bit Radix-8: 6 groups? Wait: 16 bits = 6*3 = 18 bits: sign-extended b[17:15] = b[15]
    # lo = 0, 3, 6, 9, 12, 15 -> d in [-4..4], shift = lo
    b_ext = bu | (np.where((bu >> 15) & 1, 0x3, 0) << 16)
    digits = [r8_digit(b_ext, lo) for lo in (0, 3, 6, 9, 12, 15)]
    # AxE1: +-3 -> +-4; AxE2: +3 -> +4, -3 -> -2 (or +3 -> +2, -3 -> -4)
    # Try approximating LSB k rows vs all rows!
    for k in range(1, 7):
        for name, fn in [
            (f'AxE1(+-3->+-4) {k} LSB rows', lambda d: np.where(d == 3, 4, np.where(d == -3, -4, d))),
            (f'AxE1(+-3->+-2) {k} LSB rows', lambda d: np.where(d == 3, 2, np.where(d == -3, -2, d))),
            (f'AxE2(+3->+4,-3->-2) {k} rows', lambda d: np.where(d == 3, 4, np.where(d == -3, -2, d))),
            (f'AxE2(+3->+2,-3->-4) {k} rows', lambda d: np.where(d == 3, 2, np.where(d == -3, -4, d))),
        ]:
            p = np.zeros_like(ex)
            for idx, (d, lo) in enumerate(zip(digits, (0, 3, 6, 9, 12, 15))):
                dd = fn(d) if idx < k else d
                p += (a * dd) << lo
            if k in (1, 2):
                metrics(p, ex, name, (0.35, 0.20, 99.05))
            if 'AxE2' in name and k in (1, 2):
                # Truncate 15 LSBs (mask ~0x7FFF)
                pt = (p >> 15) << 15
                metrics(pt, ex, name + ' T15', (0.39, 0.23, 98.88))


def test_rad64(a, bu, ex):
    print('\n--- Testing RAD64 (Leon et al. 2018 [19]: hybrid R16/R4) ---')
    # 16-bit: try LSB 1x R16 (4b) + 6x R4, or 2x R16 (8b) + 4x R4, rounding odd/hard multiples to nearest pow2 or 0!
    b_ext = bu | (np.where((bu >> 15) & 1, 0xF, 0) << 16)
    def r16_d(lo):
        ym1 = ((b_ext >> (lo - 1)) & 1) if lo > 0 else np.zeros_like(bu)
        return -8*((b_ext>>(lo+3))&1) + 4*((b_ext>>(lo+2))&1) + 2*((b_ext>>(lo+1))&1) + ((b_ext>>lo)&1) + ym1
    def r4_d(lo):
        ym1 = ((b_ext >> (lo - 1)) & 1) if lo > 0 else np.zeros_like(bu)
        return -2*((b_ext>>(lo+1))&1) + ((b_ext>>lo)&1) + ym1
    # Note: in Leon [19], RAD64 = 1x radix-64 (6b! -> 6b LSBs) or radix-16? Try both 6b & 8b exact+approx!
    def approx_r16(d, mode):
        if mode == 'pow2_up':
            lut = {-8:-8,-7:-8,-6:-4,-5:-4,-4:-4,-3:-4,-2:-2,-1:-1,0:0,1:1,2:2,3:4,4:4,5:4,6:4,7:8,8:8}
        elif mode == 'even':
            lut = {-8:-8,-7:-8,-6:-6,-5:-4,-4:-4,-3:-4,-2:-2,-1:0,0:0,1:0,2:2,3:4,4:4,5:4,6:6,7:8,8:8}
        elif mode == 'rad16_no357':
            lut = {-8:-8,-7:-8,-6:-4,-5:-4,-4:-4,-3:-2,-2:-2,-1:-1,0:0,1:1,2:2,3:2,4:4,5:4,6:4,7:8,8:8}
        elif mode == 'leon_r16': # round +-3->+-4, +-5->+-4, +-6->+-8, +-7->+-8
            lut = {-8:-8,-7:-8,-6:-8,-5:-4,-4:-4,-3:-4,-2:-2,-1:-1,0:0,1:1,2:2,3:4,4:4,5:4,6:8,7:8,8:8}
        arr = np.zeros_like(d)
        for k, v in lut.items():
            arr = np.where(d == k, v, arr)
        return arr
    for n_r16 in (1, 2, 3):
        for mode in ('pow2_up', 'even', 'rad16_no357', 'leon_r16'):
            p = np.zeros_like(ex)
            lo = 0
            for _ in range(n_r16):
                p += (a * approx_r16(r16_d(lo), mode)) << lo
                lo += 4
            while lo < 16:
                p += (a * r4_d(lo)) << lo
                lo += 2
            metrics(p, ex, f'RAD64 {n_r16}xR16 {mode}', (0.14, 0.30, 99.48))


def test_trunc(a, bu, ex):
    print('\n--- Testing Frustaci Truncation-14/16 [22] ---')
    for t in (14, 16):
        # Static vs rounded/compensated truncation check:
        p_raw = (ex >> t) << t
        p_comp = ((ex + (1 << (t - 1))) >> t) << t
        metrics(p_raw, ex, f'Raw floor trunc T={t}', (0.14 if t==14 else 0.62, 0.08 if t==14 else 0.39, 99.33 if t==14 else 98.21))
        metrics(p_comp, ex, f'Rounded +2^(T-1) T={t}', (0.14 if t==14 else 0.62, 0.08 if t==14 else 0.39, 99.33 if t==14 else 98.21))


def main():
    vals = np.array([int(ln.strip(), 2) for ln in DATA_1M.read_text().splitlines() if ln.strip()], dtype=np.int64)
    au = np.repeat(vals, len(vals))
    bu = np.tile(vals, len(vals))
    a = signed_arr(au, 16)
    b = signed_arr(bu, 16)
    ex = a * b
    test_axbm(a, bu, ex)
    test_rad64(a, bu, ex)
    test_trunc(a, bu, ex)


if __name__ == '__main__':
    main()
