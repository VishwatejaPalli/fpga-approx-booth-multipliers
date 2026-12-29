#!/usr/bin/env python3
"""Explore Track B accuracy ideas on v2_train_16bit_100k and estimate exact LUT6 cost."""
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

def eval_variant(F_r8, F_ppa, r8_mode='orig', fix_zero_tail_bits=0, add_neg_r8=False, add_r16_b0=False,
                 msb_const_bias_fix=False, r8_lsb_drop_tri=0):
    """
    r8_mode:
      'orig'        : original INIT_APP (000->0, 111->0)
      'flip_000_1A' : 000->+1A, 111->0 (0-LUT bias cancellation)
      'flip_both'   : 000->+1A, 111->-1A
      'zero_fix_k'  : exact Acc_Radix8 ONLY when b[+2:0] in {000,111} for top `fix_zero_tail_bits` bits (or all)
    Note: fix_zero_tail_bits=k restores exact (0001->+1A, 1110->-1A) on top k bits of App_radix8 region.
    Wait: for exact_zero_patch, cost is 1 LUT6 per bit patched (or 1 mux LUT6 shared? No, 1 extra LUT6 per patched bit + 1 shared decode LUT6 per row).
    Also if we drop tri_a in App_radix8 for low bits? Doesn't hurt 000/111, tests r8_lsb_drop_tri.
    """
    # Build PP0 (radix-16)
    if add_r16_b0:
        # Exact radix-16 digit = -8*b3 + 4*b2 + 2*b1 + b0
        d0 = -8 * bit(b_u, 3) + 4 * bit(b_u, 2) + 2 * bit(b_u, 1) + bit(b_u, 0)
        pp0_ex = d0 * a_s - (d0 < 0).astype(np.int64)
        PP0 = [(pp0_ex >> k) & 1 for k in range(22)]
    else:
        PP0 = [lut6_vec(INIT_APP, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), z, z, z)]
        for i in range(1, 18):
            PP0.append(lut6_vec(INIT_APP, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), sbit(mult_a_s, i + 1), sbit(mult_a_s, i), sbit(tri_a_val, i - 1)))
        s0_o6 = lut6_vec(INIT_S0, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), bit(a_u, 15), o, o)
        s0_o5 = lut6_vec(INIT_S0, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), bit(a_u, 15), o, z)
        PP0.extend([s0_o5, s0_o5, s0_o5, s0_o6])

    # Custom INIT_APP variants (zero LUT overhead!)
    # In INIT_APP, c3 = b2b1b0:
    # c3=0 (000): orig=0; flip_000_1A=+1A (I3)
    # c3=7 (111): orig=0; flip_both=-1A (~I3)
    def build_init(mode):
        val = INIT_APP
        if mode in ('flip_000_1A', 'flip_both'):
            for i3 in (0, 1):
                for i4 in (0, 1):
                    for i5 in (0, 1):
                        idx = 0 | (i3 << 3) | (i4 << 4) | (i5 << 5)
                        val = (val & ~(1 << idx)) | (i3 << idx)
        if mode == 'flip_both':
            for i3 in (0, 1):
                for i4 in (0, 1):
                    for i5 in (0, 1):
                        idx = 7 | (i3 << 3) | (i4 << 4) | (i5 << 5)
                        val = (val & ~(1 << idx)) | ((1 - i3) << idx)
        if mode == 'round_half_up_pos':
            # test alternative mapping: 000->0, 001->+2A, 010->+3A, 011->+3A, 100->-3A, 101->-2A, 110->-2A, 111->0
            pass
        return val

    init_app_use = build_init(r8_mode)
    extra_luts_r8 = 0
    extra_luts_ppa = 0

    def build_r8(idx_set, lo_b, off):
        nonlocal extra_luts_r8
        x4 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, o)
        x3 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, z)
        is_0001 = (bit(b_u, lo_b + 2) == 0) & (bit(b_u, lo_b + 1) == 0) & (bit(b_u, lo_b) == 0) & (bit(b_u, lo_b - 1) == 1)
        is_1110 = (bit(b_u, lo_b + 2) == 1) & (bit(b_u, lo_b + 1) == 1) & (bit(b_u, lo_b) == 1) & (bit(b_u, lo_b - 1) == 0)
        n_app = max(0, min(17, F_r8 - off))
        PP = []
        for i in range(17):
            use_exact = not ((i < F_r8 - off) and (F_r8 > off))
            if use_exact:
                s1 = lut6_vec(INIT_ACC0, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1))
                PP.append(lut6_vec(INIT_ACC1, sbit(tri_a_val, i), s1, sbit(mult_a_s, i), x3, x4, bit(b_u, lo_b + 2)))
            else:
                if r8_mode == 'zero_fix_k' and (i >= n_app - fix_zero_tail_bits or fix_zero_tail_bits < 0):
                    # 1 LUT6 per bit or 1 shared flag? Keep exact when 0001/1110
                    # Actually, if we put a 1-LUT6 patch: pp = is_0001 ? a[i] : (is_1110 ? ~a[i] : pp_app)
                    pp_app = lut6_vec(INIT_APP, bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1), sbit(tri_a_val, i))
                    a_i = sbit(mult_a_s, i + 2)
                    pp_v = np.where(is_0001, a_i, np.where(is_1110, 1 - a_i, pp_app))
                    PP.append(pp_v)
                    extra_luts_r8 += 1
                else:
                    PP.append(lut6_vec(init_app_use, bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1), sbit(tri_a_val, i)))
        # Wait: if r8_mode == 'zero_fix_k', note 1 LUT6_2 generates (is_0001, is_1110) once per row (actually LUT6_2 can't do 4 inputs? It CAN do 4 inputs!).
        if r8_mode == 'zero_fix_k' and n_app > 0:
            extra_luts_r8 += 1
        s17 = lut6_vec(INIT_S1, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), bit(a_u, 15), o)
        PP.append(s17)
        if idx_set < 4:
            PP.extend([o, o])
        else:
            PP.append(o)
        return PP

    PP1 = build_r8(1, 4, 4)
    PP2 = build_r8(2, 7, 7)
    PP3 = build_r8(3, 10, 10)
    PP4 = build_r8(4, 13, 13)

    # Carry chain Step 1
    prop0, gen0 = {}, {}
    for i in range(4, 8):
        if i >= F_ppa:
            i0 = z if i == 4 else PP1[i - 5]
            i1 = z if i == 4 else PP0[i - 1]
            i2 = PP2[0] if i == 7 else z
            prop0[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP1[i - 4], PP0[i], o)
            gen0[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP1[i - 4], PP0[i], z)
        else:
            i1 = z if i == 4 else PP1[i - 5]
            i2 = z if i == 4 else PP0[i - 1]
            i3 = PP2[0] if i == 7 else z
            prop0[i] = lut6_vec(INIT_PROP_STAR, z, i1, i2, i3, PP1[i - 4], PP0[i])
            gen0[i] = z if i == 4 else PP0[i - 1]
    for i in range(8, 22):
        if i >= F_ppa:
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
    prop0[25] = o; gen0[25] = z
    prop0[26] = o; gen0[26] = z

    S = {}
    c = z
    for base in range(4, 28, 4):
        c, outs = carry4_vec(gen0[base], gen0[base+1], gen0[base+2], gen0[base+3] if base+3 <= 26 else z,
                             prop0[base], prop0[base+1], prop0[base+2], prop0[base+3] if base+3 <= 26 else z, c)
        for k in range(4):
            S[base + k] = outs[k]

    prop1, gen1 = {}, {}
    for i in range(10, 14):
        if i >= F_ppa:
            i0 = z if i == 10 else PP3[i - 11]
            i1 = z if i == 10 else S[i - 1]
            i2 = PP4[0] if i == 13 else z
            prop1[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP3[i - 10], S[i], o)
            gen1[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP3[i - 10], S[i], z)
        else:
            i1 = z if i == 10 else PP3[i - 11]
            i2 = z if i == 10 else S[i - 1]
            i3 = PP4[0] if i == 13 else z
            prop1[i] = lut6_vec(INIT_PROP_STAR, z, i1, i2, i3, PP3[i - 10], S[i])
            gen1[i] = z if i == 10 else S[i - 1]
    for i in range(14, 28):
        if i >= F_ppa:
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
            if base + k < 32:
                P[base + k] = outs[k]

    p_u = np.zeros(N, dtype=np.int64)
    for k in range(32):
        p_u += (P[k] << k)
    p_s = signed_arr(p_u, 32)
    err = p_s - exact_p

    # Exact delta LUT6 count relative to F_r8=F_ppa baseline
    delta_r8_exact = sum(max(0, min(17, F_ppa - off)) - max(0, min(17, F_r8 - off)) for off in (4, 7, 10, 13))
    dluts = delta_r8_exact + extra_luts_r8 + extra_luts_ppa
    return {
        'MED': float(np.mean(np.abs(err))),
        'NMED_2_31': float(np.mean(np.abs(err)) / (2 ** 31)),
        'bias': float(np.mean(err)),
        'MRED_pct': float(np.mean(np.abs(err[nz]) / np.abs(exact_p[nz])) * 100.0),
        'PRED_le_2pct': float(np.mean(np.abs(err[nz]) / np.abs(exact_p[nz]) <= 0.02) * 100.0),
        'max_abs': int(np.max(np.abs(err))),
        'exact_pct': float(np.mean(err == 0) * 100.0),
        'est_dLUT': dluts,
    }

rows = []
print(f"{'config':32s} | {'dLUT':>4s} | {'MED':>10s} | {'bias':>10s} | {'MRED%':>7s} | {'PRED<=2%':>8s} | {'max_abs':>10s} | {'exact%':>6s}")
for F in (16, 18, 20):
    cfgs = [
        (f'V1_F{F}', F, F, 'orig', 0),
        (f'F{F}_0LUT_flip000_1A', F, F, 'flip_000_1A', 0),
        (f'F{F}_0LUT_flip_both', F, F, 'flip_both', 0),
        (f'F{F}_decouple_Fr8={F-1}', F-1, F, 'orig', 0),
        (f'F{F}_decouple_Fr8={F-2}', F-2, F, 'orig', 0),
        (f'F{F}_decouple_Fr8={F-3}', F-3, F, 'orig', 0),
        (f'F{F}_decouple_Fr8={F-4}', F-4, F, 'orig', 0),
        (f'F{F}_zeroFix_top1', F, F, 'zero_fix_k', 1),
        (f'F{F}_zeroFix_top2', F, F, 'zero_fix_k', 2),
        (f'F{F}_zeroFix_top3', F, F, 'zero_fix_k', 3),
        (f'F{F}_zeroFix_top4', F, F, 'zero_fix_k', 4),
    ]
    if F == 20:
        cfgs.append(('F20_Fr8=18_flip000', 18, 20, 'flip_000_1A', 0))
        cfgs.append(('F20_Fr8=17_flip000', 17, 20, 'flip_000_1A', 0))
        cfgs.append(('F20_Fr8=16_flip000', 16, 20, 'flip_000_1A', 0))
    for name, fr8, fppa, mode, k in cfgs:
        r = eval_variant(fr8, fppa, mode, k)
        r['name'] = name; r['F_ppa'] = fppa; r['F_r8'] = fr8; r['mode'] = mode
        rows.append(r)
        print(f"{name:32s} | {r['est_dLUT']:+4d} | {r['MED']:10.1f} | {r['bias']:+10.1f} | {r['MRED_pct']:7.4f} | {r['PRED_le_2pct']:8.3f} | {r['max_abs']:10d} | {r['exact_pct']:6.3f}")
    print("-" * 105)

out_csv = ROOT / 'v2' / 'accuracy_optimization' / 'decoupled_r8_exploration_train.csv'
with out_csv.open('w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=['name', 'F_ppa', 'F_r8', 'mode', 'est_dLUT', 'MED', 'NMED_2_31', 'bias', 'MRED_pct', 'PRED_le_2pct', 'max_abs', 'exact_pct'])
    wr.writeheader()
    wr.writerows(rows)
print(f"Wrote {out_csv}")
