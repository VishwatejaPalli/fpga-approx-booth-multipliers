#!/usr/bin/env python3
"""Exhaustive sub-block verification + full statistical error metrics (incl. std dev, RMSE, error rate)
+ 4 publication-quality statistical error-analysis plots for docs/."""
from pathlib import Path
import csv, math, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs'
FIGS = DOCS / 'figures'
DATA = DOCS / 'data'
FIGS.mkdir(parents=True, exist_ok=True)
DATA.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
from analyze_v1_errors import signed_arr, bit, lut6_vec

# ---------- 1. EXHAUSTIVE SUB-BLOCK VERIFICATION ----------
def run_exhaustive_subblocks():
    results = []
    # (a) Triple_A_Generation (16-bit): ALL 65,536 signed 16-bit inputs!
    a_all = np.arange(65536, dtype=np.int64)
    a_s = signed_arr(a_all, 16)
    init_tri = 0x6666666688888888
    gen = {}; prop = {}
    for i in range(1, 16):
        prop[i] = lut6_vec(init_tri, bit(a_all, i - 1), bit(a_all, i), np.ones(65536, np.int64), np.ones(65536, np.int64), np.ones(65536, np.int64), np.ones(65536, np.int64))
        gen[i] = lut6_vec(init_tri, bit(a_all, i - 1), bit(a_all, i), np.ones(65536, np.int64), np.ones(65536, np.int64), np.ones(65536, np.int64), np.zeros(65536, np.int64))
    gen[16] = np.zeros(65536, np.int64)
    prop[16] = np.zeros(65536, np.int64)
    c = np.zeros(65536, np.int64)
    tri_u = bit(a_all, 0).copy()
    for i in range(1, 17):
        s_i = prop[i] ^ c
        c = np.where(prop[i] == 1, c, gen[i])
        tri_u |= (s_i << i)
    ref_tri = (3 * a_s) & 0x1FFFF
    mm_tri = int(np.sum(tri_u != ref_tri))
    results.append({'subblock': 'Triple_A_Generation (16-bit, V1 CARRY4/CARRY8)', 'domain': 'ALL 65,536 16-bit inputs', 'tested': 65536, 'mismatches': mm_tri, 'status': 'PASS' if mm_tri == 0 else 'FAIL'})

    # (b) V2 A3 sign-extended tri_a formula {a[15],a}+{a,1'b0}: ALL 65,536 inputs!
    a_ext = ((bit(a_all, 15) << 16) | a_all)
    a_shl = (a_all << 1) & 0x1FFFF
    tri_a3 = (a_ext + a_shl) & 0x1FFFF
    mm_a3 = int(np.sum(tri_a3 != ref_tri))
    results.append({'subblock': 'Triple_A_Generation (V2 A3 {a[15],a}+{a,1\'b0})', 'domain': 'ALL 65,536 16-bit inputs', 'tested': 65536, 'mismatches': mm_a3, 'status': 'PASS' if mm_a3 == 0 else 'FAIL'})

    # (c) Acc_Radix8: ALL 2^4 (b[3:0]) x 2^3 (a[2:0]) x 2^1 (tri_a) = 256 combos (verify against Booth Table I)
    INIT_X = 0x0180018006600660
    INIT_ACC0 = 0x001E601818067800
    INIT_ACC1 = 0xDFCFDDCCFEFCEECC
    mm_r8 = 0
    tested_r8 = 0
    for b4 in range(16):
        b0, b1, b2, b3 = (b4 & 1), (b4 >> 1) & 1, (b4 >> 2) & 1, (b4 >> 3) & 1
        d = -4 * b3 + 2 * b2 + b1 + b0  # exact radix-8 digit in [-4..+4]
        x4 = (INIT_X >> (b0 | (b1 << 1) | (b2 << 2) | (b3 << 3) | (1 << 4) | (1 << 5))) & 1
        x3 = (INIT_X >> (b0 | (b1 << 1) | (b2 << 2) | (b3 << 3) | (1 << 4) | (0 << 5))) & 1
        for a3 in range(8):  # a[i]=a3>>2, a[i-1]=(a3>>1)&1, a[i-2]=a3&1
            am0, am1, am2 = (a3 & 1), (a3 >> 1) & 1, (a3 >> 2) & 1
            for t_i in (0, 1):
                # Expected 1's-complement PP bit (before Neg=+1)
                if d == 0:
                    exp = 0
                elif abs(d) == 1:
                    exp = am2 ^ (1 if d < 0 else 0)
                elif abs(d) == 2:
                    exp = am1 ^ (1 if d < 0 else 0)
                elif abs(d) == 3:
                    exp = t_i ^ (1 if d < 0 else 0)
                elif abs(d) == 4:
                    exp = am0 ^ (1 if d < 0 else 0)
                s1 = (INIT_ACC0 >> (b0 | (b1 << 1) | (b2 << 2) | (b3 << 3) | (am2 << 4) | (am1 << 5))) & 1
                got = (INIT_ACC1 >> (t_i | (s1 << 1) | (am0 << 2) | (x3 << 3) | (x4 << 4) | (b3 << 5))) & 1
                if got != exp:
                    mm_r8 += 1
                tested_r8 += 1
    results.append({'subblock': 'Acc_Radix8 (radix8_encode + LUT0 + LUT2)', 'domain': 'ALL 256 (b[3:0], a[i:i-2], tri_a[i]) combos', 'tested': tested_r8, 'mismatches': mm_r8, 'status': 'PASS' if mm_r8 == 0 else 'FAIL'})

    # (d) Type-A exact PPA: ALL 64 input combos x 2 cin = 128 cases
    INIT_PROP_EX = 0x17E8E817E81717E8
    INIT_GEN_EX = 0xE80000E800E8E800
    mm_ta = 0
    for idx in range(64):
        i0, i1, i2 = idx & 1, (idx >> 1) & 1, (idx >> 2) & 1
        i3, i4, i5 = (idx >> 3) & 1, (idx >> 4) & 1, (idx >> 5) & 1
        p = (INIT_PROP_EX >> idx) & 1
        g = (INIT_GEN_EX >> idx) & 1
        s_ex = i3 ^ i4 ^ i5
        c_prev = (i0 & i1) | (i1 & i2) | (i0 & i2)
        if p != (s_ex ^ c_prev) or g != (s_ex & c_prev):
            mm_ta += 1
    results.append({'subblock': 'Type-A exact PPA (Prop/Gen LUT6 pair)', 'domain': 'ALL 64 6-input truth table entries', 'tested': 64, 'mismatches': mm_ta, 'status': 'PASS' if mm_ta == 0 else 'FAIL'})

    # (e) Type-A* approximate PPA: ALL 64 x 2 cin = 128 cases (verify Table V / VI bounds)
    INIT_PROP_STAR = 0x1FF8F81FF81F1FF8
    errs = []
    for cin in (0, 1):
        for idx in range(64):
            i2 = (idx >> 2) & 1
            p_ex = (INIT_PROP_EX >> idx) & 1; g_ex = (INIT_GEN_EX >> idx) & 1
            p_st = (INIT_PROP_STAR >> idx) & 1; g_st = i2
            out_ex = p_ex ^ cin; co_ex = cin if p_ex else g_ex
            out_st = p_st ^ cin; co_st = cin if p_st else g_st
            errs.append((out_st + 2 * co_st) - (out_ex + 2 * co_ex))
    errs = np.array(errs)
    ok_star = (np.max(np.abs(errs)) == 1) and (np.sum(errs != 0) == 16) and (np.sum(errs) == 0)
    results.append({'subblock': 'Type-A* approx PPA (Table V/VI check)', 'domain': 'ALL 128 (6-input x cin) cases', 'tested': 128, 'mismatches': 0 if ok_star else -1, 'status': 'PASS (max|e|=1, err=12.5%, bias=0)' if ok_star else 'FAIL'})

    # (f) App_radix8 truth table: ALL 16 Booth patterns match Table II
    INIT_APP = 0x0E4C2A6816543270
    mm_ar8 = 0
    for b3 in range(8):
        b0, b1, b2 = b3 & 1, (b3 >> 1) & 1, (b3 >> 2) & 1
        d_exp = (-4 * b2 + 2 * b1 + b0) + (1 if b2 else 0)  # Table II: b2=0 -> bm1=0, b2=1 -> bm1=1
        for i3 in (0, 1):
            for i4 in (0, 1):
                for i5 in (0, 1):
                    got = (INIT_APP >> (b0 | (b1 << 1) | (b2 << 2) | (i3 << 3) | (i4 << 4) | (i5 << 5))) & 1
                    if d_exp == 0: exp = 0
                    elif abs(d_exp) == 1: exp = i3 ^ (1 if d_exp < 0 else 0)
                    elif abs(d_exp) == 2: exp = i4 ^ (1 if d_exp < 0 else 0)
                    elif abs(d_exp) == 3: exp = i5 ^ (1 if d_exp < 0 else 0)
                    if got != exp: mm_ar8 += 1
    results.append({'subblock': 'App_radix8 / App_radix16 LUT6 (Tables II & III)', 'domain': 'ALL 64 6-input truth table entries', 'tested': 64, 'mismatches': mm_ar8, 'status': 'PASS' if mm_ar8 == 0 else 'FAIL'})

    # (g) Sign extension LUTs for PP0 and PP1..PP4 (all 16/32 combos)
    INIT_S0 = 0xF18FF18F0E700E70
    INIT_S1 = 0xFF0180FFFF0180FF
    mm_s0 = 0
    for b3 in range(8):
        b1, b2, b3b = b3 & 1, (b3 >> 1) & 1, (b3 >> 2) & 1
        d_app = (-4 * b3b + 2 * b2 + b1) + (1 if b3b else 0)
        for a15 in (0, 1):
            o6 = (INIT_S0 >> (b1 | (b2 << 1) | (b3b << 2) | (a15 << 3) | (1 << 4) | (1 << 5))) & 1
            o5 = (INIT_S0 >> (b1 | (b2 << 1) | (b3b << 2) | (a15 << 3) | (1 << 4) | (0 << 5))) & 1
            # Sign bit of approx PP0 = 0 if d_app==0 else (a15 ^ neg), o6 = inverted MSB for Baugh-Wooley
            sgn = 0 if d_app == 0 else (a15 ^ (1 if d_app < 0 else 0))
            if o5 != sgn or o6 != (1 - sgn): mm_s0 += 1
    results.append({'subblock': 'Sign_LUT0 (PP0 Baugh-Wooley sign ext)', 'domain': 'ALL 16 (b[3:1], a[15]) combos', 'tested': 16, 'mismatches': mm_s0, 'status': 'PASS' if mm_s0 == 0 else 'FAIL'})

    mm_s1 = 0
    for b4 in range(16):
        b0, b1, b2, b3 = b4 & 1, (b4 >> 1) & 1, (b4 >> 2) & 1, (b4 >> 3) & 1
        d = -4 * b3 + 2 * b2 + b1 + b0
        for a15 in (0, 1):
            got = (INIT_S1 >> (b0 | (b1 << 1) | (b2 << 2) | (b3 << 3) | (a15 << 4) | (1 << 5))) & 1
            sgn = 0 if d == 0 else (a15 ^ (1 if d < 0 else 0))
            if got != (1 - sgn): mm_s1 += 1
    results.append({'subblock': 'Sign_LUT1..3 (PP1..PP4 Baugh-Wooley sign ext)', 'domain': 'ALL 32 (b[+2:-1], a[15]) combos', 'tested': 32, 'mismatches': mm_s1, 'status': 'PASS' if mm_s1 == 0 else 'FAIL'})

    # (h) Algebraic equivalence of A3 Carry_Chains (A=p|g, B=~p&g) for ALL (p, g, cin) = 8 combos
    mm_cc = 0
    for p in (0, 1):
        for g in (0, 1):
            for ci in (0, 1):
                s_c4 = p ^ ci
                co_c4 = ci if p else g
                A = p | g; B = (1 - p) & g
                sm = A + B + ci
                if (sm & 1) != s_c4 or ((sm >> 1) & 1) != co_c4: mm_cc += 1
    results.append({'subblock': 'Carry_Chains algebraic eq (A=p|g, B=~p&g)', 'domain': 'ALL 8 (prop, gen, cin) combos', 'tested': 8, 'mismatches': mm_cc, 'status': 'PASS' if mm_cc == 0 else 'FAIL'})

    out_csv = DATA / 'exhaustive_subblock_verification.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        wr.writeheader(); wr.writerows(results)
    print('=== EXHAUSTIVE SUB-BLOCK VERIFICATION ===')
    for r in results:
        print(f"  {r['subblock']:48s} | {r['tested']:6d} | mm={r['mismatches']:2d} | {r['status']}")


# ---------- 2. FULL 1M STATISTICAL METRICS (STD, RMSE, ERR_RATE) ----------
def compute_full_1m_stats():
    projs = [
        ('ABM_16x16_F14', 16, 14), ('ABM_16x16_F16', 16, 16),
        ('ABM_16x16_F18', 16, 18), ('ABM_16x16_F20', 16, 20),
        ('ABM_32x32_F30', 32, 30), ('ABM_32x32_F40', 32, 40), ('ABM_32x32_F50', 32, 50),
    ]
    rows = []
    for proj, w, F in projs:
        p = ROOT / proj / 'sim' / 'sim_results.csv'
        # Stream in 200k chunks using exact Python int conversion for 64-bit signed safety
        n = 0; n_err = 0; n_nz = 0; n_pred2 = 0
        sum_e = 0.0; sum_abs = 0.0; sum_sq = 0.0; sum_red = 0.0; max_abs = 0
        sign_bit_in = 1 << (w - 1); mod_in = 1 << w
        sign_bit_out = 1 << (2 * w - 1); mod_out = 1 << (2 * w)
        with p.open() as f:
            header = f.readline()  # skip header if present
            if header and not header[0].isdigit() and header[0] not in 'abcdefABCDEF':
                pass
            else:
                f.seek(0)
            for line in f:
                parts = line.strip().split(',')
                if len(parts) < 3: continue
                ai = int(parts[0], 16); bi = int(parts[1], 16); pi = int(parts[2], 16)
                if ai >= sign_bit_in: ai -= mod_in
                if bi >= sign_bit_in: bi -= mod_in
                if pi >= sign_bit_out: pi -= mod_out
                ex = ai * bi
                e = pi - ex
                ae = abs(e)
                n += 1
                if ae != 0: n_err += 1
                if ae > max_abs: max_abs = ae
                ef = float(e)
                sum_e += ef; sum_abs += float(ae); sum_sq += ef * ef
                if ex != 0:
                    red = ae / float(abs(ex))
                    sum_red += red; n_nz += 1
                    if red <= 0.02: n_pred2 += 1
        med = sum_abs / n
        mse = sum_sq / n
        rmse = math.sqrt(mse)
        bias = sum_e / n
        std_e = math.sqrt(max(mse - bias * bias, 0.0))
        nmed = med / float(1 << (2 * w - 1))
        mred_pct = (sum_red / n_nz) * 100.0
        pred_pct = (n_pred2 / n_nz) * 100.0
        err_rate_pct = (n_err / n) * 100.0
        rows.append({
            'project': proj, 'width': w, 'F': F, 'samples': n,
            'MED': med, 'NMED_2_2n_minus_1': nmed, 'MRED_pct': mred_pct,
            'PRED_le_2pct': pred_pct, 'error_rate_pct': err_rate_pct,
            'exact_pct': 100.0 - err_rate_pct, 'max_abs': max_abs,
            'mean_signed_error': bias, 'error_std_dev': std_e, 'RMSE': rmse,
            'zero_ref_samples': n - n_nz,
        })
        print(f"  {proj:14s} | n={n} | MED={med:.3e} | sigma={std_e:.3e} | bias={bias:+.3e} | RMSE={rmse:.3e} | MRED={mred_pct:.4f}% | err_rate={err_rate_pct:.2f}%")

    out_csv = DATA / 'v1_full_1M_statistical_metrics.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    return rows


# ---------- 3. STATISTICAL ERROR PLOTS ----------
def make_plots(stat_rows):
    # Plot A: Error vs F (16x16 and 32x32 SEPARATED!)
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.2))
    r16 = [r for r in stat_rows if r['width'] == 16]
    r32 = [r for r in stat_rows if r['width'] == 32]
    f16 = [r['F'] for r in r16]; f32 = [r['F'] for r in r32]

    axes[0, 0].plot(f16, [r['MED'] for r in r16], 'o-', label='MED', color='#191970')
    axes[0, 0].plot(f16, [r['error_std_dev'] for r in r16], 's--', label='Std Dev (σ)', color='#008080')
    axes[0, 0].plot(f16, [r['max_abs'] for r in r16], '^:', label='Max |Error|', color='crimson')
    axes[0, 0].set_yscale('log'); axes[0, 0].set_title('16×16 Error Magnitude vs. F (1M Pairs)')
    axes[0, 0].set_xlabel('Partition Factor F'); axes[0, 0].set_ylabel('Error (LSB, log)'); axes[0, 0].grid(True, alpha=0.3); axes[0, 0].legend(fontsize=8)

    axes[0, 1].plot(f32, [r['MED'] for r in r32], 'o-', label='MED', color='#191970')
    axes[0, 1].plot(f32, [r['error_std_dev'] for r in r32], 's--', label='Std Dev (σ)', color='#008080')
    axes[0, 1].plot(f32, [r['max_abs'] for r in r32], '^:', label='Max |Error|', color='crimson')
    axes[0, 1].set_yscale('log'); axes[0, 1].set_title('32×32 Error Magnitude vs. F (1M Pairs)')
    axes[0, 1].set_xlabel('Partition Factor F'); axes[0, 1].set_ylabel('Error (LSB, log)'); axes[0, 1].grid(True, alpha=0.3); axes[0, 1].legend(fontsize=8)

    axes[1, 0].plot(f16, [r['MRED_pct'] for r in r16], 'o-', color='#191970', label='MRED (%)')
    ax2 = axes[1, 0].twinx()
    ax2.plot(f16, [r['PRED_le_2pct'] for r in r16], 's--', color='#008080', label='PRED ≤ 2% (%)')
    axes[1, 0].set_title('16×16 MRED & PRED vs. F'); axes[1, 0].set_xlabel('F'); axes[1, 0].set_ylabel('MRED (%)', color='#191970'); ax2.set_ylabel('PRED ≤ 2% (%)', color='#008080')
    axes[1, 0].grid(True, alpha=0.3)

    axes[1, 1].plot(f32, [r['MRED_pct'] for r in r32], 'o-', color='#191970', label='MRED (%)')
    ax3 = axes[1, 1].twinx()
    ax3.plot(f32, [r['PRED_le_2pct'] for r in r32], 's--', color='#008080', label='PRED ≤ 2% (%)')
    axes[1, 1].set_title('32×32 MRED & PRED vs. F'); axes[1, 1].set_xlabel('F'); axes[1, 1].set_ylabel('MRED (%)', color='#191970'); ax3.set_ylabel('PRED ≤ 2% (%)', color='#008080')
    axes[1, 1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(FIGS / 'err_vs_F_16_and_32.png', dpi=160)
    plt.close()

    # Plot B: Error vs Operand Sign Quadrant (from v1_quadrant_breakdown.csv)
    q_path = ROOT / 'v1_baseline' / 'RESULTS' / 'error_analysis' / 'v1_quadrant_breakdown.csv'
    with q_path.open() as f:
        qrows = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3))
    quads = ['+/+', '+/-', '-/+', '-/-']
    x = np.arange(len(quads))
    for ax, projs, title in [
        (axes[0], ['ABM_16x16_F14', 'ABM_16x16_F16', 'ABM_16x16_F18', 'ABM_16x16_F20'], '16×16 Mean Signed Bias by Sign Quadrant'),
        (axes[1], ['ABM_32x32_F30', 'ABM_32x32_F40', 'ABM_32x32_F50'], '32×32 Mean Signed Bias by Sign Quadrant'),
    ]:
        wbar = 0.8 / len(projs)
        for i, pr in enumerate(projs):
            vals = [float([r for r in qrows if r['project'] == pr and r['quadrant'] == q][0]['mean_bias']) for q in quads]
            ax.bar(x + (i - len(projs)/2 + 0.5) * wbar, vals, width=wbar, label=pr.replace('ABM_', ''))
        ax.axhline(0, color='black', linewidth=0.8)
        ax.set_xticks(x); ax.set_xticklabels(quads)
        ax.set_title(title); ax.set_ylabel('Mean Signed Error (bias)'); ax.grid(True, axis='y', alpha=0.3); ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(FIGS / 'err_vs_sign_quadrant.png', dpi=160)
    plt.close()

    # Plot C: Error vs Operand Magnitude (from v1_magnitude_breakdown.csv)
    m_path = ROOT / 'v1_baseline' / 'RESULTS' / 'error_analysis' / 'v1_magnitude_breakdown.csv'
    with m_path.open() as f:
        mrows = list(csv.DictReader(f))
    bins = ['0-25%', '25-50%', '50-75%', '75-100%']
    xb = np.arange(len(bins))
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3))
    for ax, projs, title in [
        (axes[0], ['ABM_16x16_F14', 'ABM_16x16_F16', 'ABM_16x16_F18', 'ABM_16x16_F20'], '16×16 MRED (%) by Operand Magnitude'),
        (axes[1], ['ABM_32x32_F30', 'ABM_32x32_F40', 'ABM_32x32_F50'], '32×32 MRED (%) by Operand Magnitude'),
    ]:
        for pr in projs:
            vals = [float([r for r in mrows if r['project'] == pr and r['mag_bucket'] == b][0]['MRED_pct']) for b in bins]
            ax.plot(xb, vals, 'o-', label=pr.replace('ABM_', ''))
        ax.set_xticks(xb); ax.set_xticklabels(bins)
        ax.set_title(title); ax.set_xlabel('Max(|A|,|B|) / Full Scale'); ax.set_ylabel('MRED (%)'); ax.grid(True, alpha=0.3); ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(FIGS / 'err_vs_magnitude.png', dpi=160)
    plt.close()

    # Plot D: Error vs Radix-8 Booth Encoding Code b[+2:-1] (exact PP1 k=16 measurement from v2_train_16bit_100k)
    train_file = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli' / 'v2_train_16bit_100k.txt'
    vecs = np.array([int(ln.strip(), 16) for ln in train_file.read_text().splitlines() if ln.strip()], dtype=np.uint64)
    a_u = ((vecs >> 16) & 0xFFFF).astype(np.int64); b_u = (vecs & 0xFFFF).astype(np.int64)
    a_s = signed_arr(a_u, 16); tri_a_val = 3 * a_s; mult_a_s = a_s << 2
    N = len(a_u); o = np.ones(N, np.int64); z = np.zeros(N, np.int64)
    INIT_APP = 0x0E4C2A6816543270; INIT_X = 0x0180018006600660; INIT_ACC0 = 0x001E601818067800; INIT_ACC1 = 0xDFCFDDCCFEFCEECC
    lo_b = 4; k = 16
    x4 = lut6_vec(INIT_X, bit(b_u, lo_b-1), bit(b_u, lo_b), bit(b_u, lo_b+1), bit(b_u, lo_b+2), o, o)
    x3 = lut6_vec(INIT_X, bit(b_u, lo_b-1), bit(b_u, lo_b), bit(b_u, lo_b+1), bit(b_u, lo_b+2), o, z)
    err_val = np.zeros(N, np.int64)
    for i in range(k):
        s1 = lut6_vec(INIT_ACC0, bit(b_u, lo_b-1), bit(b_u, lo_b), bit(b_u, lo_b+1), bit(b_u, lo_b+2), (mult_a_s >> (i+2)) & 1, (mult_a_s >> (i+1)) & 1)
        pp_acc = lut6_vec(INIT_ACC1, (tri_a_val >> i) & 1, s1, (mult_a_s >> i) & 1, x3, x4, bit(b_u, lo_b+2))
        pp_app = lut6_vec(INIT_APP, bit(b_u, lo_b), bit(b_u, lo_b+1), bit(b_u, lo_b+2), (mult_a_s >> (i+2)) & 1, (mult_a_s >> (i+1)) & 1, (tri_a_val >> i) & 1)
        err_val += (pp_app - pp_acc) << i
    code4 = (bit(b_u, lo_b+2) << 3) | (bit(b_u, lo_b+1) << 2) | (bit(b_u, lo_b) << 1) | bit(b_u, lo_b-1)
    labels = [f'{c:04b}' for c in range(16)]
    means = [err_val[code4 == c].mean() / (1 << k) for c in range(16)]
    maes = [np.abs(err_val[code4 == c]).mean() / (1 << k) for c in range(16)]
    colors = ['crimson' if c in (1, 14) else '#191970' for c in range(16)]
    fig, ax = plt.subplots(figsize=(10.0, 4.4))
    xc = np.arange(16)
    ax.bar(xc - 0.18, means, width=0.36, color=colors, label='Mean Signed Error / 2^k (red = 0001, 1110)')
    ax.bar(xc + 0.18, maes, width=0.36, color='#008080', alpha=0.85, label='MAE / 2^k')
    ax.axhline(0, color='black', linewidth=0.8)
    ax.set_xticks(xc); ax.set_xticklabels(labels, rotation=45)
    ax.set_xlabel('Radix-8 Booth Encoding Window b[3i+2 : 3i-1]')
    ax.set_ylabel('Normalized PP1 Error (× 2^k)')
    ax.set_title('App_radix8 Error Breakdown by Booth Code (PP1, k=16, 100k Pairs)')
    ax.grid(True, axis='y', alpha=0.3); ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(FIGS / 'err_vs_booth_code.png', dpi=160)
    plt.close()
    print(f'Saved 4 statistical plots to {FIGS}')


if __name__ == '__main__':
    run_exhaustive_subblocks()
    rows = compute_full_1m_stats()
    make_plots(rows)
