#!/usr/bin/env python3
"""Full Pareto sweep on v2_train_16bit_100k: decoupled F_r8 + selective Type-A carry correction (Step 1 & Step 2) + Neg correction + App_radix16 check."""
from pathlib import Path
import sys
import csv
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
from analyze_v1_errors import signed_arr, bit, lut6_vec, carry4_vec

INIT_APP = 0x0E4C2A6816543270
INIT_X = 0x0180018006600660
INIT_ACC0 = 0x001E601818067800
INIT_ACC1 = 0xDFCFDDCCFEFCEECC
INIT_S0 = 0xF18FF18F0E700E70
INIT_S1 = 0xFF0180FFFF0180FF
INIT_PROP_STAR = 0x1FF8F81FF81F1FF8
INIT_PROP_EX = 0x17E8E817E81717E8
INIT_GEN_EX = 0xE80000E800E8E800
INIT_TYPEB_LO = 0x7887877880080880
INIT_TYPEB_HI = 0xE81717E800E8E800

train_file = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli' / 'v2_train_16bit_100k.txt'
vecs = np.array([int(line.strip(), 16) for line in train_file.read_text().splitlines() if line.strip()], dtype=np.uint64)
a_u = ((vecs >> 16) & 0xFFFF).astype(np.int64)
b_u = (vecs & 0xFFFF).astype(np.int64)
a_s = signed_arr(a_u, 16)
b_s = signed_arr(b_u, 16)
exact_p = a_s * b_s
nz = exact_p != 0
N = len(a_u)
z = np.zeros(N, dtype=np.int64)
o = np.ones(N, dtype=np.int64)
tri_a_val = 3 * a_s
mult_a_s = a_s << 2

def sbit(v, k):
    return np.where(k >= 0, (v >> k) & 1, 0)

def eval_combo(F_r8, F_s1, F_s2, F_base, fix_r8_row_exact=()):
    """
    F_r8 : approximate_bit for App_radix8 (PP1..PP4)
    F_s1 : approximate_bit for Step 1 Type-A* -> Type-A boundary
    F_s2 : approximate_bit for Step 2 Type-A* -> Type-A boundary
    """
    PP0 = [lut6_vec(INIT_APP, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), z, z, z)]
    for i in range(1, 18):
        PP0.append(lut6_vec(INIT_APP, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), sbit(mult_a_s, i + 1), sbit(mult_a_s, i), sbit(tri_a_val, i - 1)))
    s0_o6 = lut6_vec(INIT_S0, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), bit(a_u, 15), o, o)
    s0_o5 = lut6_vec(INIT_S0, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), bit(a_u, 15), o, z)
    PP0.extend([s0_o5, s0_o5, s0_o5, s0_o6])

    def build_r8(idx_set, lo_b, off):
        x4 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, o)
        x3 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, z)
        PP = []
        for i in range(17):
            use_exact = (idx_set in fix_r8_row_exact) or not ((i < F_r8 - off) and (F_r8 > off))
            if use_exact:
                s1 = lut6_vec(INIT_ACC0, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1))
                PP.append(lut6_vec(INIT_ACC1, sbit(tri_a_val, i), s1, sbit(mult_a_s, i), x3, x4, bit(b_u, lo_b + 2)))
            else:
                PP.append(lut6_vec(INIT_APP, bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1), sbit(tri_a_val, i)))
        s17 = lut6_vec(INIT_S1, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), bit(a_u, 15), o)
        PP.append(s17)
        PP.extend([o, o] if idx_set < 4 else [o])
        return PP

    PP1 = build_r8(1, 4, 4)
    PP2 = build_r8(2, 7, 7)
    PP3 = build_r8(3, 10, 10)
    PP4 = build_r8(4, 13, 13)

    # Step 1
    prop0, gen0 = {}, {}
    for i in range(4, 8):
        if i >= F_s1:
            i0 = z if i == 4 else PP1[i - 5]; i1 = z if i == 4 else PP0[i - 1]; i2 = PP2[0] if i == 7 else z
            prop0[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP1[i - 4], PP0[i], o)
            gen0[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP1[i - 4], PP0[i], z)
        else:
            i1 = z if i == 4 else PP1[i - 5]; i2 = z if i == 4 else PP0[i - 1]; i3 = PP2[0] if i == 7 else z
            prop0[i] = lut6_vec(INIT_PROP_STAR, z, i1, i2, i3, PP1[i - 4], PP0[i])
            gen0[i] = z if i == 4 else PP0[i - 1]
    for i in range(8, 22):
        if i >= F_s1:
            prop0[i] = lut6_vec(INIT_PROP_EX, PP2[i - 8], PP1[i - 5], PP0[i - 1], PP2[i - 7], PP1[i - 4], PP0[i])
            gen0[i] = lut6_vec(INIT_GEN_EX, PP2[i - 8], PP1[i - 5], PP0[i - 1], PP2[i - 7], PP1[i - 4], PP0[i])
        else:
            prop0[i] = lut6_vec(INIT_PROP_STAR, PP2[i - 8], PP1[i - 5], PP0[i - 1], PP2[i - 7], PP1[i - 4], PP0[i])
            gen0[i] = PP0[i - 1]
    prop0[22] = lut6_vec(INIT_TYPEB_HI, PP2[14], PP1[17], PP0[21], PP2[15], o, o)
    gen0[22] = lut6_vec(INIT_TYPEB_HI, PP2[14], PP1[17], PP0[21], PP2[15], o, z)
    prop0[23] = lut6_vec(INIT_TYPEB_HI, PP2[15], o, z, PP2[16], o, o)
    gen0[23] = lut6_vec(INIT_TYPEB_HI, PP2[15], o, z, PP2[16], o, z)
    prop0[24] = lut6_vec(INIT_TYPEB_HI, PP2[16], o, z, PP2[17], z, o)
    gen0[24] = lut6_vec(INIT_TYPEB_HI, PP2[16], o, z, PP2[17], z, z)
    prop0[25] = o; gen0[25] = z; prop0[26] = o; gen0[26] = z

    S = {}
    c = z
    for base in range(4, 28, 4):
        c, outs = carry4_vec(gen0[base], gen0[base+1], gen0[base+2], gen0[base+3] if base+3 <= 26 else z,
                             prop0[base], prop0[base+1], prop0[base+2], prop0[base+3] if base+3 <= 26 else z, c)
        for k in range(4): S[base + k] = outs[k]

    # Step 2
    prop1, gen1 = {}, {}
    for i in range(10, 14):
        if i >= F_s2:
            i0 = z if i == 10 else PP3[i - 11]; i1 = z if i == 10 else S[i - 1]; i2 = PP4[0] if i == 13 else z
            prop1[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP3[i - 10], S[i], o)
            gen1[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP3[i - 10], S[i], z)
        else:
            i1 = z if i == 10 else PP3[i - 11]; i2 = z if i == 10 else S[i - 1]; i3 = PP4[0] if i == 13 else z
            prop1[i] = lut6_vec(INIT_PROP_STAR, z, i1, i2, i3, PP3[i - 10], S[i])
            gen1[i] = z if i == 10 else S[i - 1]
    for i in range(14, 28):
        if i >= F_s2:
            prop1[i] = lut6_vec(INIT_PROP_EX, PP4[i - 14], PP3[i - 11], S[i - 1], PP4[i - 13], PP3[i - 10], S[i])
            gen1[i] = lut6_vec(INIT_GEN_EX, PP4[i - 14], PP3[i - 11], S[i - 1], PP4[i - 13], PP3[i - 10], S[i])
        else:
            prop1[i] = lut6_vec(INIT_PROP_STAR, PP4[i - 14], PP3[i - 11], S[i - 1], PP4[i - 13], PP3[i - 10], S[i])
            gen1[i] = S[i - 1]
    prop1[28] = lut6_vec(INIT_TYPEB_HI, PP4[14], PP3[17], S[27], PP4[15], PP3[18], o)
    gen1[28] = lut6_vec(INIT_TYPEB_HI, PP4[14], PP3[17], S[27], PP4[15], PP3[18], z)
    prop1[29] = lut6_vec(INIT_TYPEB_HI, PP4[15], PP3[18], z, PP4[16], PP3[19], o)
    gen1[29] = lut6_vec(INIT_TYPEB_HI, PP4[15], PP3[18], z, PP4[16], PP3[19], z)
    prop1[30] = lut6_vec(INIT_TYPEB_HI, PP4[16], PP3[19], z, PP4[17], z, o)
    gen1[30] = lut6_vec(INIT_TYPEB_HI, PP4[16], PP3[19], z, PP4[17], z, z)
    prop1[31] = o; gen1[31] = z

    P = {}
    for k in range(4): P[k] = PP0[k]
    for k in range(4, 10): P[k] = S[k]
    c = z
    for base in range(10, 34, 4):
        c, outs = carry4_vec(gen1[base], gen1[base+1], gen1[base+2] if base+2 <= 31 else z, gen1[base+3] if base+3 <= 31 else z,
                             prop1[base], prop1[base+1], prop1[base+2] if base+2 <= 31 else z, prop1[base+3] if base+3 <= 31 else z, c)
        for k in range(4):
            if base + k < 32: P[base + k] = outs[k]

    p_u = np.zeros(N, dtype=np.int64)
    for k in range(32): p_u += (P[k] << k)
    err = signed_arr(p_u, 32) - exact_p

    # Exact delta LUT6 count relative to V1_F_base (App_radix8: 1->2 LUTs, Type-A*: 1->2 LUTs)
    # Note: approximate_bit < 22 for Step 1, < 28 for Step 2
    def r8_luts(fr): return sum(max(0, 17 - max(0, min(17, fr - off))) for off in (4, 7, 10, 13))
    d_r8 = r8_luts(F_r8) - r8_luts(F_base)
    d_s1 = max(0, min(22, F_base) - max(8, min(22, F_s1)))
    d_s2 = max(0, min(28, F_base) - max(14, min(28, F_s2)))
    return {
        'dLUT_vs_Fbase': d_r8 + d_s1 + d_s2,
        'MED': float(np.mean(np.abs(err))),
        'NMED_2_31': float(np.mean(np.abs(err)) / (2 ** 31)),
        'bias': float(np.mean(err)),
        'MRED_pct': float(np.mean(np.abs(err[nz]) / np.abs(exact_p[nz])) * 100.0),
        'PRED_le_2pct': float(np.mean(np.abs(err[nz]) / np.abs(exact_p[nz]) <= 0.02) * 100.0),
        'max_abs': int(np.max(np.abs(err))),
        'exact_pct': float(np.mean(err == 0) * 100.0),
    }

# Also compute absolute LUT6 cost relative to V1_F20 (0 = V1_F20, V1_F18 = +20, V1_F16 = +40, V1_F14 = +60? Wait: check!)
def abs_extra_luts_vs_F20(fr8, fs1, fs2):
    def r8_exact(fr): return sum(max(0, 17 - max(0, min(17, fr - off))) for off in (4, 7, 10, 13))
    d_r8 = r8_exact(fr8) - r8_exact(20)
    d_s1 = (20 - max(8, min(22, fs1)))
    d_s2 = (20 - max(14, min(28, fs2)))
    return d_r8 + d_s1 + d_s2

# Compare V1 F14, F16, F18, F20 AND decoupled+selective PPA configs!
configs = [
    ('V1_F14', 14, 14, 14),
    ('V1_F16', 16, 16, 16),
    ('V1_F18', 18, 18, 18),
    ('V1_F20', 20, 20, 20),
    # Notice: Can we PUSH F_s1 / F_s2 HIGHER while lowering F_r8?! (BIG LUT SAVER!!)
    # Wait: F_r8=16, F_s1=20, F_s2=20 vs V1_F18!
    ('V2_Fr8=16_Fs1=20_Fs2=20', 16, 20, 20),
    ('V2_Fr8=17_Fs1=20_Fs2=20', 17, 20, 20),
    ('V2_Fr8=18_Fs1=20_Fs2=20', 18, 20, 20),
    ('V2_Fr8=16_Fs1=18_Fs2=18', 16, 18, 18),
    ('V2_Fr8=16_Fs1=17_Fs2=17', 16, 17, 17),
    ('V2_Fr8=15_Fs1=20_Fs2=20', 15, 20, 20),
    ('V2_Fr8=15_Fs1=18_Fs2=18', 15, 18, 18),
    ('V2_Fr8=14_Fs1=18_Fs2=18', 14, 18, 18),
    ('V2_Fr8=14_Fs1=17_Fs2=17', 14, 17, 17),
    ('V2_Fr8=14_Fs1=20_Fs2=20', 14, 20, 20),
    # Ultra-low-LUT: Push F_ppa = 22 (Step 1 max) or 21 while lowering F_r8!
    ('V2_Fr8=17_Fs1=22_Fs2=22', 17, 22, 22),
    ('V2_Fr8=16_Fs1=22_Fs2=22', 16, 22, 22),
    ('V2_Fr8=15_Fs1=22_Fs2=22', 15, 22, 22),
    ('V2_Fr8=18_Fs1=19_Fs2=19', 18, 19, 19),
    ('V2_Fr8=17_Fs1=18_Fs2=18', 17, 18, 18),
    ('V2_Fr8=16_Fs1=19_Fs2=19', 16, 19, 19),
    ('V2_Fr8=15_Fs1=17_Fs2=17', 15, 17, 17),
    ('V2_Fr8=14_Fs1=16_Fs2=16', 14, 16, 16),
    ('V2_Fr8=13_Fs1=16_Fs2=16', 13, 16, 16),
    # Asymmetric Step 1 vs Step 2!
    ('V2_Fr8=16_Fs1=20_Fs2=18', 16, 20, 18),
    ('V2_Fr8=16_Fs1=18_Fs2=20', 16, 18, 20),
    ('V2_Fr8=14_Fs1=20_Fs2=18', 14, 20, 18),
    ('V2_Fr8=14_Fs1=18_Fs2=20', 14, 18, 20),
    ('V2_Fr8=16_Fs1=20_Fs2=17', 16, 20, 17),
    ('V2_Fr8=16_Fs1=17_Fs2=20', 16, 17, 20),
    ('V2_Fr8=15_Fs1=19_Fs2=17', 15, 19, 17),
    ('V2_Fr8=15_Fs1=17_Fs2=19', 15, 17, 19),
]

rows = []
print(f"{'config':26s} | {'dLUT20':>6s} | {'MED':>10s} | {'NMED':>9s} | {'bias':>10s} | {'MRED%':>7s} | {'PRED<=2%':>8s} | {'max_abs':>10s} | {'exact%':>6s}")
for name, fr8, fs1, fs2 in configs:
    r = eval_combo(fr8, fs1, fs2, 20)
    dl = abs_extra_luts_vs_F20(fr8, fs1, fs2)
    r['name'] = name; r['F_r8'] = fr8; r['F_s1'] = fs1; r['F_s2'] = fs2; r['dLUT_vs_F20'] = dl
    rows.append(r)
    print(f"{name:26s} | {dl:+6d} | {r['MED']:10.1f} | {r['NMED_2_31']:.3e} | {r['bias']:+10.1f} | {r['MRED_pct']:7.4f} | {r['PRED_le_2pct']:8.3f} | {r['max_abs']:10d} | {r['exact_pct']:6.3f}")

out_csv = ROOT / 'v2' / 'accuracy_optimization' / 'pareto_Fr8_Fs1_Fs2_train.csv'
with out_csv.open('w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=['name', 'F_r8', 'F_s1', 'F_s2', 'dLUT_vs_F20', 'dLUT_vs_Fbase', 'MED', 'NMED_2_31', 'bias', 'MRED_pct', 'PRED_le_2pct', 'max_abs', 'exact_pct'])
    wr.writeheader()
    wr.writerows(rows)
print(f"Wrote {out_csv}")
