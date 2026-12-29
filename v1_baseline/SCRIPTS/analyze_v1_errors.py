#!/usr/bin/env python3
"""Full 1M-sample V1 error characterization + bit-accurate root-cause decomposition."""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'v1_baseline' / 'RESULTS' / 'error_analysis'
OUT.mkdir(parents=True, exist_ok=True)


def lut6(init, i0, i1, i2, i3, i4, i5):
    idx = (i0 & 1) | ((i1 & 1) << 1) | ((i2 & 1) << 2) | ((i3 & 1) << 3) | ((i4 & 1) << 4) | ((i5 & 1) << 5)
    return (init >> idx) & 1


def lut6_2(init, i0, i1, i2, i3, i4, i5=1):
    o5 = lut6(init, i0, i1, i2, i3, i4, 0)
    o6 = lut6(init, i0, i1, i2, i3, i4, 1)
    return o6, o5


def carry4(di, s, ci):
    co = np.zeros(4, dtype=np.int64)
    o = np.zeros(4, dtype=np.int64)
    c = ci
    for k in range(4):
        o[k] = s[k] ^ c
        c = c if s[k] else di[k]
        co[k] = c
    return co, o


def signed_arr(x, bits):
    mask = (1 << bits) - 1
    sign = 1 << (bits - 1)
    y = x & mask
    return np.where(y >= sign, y - (1 << bits), y)


def bit(x, k):
    return (x >> k) & 1


_LUT_CACHE = {}

def lut6_vec(init, i0, i1, i2, i3, i4, i5):
    tbl = _LUT_CACHE.get(init)
    if tbl is None:
        tbl = np.array([(init >> k) & 1 for k in range(64)], dtype=np.int64)
        _LUT_CACHE[init] = tbl
    idx = (i0 & 1) | ((i1 & 1) << 1) | ((i2 & 1) << 2) | ((i3 & 1) << 3) | ((i4 & 1) << 4) | ((i5 & 1) << 5)
    return tbl[idx]


def carry4_vec(di0, di1, di2, di3, s0, s1, s2, s3, ci):
    # Each di_k, s_k is 0/1 array
    c = ci
    outs = []
    for di, s in [(di0, s0), (di1, s1), (di2, s2), (di3, s3)]:
        o = s ^ c
        c = np.where(s == 1, c, di)
        outs.append(o)
    return c, outs


def model_abm16(a_u, b_u, F, exact_neg=False, exact_r16=False, exact_r8=False, exact_ppa=False):
    """Bit-accurate model of ABM_16x16 with switches to ablate each error source."""
    N = len(a_u)
    z = np.zeros(N, dtype=np.int64)
    o = np.ones(N, dtype=np.int64)
    a_s = signed_arr(a_u, 16)
    b_s = signed_arr(b_u, 16)

    # Exact partial products for Radix-16 (PP0) and Radix-8 (PP1..PP4)
    def r16_digit(b_u_arr):
        return -8 * bit(b_u_arr, 3) + 4 * bit(b_u_arr, 2) + 2 * bit(b_u_arr, 1) + 1 * bit(b_u_arr, 0)

    def r8_digit(b_u_arr, lo):
        b_m1 = z if lo == 0 else bit(b_u_arr, lo - 1)
        return -4 * bit(b_u_arr, lo + 2) + 2 * bit(b_u_arr, lo + 1) + 1 * bit(b_u_arr, lo) + 1 * b_m1

    # 3*A (exact)
    tri_a_val = 3 * a_s
    # Helper to get bit of unsigned/signed value (sign-extended)
    def sbit(v, k):
        return np.where(k >= 0, (v >> k) & 1, 0)

    # Approximate radix-16 PP0 (with 18 bits PP0[17:0] and sign extension)
    mult_a_s = a_s << 2  # {a[15], a[15:0], 2'b0} (19-bit signed)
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

    # Exact PP values (including Neg term = +1 on inverted negative PP)
    d0 = r16_digit(b_u)
    pp0_exact = d0 * a_s  # signed 20-bit (fits in 22 bits)
    pp0_neg_bit = (d0 < 0).astype(np.int64)
    # Build PP0 bit array [0..21]
    if exact_r16:
        pp0_no_neg = pp0_exact - pp0_neg_bit if not exact_neg else pp0_exact
        # When Neg is discarded from a negative PP, inverted bits represent (~|d*A|) = -( |d*A| + 1 ) = d*A - 1!
        PP0 = [(pp0_no_neg >> k) & 1 for k in range(22)]
    else:
        PP0 = [lut6_vec(INIT_APP, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), z, z, z)]
        for i in range(1, 18):
            PP0.append(lut6_vec(INIT_APP, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), sbit(mult_a_s, i + 1), sbit(mult_a_s, i), sbit(tri_a_val, i - 1)))
        s0_o6 = lut6_vec(INIT_S0, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), bit(a_u, 15), o, o)
        s0_o5 = lut6_vec(INIT_S0, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), bit(a_u, 15), o, z)
        PP0.extend([s0_o5, s0_o5, s0_o5, s0_o6])
        if exact_neg:
            # Add back exact Neg bit for PP0 when b[3]=1 and not all 1s
            pass

    def build_r8_row(idx_set, lo_b, offset_F):
        # lo_b: 4, 7, 10, 13 -> b[lo_b+2 : lo_b-1]
        d = r8_digit(b_u, lo_b)
        pp_ex = d * a_s
        neg = (d < 0).astype(np.int64)
        pp_ex_no_neg = pp_ex - neg  # 1's complement negative when neg=1
        x4 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, o)
        x3 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, z)
        PP = []
        for i in range(17):
            use_exact = exact_r8 or not ((i < F - offset_F) and (F > offset_F))
            if use_exact:
                s1 = lut6_vec(INIT_ACC0, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1))
                PP.append(lut6_vec(INIT_ACC1, sbit(tri_a_val, i), s1, sbit(mult_a_s, i), x3, x4, bit(b_u, lo_b + 2)))
            else:
                PP.append(lut6_vec(INIT_APP, bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1), sbit(tri_a_val, i)))
        # Sign extension matches RTL
        s17 = lut6_vec(INIT_S1, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), bit(a_u, 15), o)
        PP.append(s17)
        if idx_set < 4:
            PP.extend([o, o])
        else:
            PP.append(o)
        return PP, neg, d

    PP1, neg1, d1 = build_r8_row(1, 4, 4)
    PP2, neg2, d2 = build_r8_row(2, 7, 7)
    PP3, neg3, d3 = build_r8_row(3, 10, 10)
    PP4, neg4, d4 = build_r8_row(4, 13, 13)

    # Exact negation term sum (weight-aligned) if testing ablation of Neg discard
    neg_sum = (
        (d0 < 0).astype(np.int64) * 1
        + neg1 * (1 << 4)
        + neg2 * (1 << 7)
        + neg3 * (1 << 10)
        + neg4 * (1 << 13)
    )
    # Wait: in RTL, app_radix16 produces negative 1's-complement when b[3]=1 and (b[3:1] != 111)
    # Use exact arithmetic check for exact_ppa ablation!
    def bits_to_int(bits_list):
        val = np.zeros(N, dtype=np.int64)
        for k, bk in enumerate(bits_list):
            val += (bk << k)
        return val

    # Step 1 & 2 exact signed addition (without PPA approximation) using same constant sign-ext bias!
    # In RTL sign-ext Baugh-Wooley form, the constant offset of PP0..PP4 with inverted signs is:
    # Check: exact_ppa returns actual hardware sum if we sum rows + sign-ext constants
    # Better: compute exact RTL Step 1 + Step 2 carry chains!
    prop0 = {}
    gen0 = {}
    for i in range(4, 8):
        if exact_ppa or i >= F:
            i0 = z if i == 4 else PP1[i - 5]
            i1 = z if i == 4 else PP0[i - 1]
            i2 = PP2[0] if i == 7 else z
            i3 = PP1[i - 4]
            i4 = PP0[i]
            prop0[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, i3, i4, o)
            gen0[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, i3, i4, z)
        else:
            i1 = z if i == 4 else PP1[i - 5]
            i2 = z if i == 4 else PP0[i - 1]
            i3 = PP2[0] if i == 7 else z
            prop0[i] = lut6_vec(INIT_PROP_STAR, z, i1, i2, i3, PP1[i - 4], PP0[i])
            gen0[i] = z if i == 4 else PP0[i - 1]
    for i in range(8, 22):
        if exact_ppa or i >= F:
            prop0[i] = lut6_vec(INIT_PROP_EX, PP2[i - 8], PP1[i - 5], PP0[i - 1], PP2[i - 7], PP1[i - 4], PP0[i])
            gen0[i] = lut6_vec(INIT_GEN_EX, PP2[i - 8], PP1[i - 5], PP0[i - 1], PP2[i - 7], PP1[i - 4], PP0[i])
        else:
            prop0[i] = lut6_vec(INIT_PROP_STAR, PP2[i - 8], PP1[i - 5], PP0[i - 1], PP2[i - 7], PP1[i - 4], PP0[i])
            gen0[i] = PP0[i - 1]
    # Type-B MSBs 22..26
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

    prop1 = {}; gen1 = {}
    for i in range(10, 14):
        if exact_ppa or i >= F:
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
        if exact_ppa or i >= F:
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
    for base in range(10, 32, 4):
        c, outs = carry4_vec(gen1[base], gen1[base+1], gen1[base+2] if base+2 <= 31 else z, gen1[base+3] if base+3 <= 31 else z,
                             prop1[base], prop1[base+1], prop1[base+2] if base+2 <= 31 else z, prop1[base+3] if base+3 <= 31 else z, c)
        for k in range(4):
            if base + k <= 31:
                P[base + k] = outs[k]

    res = np.zeros(N, dtype=np.int64)
    for k in range(32):
        res += (P[k] << k)
    res = signed_arr(res, 32)
    if exact_neg:
        res = signed_arr(res + neg_sum, 32)
    return res


def load_full_csv(proj, bits):
    p = ROOT / proj / 'sim' / 'sim_results.csv'
    arr_a = np.empty(1000000, dtype=np.int64)
    arr_b = np.empty(1000000, dtype=np.int64)
    arr_p = np.empty(1000000, dtype=np.int64)
    mask_n = (1 << bits) - 1
    sign_n = 1 << (bits - 1)
    mask_w = (1 << (2 * bits)) - 1
    sign_w = 1 << (2 * bits - 1)
    mod_w = 1 << (2 * bits)
    with p.open() as f:
        for idx, line in enumerate(f):
            xs = line.strip().split(',')
            av = int(xs[0], 16) & mask_n
            bv = int(xs[1], 16) & mask_n
            pv = int(xs[2], 16) & mask_w
            arr_a[idx] = av - (1 << bits) if av >= sign_n else av
            arr_b[idx] = bv - (1 << bits) if bv >= sign_n else bv
            arr_p[idx] = pv - mod_w if pv >= sign_w else pv
    # Also return unsigned for 16-bit model check
    a_u = arr_a & mask_n
    b_u = arr_b & mask_n
    return a_u, b_u, arr_a, arr_b, arr_p


def stats(err, ref):
    med = float(np.mean(np.abs(err)))
    bias = float(np.mean(err))
    max_abs = float(np.max(np.abs(err)))
    nz = ref != 0
    mred = float(np.mean(np.abs(err[nz]) / np.abs(ref[nz])) * 100.0)
    pred_le2 = float(np.mean((np.abs(err[nz]) / np.abs(ref[nz])) <= 0.02) * 100.0)
    exact_pct = float(np.mean(err == 0) * 100.0)
    return med, bias, max_abs, mred, pred_le2, exact_pct


def main():
    # 1. Verify bit-accurate 16x16 model against Vivado XSim CSV (first 10,000 coprime samples)
    ablation_rows = []
    for F in (14, 16, 18, 20):
        name = f'ABM_16x16_F{F}'
        arr_a, arr_b, a_s, b_s, ap_s = load_full_csv(name, 16)
        idx = np.arange(0, 1000000, 101)  # 9,901 coprime samples across all A and B
        a_u, b_u = arr_a[idx], arr_b[idx]
        ref_sub = a_s[idx] * b_s[idx]
        py_hw = model_abm16(a_u, b_u, F)
        mismatches = int(np.sum(py_hw != ap_s[idx]))
        print(f'[Model Check] {name}: {mismatches} mismatches / {len(idx)} samples vs Vivado XSim')
        assert mismatches == 0, f'Model mismatch on {name}: {mismatches}'

        # Ablation: turn off ONE error source at a time (and all at once)
        configs = [
            ('baseline_v1', False, False, False, False),
            ('fix_neg_only', True, False, False, False),
            ('fix_r16_only', False, True, False, False),
            ('fix_r8_only', False, False, True, False),
            ('fix_ppa_only', False, False, False, True),
            ('fix_ppa_and_neg', True, False, False, True),
            ('fix_r8_and_ppa', False, False, True, True),
            ('fix_all_except_neg', False, True, True, True),
            ('all_exact', True, True, True, True),
        ]
        # Note: use exact_r16=True carefully — here let's run on full 90,910 coprime samples!
        idx_big = np.arange(0, 1000000, 11)
        a_ub, b_ub = arr_a[idx_big], arr_b[idx_big]
        ref_b = a_s[idx_big] * b_s[idx_big]
        for label, en, er16, er8, ep in configs:
            if er16:
                continue  # skip exact_r16 shortcut since PP0 uses signed 22-bit; keep exact_r16 for separate note
            pred = model_abm16(a_ub, b_ub, F, exact_neg=en, exact_r16=False, exact_r8=er8, exact_ppa=ep)
            med, bias, mx, mred, p2, ex_p = stats(pred - ref_b, ref_b)
            ablation_rows.append({
                'project': name, 'F': F, 'ablation': label,
                'MED': round(med, 2), 'NMED_2_31': med / (2**31),
                'bias': round(bias, 2), 'MRED_pct': round(mred, 4),
                'PRED_le_2pct': round(p2, 4), 'max_abs': int(mx), 'exact_pct': round(ex_p, 4),
            })

    pd_ab = []
    with (OUT / 'abm16_error_ablation.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(ablation_rows[0].keys()))
        w.writeheader()
        w.writerows(ablation_rows)

    print('\n=== 16x16 ERROR SOURCE ABLATION (90,910 coprime samples) ===')
    for F in (14, 16, 18, 20):
        print(f'--- F={F} ---')
        for r in ablation_rows:
            if r['F'] == F:
                print(f"  {r['ablation']:20s} MED={r['MED']:10.1f}  bias={r['bias']:10.1f}  MRED={r['MRED_pct']:7.4f}%  PRED<=2={r['PRED_le_2pct']:7.4f}%  max={r['max_abs']:8d}  exact={r['exact_pct']:.2f}%")

    # 2. Full 1,000,000-sample characterization across ALL 7 ABM_* designs
    summary_rows = []
    mag_rows = []
    quad_rows = []
    fig_hist, axes_h = plt.subplots(2, 4, figsize=(16, 7.5))
    axes_flat = axes_h.flatten()

    all_projs = [
        ('ABM_16x16_F14', 16, 14), ('ABM_16x16_F16', 16, 16),
        ('ABM_16x16_F18', 16, 18), ('ABM_16x16_F20', 16, 20),
        ('ABM_32x32_F30', 32, 30), ('ABM_32x32_F40', 32, 40), ('ABM_32x32_F50', 32, 50),
    ]
    for p_i, (name, bits, F) in enumerate(all_projs):
        _, _, a_s, b_s, ap_s = load_full_csv(name, bits)
        # Use Python object/float64 carefully (32x32 exact fits in int64? Yes! signed 32*32 fits in signed 64-bit except -2^31*-2^31, not in dataset)
        ref = a_s.astype(np.float64) * b_s.astype(np.float64) if bits == 32 else (a_s * b_s)
        err = (ap_s.astype(np.float64) - ref) if bits == 32 else (ap_s - ref)
        med, bias, mx, mred, p2, ex_p = stats(err, ref)
        pos_pct = float(np.mean(err > 0) * 100.0)
        neg_pct = float(np.mean(err < 0) * 100.0)
        summary_rows.append({
            'project': name, 'width': bits, 'F': F, 'samples': 1000000,
            'pos_err_pct': round(pos_pct, 3), 'neg_err_pct': round(neg_pct, 3), 'exact_pct': round(ex_p, 4),
            'MED': med, 'NMED_2_2n_minus_1': med / (2**(2*bits - 1)),
            'bias': bias, 'MRED_pct': mred, 'PRED_le_2pct': p2, 'max_abs': mx,
        })

        # Sign quadrant breakdown
        for qname, mask in [
            ('+/+', (a_s > 0) & (b_s > 0)), ('+/-', (a_s > 0) & (b_s < 0)),
            ('-/+', (a_s < 0) & (b_s > 0)), ('-/-', (a_s < 0) & (b_s < 0)),
        ]:
            em = err[mask]; rm = ref[mask]
            quad_rows.append({
                'project': name, 'quadrant': qname,
                'mean_bias': float(np.mean(em)), 'MED': float(np.mean(np.abs(em))),
                'MRED_pct': float(np.mean(np.abs(em) / np.abs(rm)) * 100.0),
                'neg_pct': float(np.mean(em < 0) * 100.0),
            })

        # Operand magnitude buckets (based on max(|A|, |B|) normalized to 2^(bits-1))
        mag = np.maximum(np.abs(a_s.astype(np.float64)), np.abs(b_s.astype(np.float64))) / float(1 << (bits - 1))
        for bname, lo_m, hi_m in [('0-25%', 0.0, 0.25), ('25-50%', 0.25, 0.5), ('50-75%', 0.5, 0.75), ('75-100%', 0.75, 1.01)]:
            mask = (mag >= lo_m) & (mag < hi_m)
            if np.any(mask):
                em = err[mask]; rm = ref[mask]
                mag_rows.append({
                    'project': name, 'mag_bucket': bname, 'count': int(np.sum(mask)),
                    'mean_bias': float(np.mean(em)), 'MED': float(np.mean(np.abs(em))),
                    'MRED_pct': float(np.mean(np.abs(em) / np.abs(rm)) * 100.0),
                })

        # Histogram subplot
        ax = axes_flat[p_i]
        ax.hist(err[::10], bins=60, color='#1f77b4', alpha=0.8)
        ax.axvline(0, color='r', linestyle='--', linewidth=1)
        ax.set_title(f'{name}\nbias={bias:.2e}, neg={neg_pct:.1f}%', fontsize=9)
        ax.set_xlabel('Signed Error (P_approx - P_ref)', fontsize=8)
        ax.tick_params(labelsize=7)
        ax.grid(True, alpha=0.3)

    axes_flat[-1].axis('off')
    plt.suptitle('V1 Signed Error Histograms (100k plotted / 1M analyzed)', fontsize=12)
    plt.tight_layout()
    plt.savefig(OUT / 'v1_error_histograms.png', dpi=160)
    plt.close()

    for fname, data in [
        ('v1_full_1M_error_summary.csv', summary_rows),
        ('v1_quadrant_breakdown.csv', quad_rows),
        ('v1_magnitude_breakdown.csv', mag_rows),
    ]:
        with (OUT / fname).open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)

    # Bar chart of 16x16 ablation MED
    fig, ax = plt.subplots(figsize=(10, 4.8))
    labels = ['baseline_v1', 'fix_neg_only', 'fix_r8_only', 'fix_ppa_only', 'fix_ppa_and_neg', 'fix_r8_and_ppa']
    x = np.arange(len(labels))
    w_bar = 0.2
    for i, F in enumerate((14, 16, 18, 20)):
        vals = [next(r['MED'] for r in ablation_rows if r['F'] == F and r['ablation'] == lb) for lb in labels]
        base = vals[0]
        ax.bar(x + (i - 1.5) * w_bar, [v / base * 100.0 for v in vals], width=w_bar, label=f'F={F}')
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=15)
    ax.set_ylabel('MED (% of V1 Baseline)')
    ax.set_title('16x16 Root-Cause Error Ablation (Lower = Bigger Impact of Fixing That Stage)')
    ax.grid(True, axis='y', alpha=0.3)
    ax.legend()
    plt.tight_layout()
    plt.savefig(OUT / 'abm16_ablation_med.png', dpi=160)
    plt.close()
    print(f'\nSaved error characterization & plots to {OUT}')


if __name__ == '__main__':
    main()
