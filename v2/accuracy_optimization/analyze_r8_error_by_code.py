#!/usr/bin/env python3
"""Measure exact empirical error per Booth code and per bit-column of App_radix8 & App_radix16."""
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
from analyze_v1_errors import signed_arr, bit, lut6_vec

INIT_APP = 0x0E4C2A6816543270
INIT_X = 0x0180018006600660
INIT_ACC0 = 0x001E601818067800
INIT_ACC1 = 0xDFCFDDCCFEFCEECC

train_file = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli' / 'v2_train_16bit_100k.txt'
vecs = np.array([int(line.strip(), 16) for line in train_file.read_text().splitlines() if line.strip()], dtype=np.uint64)
a_u = ((vecs >> 16) & 0xFFFF).astype(np.int64)
b_u = (vecs & 0xFFFF).astype(np.int64)
a_s = signed_arr(a_u, 16)
N = len(a_u)
z = np.zeros(N, dtype=np.int64)
o = np.ones(N, dtype=np.int64)
tri_a_val = 3 * a_s
mult_a_s = a_s << 2

def sbit(v, k):
    return np.where(k >= 0, (v >> k) & 1, 0)

# Look at PP1 (offset 4, F=20 -> k=16 approx bits i=0..15)
lo_b = 4
k = 16
x4 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, o)
x3 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, z)

err_val = np.zeros(N, dtype=np.int64)
for i in range(k):
    s1 = lut6_vec(INIT_ACC0, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1))
    pp_acc = lut6_vec(INIT_ACC1, sbit(tri_a_val, i), s1, sbit(mult_a_s, i), x3, x4, bit(b_u, lo_b + 2))
    pp_app = lut6_vec(INIT_APP, bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1), sbit(tri_a_val, i))
    err_val += (pp_app - pp_acc) << i

code4 = (bit(b_u, lo_b + 2) << 3) | (bit(b_u, lo_b + 1) << 2) | (bit(b_u, lo_b) << 1) | bit(b_u, lo_b - 1)
print(f"=== PP1 lower k={k} bits: (PP_app - PP_acc) (unshifted) by b[6:3] ===")
print(f"{'b[6:3]':>6s} | {'count':>6s} | {'mean_err':>10s} | {'MAE':>10s} | {'err/2^k':>8s} | {'MAE/2^k':>8s} | {'approx==0?':>10s}")
for c in range(16):
    m = code4 == c
    print(f"{c:04b}   | {m.sum():6d} | {err_val[m].mean():10.1f} | {np.abs(err_val[m]).mean():10.1f} | {err_val[m].mean()/(1<<k):+8.4f} | {np.abs(err_val[m]).mean()/(1<<k):8.4f} | {'YES (000/111)' if c in (0,1,14,15) else ''}")
print(f"TOTAL  | {N:6d} | {err_val.mean():10.1f} | {np.abs(err_val).mean():10.1f} | {err_val.mean()/(1<<k):+8.4f} | {np.abs(err_val).mean()/(1<<k):8.4f}")

# Check exact MAE of replacing b2b1b0=111 output 0 -> b[lo_b+2] (=1 for 111? No! for 1111 d_ex=0, for 1110 d_ex=-1)
# Check ALL possible 8-tuple assignments (d_app(b2,b1,b0) in {0, 1, +1A, -1A, +2A, -2A, +3A, -3A}) for each b2b1b0!
print("\n=== Optimal 1-LUT6 replacement for EACH b2b1b0 (minimizing MAE of lower k bits) ===")
cands = {
    'const_0': lambda i: z,
    'const_1': lambda i: o,
    '+1A': lambda i: sbit(mult_a_s, i + 2),
    '-1A': lambda i: 1 - sbit(mult_a_s, i + 2),
    '+2A': lambda i: sbit(mult_a_s, i + 1),
    '-2A': lambda i: 1 - sbit(mult_a_s, i + 1),
    '+3A': lambda i: sbit(tri_a_val, i),
    '-3A': lambda i: 1 - sbit(tri_a_val, i),
}
# Precompute exact lower-k sum and candidate lower-k sums
acc_sum = np.zeros(N, dtype=np.int64)
for i in range(k):
    s1 = lut6_vec(INIT_ACC0, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1))
    pp_acc = lut6_vec(INIT_ACC1, sbit(tri_a_val, i), s1, sbit(mult_a_s, i), x3, x4, bit(b_u, lo_b + 2))
    acc_sum += pp_acc << i
cand_sums = {}
for name, fn in cands.items():
    cs = np.zeros(N, dtype=np.int64)
    for i in range(k):
        cs += fn(i) << i
    cand_sums[name] = cs

code3 = (bit(b_u, lo_b + 2) << 2) | (bit(b_u, lo_b + 1) << 1) | bit(b_u, lo_b)
orig_names = ['const_0', '+1A', '+2A', '+3A', '-3A', '-2A', '-1A', 'const_0']
for c3 in range(8):
    m = code3 == c3
    print(f"\n  b2b1b0={c3:03b} (orig={orig_names[c3]}):")
    ranked = sorted([(np.abs(cand_sums[nm][m] - acc_sum[m]).mean(), (cand_sums[nm][m] - acc_sum[m]).mean(), nm) for nm in cands])
    for mae, bias, nm in ranked[:4]:
        print(f"    {nm:8s}: MAE={mae:8.1f} ({mae/(1<<k):.4f}*2^k)  bias={bias:+9.1f} ({bias/(1<<k):+.4f}*2^k)")
    # Also test: HALF-BIT-SPLIT (MSB of lower k bits = const 1, LSBs = 0? Or exact midpoint = 2^(k-1)!)
    half = np.full(m.sum(), 1 << (k - 1), dtype=np.int64)
    print(f"    {'MID_0.5':8s}: MAE={np.abs(half - acc_sum[m]).mean():8.1f} ({np.abs(half - acc_sum[m]).mean()/(1<<k):.4f}*2^k)  bias={(half - acc_sum[m]).mean():+9.1f}")
    # Also test: for b2b1b0 = 000, compare (orig 0) vs (a_half = {0,1}x... -> 2^(k-1)*0? Wait: const 0111... or 1000...)
    # Specifically check 1-bit MSB error balance: setting PP[k-1] = b2 (WAIT!) vs setting ALL k bits to const_0/1!
