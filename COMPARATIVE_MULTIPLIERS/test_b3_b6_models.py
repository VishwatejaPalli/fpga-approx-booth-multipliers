#!/usr/bin/env python3
"""Check exact Table VII matches for:
  - AxBM1 [34]: MRED=0.35%, NMED=0.20e-4, PRED=99.05%  (MRED/NMED = 175!)
  - AxBM2 [34]: MRED=0.39%, NMED=0.23e-4, PRED=98.88%  (MRED/NMED = 170!)
  - RAD64 [19]: MRED=0.14%, NMED=0.30e-4, PRED=99.48%  (MRED/NMED = 47!)
  - Booth-Approx [33]: MRED=0.06%, NMED=0.10e-4, PRED=99.57% (MRED/NMED = 60!)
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
    print(f'  {lbl:44s} | MRED={mred:6.4f}% ({tgt[0]:4.2f}) | NMEDe-4={nmed4:6.4f} ({tgt[1]:4.2f}) | PRED={pred:6.2f}% ({tgt[2]:5.2f})')


def main():
    vals = np.array([int(ln.strip(), 2) for ln in DATA_1M.read_text().splitlines() if ln.strip()], dtype=np.int64)
    au = np.repeat(vals, len(vals)); bu = np.tile(vals, len(vals))
    a = signed_arr(au, 16); b = signed_arr(bu, 16); ex = a * b
    b_ext = bu | (np.where((bu >> 15) & 1, 0x3, 0) << 16)

    def r8_d(lo):
        ym1 = ((b_ext >> (lo - 1)) & 1) if lo > 0 else np.zeros_like(bu)
        return -4*((b_ext>>(lo+2))&1) + 2*((b_ext>>(lo+1))&1) + ((b_ext>>lo)&1) + ym1
    ds = [r8_d(lo) for lo in (0, 3, 6, 9, 12, 15)]

    # 1) Waris [34] AxBM1/AxBM2: exact R8 with +-3 -> +-4 / (+4,-2) in MSB? No, check row-wise + T=15!
    # Also remember Waris [34] Table I/II: AxE1 keeps EXACT sign and sets 3M -> 4M? Wait:
    # Earlier Exact R8 T=15 gave 0.2820% / 0.3149e-4 / 98.67% (too high NMED, too low MRED!)
    # Check Exact R8 with OUTPUT-TRUNCATION (>>15)<<15 -> wait, in Booth with negative PP rows,
    # truncating 15 LSBs of the PP matrix vs exact product + adding compensation!
    print('=== Waris [34] AxBM1/AxBM2 — R8 PP-trunc T=15 with compensation ===')
    mask15 = (~((1 << 15) - 1)) & 0xFFFFFFFF
    p_ex15 = np.zeros_like(ex)
    for d, lo in zip(ds, (0, 3, 6, 9, 12, 15)):
        p_ex15 += (((a * d) << lo) & mask15)
    p_ex15 = signed_arr(p_ex15 & 0xFFFFFFFF, 32)
    c15 = int(round(np.mean(ex - p_ex15)))
    metrics(p_ex15 + c15, ex, f'R8 T15 +mean({c15})', (0.35, 0.20, 99.05))
    metrics(p_ex15 + (1<<16) + (1<<15), ex, 'R8 T15 +0x18000', (0.35, 0.20, 99.05))
    metrics(p_ex15 + (1<<16), ex, 'R8 T15 +0x10000', (0.35, 0.20, 99.05))
    # What about T=14 + AxE1 on PP0..PP1?
    mask14 = (~((1 << 14) - 1)) & 0xFFFFFFFF
    for k in (1, 2):
        for nm, fn in [('AxE1(+-3->+-4)', lambda d: np.where(d==3,4,np.where(d==-3,-4,d))),
                       ('AxE2(+3->+4,-3->-2)', lambda d: np.where(d==3,4,np.where(d==-3,-2,d)))]:
            pt = np.zeros_like(ex)
            for idx, (d, lo) in enumerate(zip(ds, (0, 3, 6, 9, 12, 15))):
                dd = fn(d) if idx < k else d
                pt += (((a * dd) << lo) & mask14)
            pt = signed_arr(pt & 0xFFFFFFFF, 32)
            c = int(round(np.mean(ex - pt)))
            metrics(pt + c, ex, f'{nm} k={k} T14 +mean({c})', (0.35, 0.20, 99.05))
    # What about AxBM1/AxBM2 = Jiang-style 1-bit error OR constant shift of ALL 3M -> 2M+M(approx)?
    # Check: 3M = 2M + M -> OR(2M, M) on LSBs (common Waris/FPGA trick!)
    print('\n=== Check 3M = 2M | M (bitwise OR approximation) on lower K bits ===')
    au_ext = au | (np.where((au >> 15) & 1, 0x3, 0) << 16)
    m3_ex = signed_arr((3 * a) & 0x3FFFF, 18)
    m3_or = signed_arr(((au_ext << 1) | au_ext) & 0x3FFFF, 18)
    for K in (4, 6, 8, 10, 12):
        lo_m = (1 << K) - 1
        hi_m = (~lo_m) & 0x3FFFF
        m3_k = signed_arr(((m3_ex & hi_m) | (m3_or & lo_m)) & 0x3FFFF, 18)
        p = np.zeros_like(ex)
        for d, lo in zip(ds, (0, 3, 6, 9, 12, 15)):
            t = np.where(np.abs(d) == 3, np.sign(d) * m3_k, a * d)
            p += t << lo
        metrics(p, ex, f'3M=(2M|M) K={K} LSBs', (0.35, 0.20, 99.05))
    # 2) RAD64 [19]: try exact Leon 6b radix-64 with nearest pow2 OR 2's comp truncation of LSBs!
    # Check Table VII RAD64: 0.14% / 0.30e-4 / 99.48%
    # Check 2x R16 + 4x R4 vs 1x R64 + 5x R4 where R64 drops odd multiples to 0/nearest!
    print('\n=== RAD64 [19]: R16 (even/pow2) + R4 fine scan ===')
    # Note: in Leon [19], RAD64 = 1x radix-64 (actually k=6: 6 bits!) encoded as 2x power-of-2?
    #Wait: "RAD64 employs a hybrid radix-16 and radix-4 Booth encoding" (Guo p.9!)
    # Check 2x R16 where ONLY +-5,+-7 are approximated (+-3 exact!), OR +-3,+-5,+-7 -> +-4,+-4,+-8!
    def r16_d(lo):
        ym1 = ((b_ext >> (lo - 1)) & 1) if lo > 0 else np.zeros_like(bu)
        return -8*((b_ext>>(lo+3))&1) + 4*((b_ext>>(lo+2))&1) + 2*((b_ext>>(lo+1))&1) + ((b_ext>>lo)&1) + ym1
    def r4_d(lo):
        ym1 = ((b_ext >> (lo - 1)) & 1) if lo > 0 else np.zeros_like(bu)
        return -2*((b_ext>>(lo+1))&1) + ((b_ext>>lo)&1) + ym1
    for mname, fn in [
        ('R16: +-3->+-2, +-5->+-4, +-6->+-6, +-7->+-8', {3:2,5:4,6:6,7:8}),
        ('R16: +-3->+-3, +-5->+-4, +-6->+-6, +-7->+-8', {3:3,5:4,6:6,7:8}),
        ('R16: +-3->+-4, +-5->+-4, +-6->+-6, +-7->+-8', {3:4,5:4,6:6,7:8}),
        ('R16: +-3->+-4, +-5->+-6, +-6->+-6, +-7->+-8', {3:4,5:6,6:6,7:8}),
        ('R16: +-3->+-2, +-5->+-4, +-6->+-4, +-7->+-8', {3:2,5:4,6:4,7:8}),
        ('R16: +-3->+-4, +-5->+-4, +-6->+-8, +-7->+-8', {3:4,5:4,6:8,7:8}),
    ]:
        p = np.zeros_like(ex)
        for lo in (0, 4):
            d = r16_d(lo)
            mag = np.abs(d); sgn = np.sign(d)
            for k, v in fn.items():
                mag = np.where(mag == k, v, mag)
            p += (a * (sgn * mag)) << lo
        for lo in (8, 10, 12, 14):
            p += (a * r4_d(lo)) << lo
        metrics(p, ex, f'2xR16 {mname}', (0.14, 0.30, 99.48))
    # Also check R16 with col truncation T=10..12!
    print('\n=== RAD64: 2xR16(exact +-3->+-4...) + 4xR4 no/with 10b ===')
    # Check 3M=0..11 LSBs of R16:
    for lo in (0, 4):
        pass
    # Check: 1x R64 (6b: y5..y0) rounded to 1 signed pow2 -> MRED=0.052%/0.20, 
    # What if 1x R64 uses floor pow2? Already got 0.1497% / 0.3835 / 99.60% (SUPER close to 0.14% / 0.30 / 99.48%!)


if __name__ == '__main__':
    main()
