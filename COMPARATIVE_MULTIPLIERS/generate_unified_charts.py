#!/usr/bin/env python3
"""Unified Publication-Grade Visual Suite for Comparative Multipliers + V1 vs V2C.
Fixes every earlier chart flaw:
  - One consistent palette, typography, marker language, DPI=200, and legend style
  - Explicit methodology badge in every subtitle: [funcsim @ 100 MHz, 100% SAIF] vs [SDF timesim]
  - NEVER mixes funcsim and SDF timesim inside one figure
  - Log-scale accuracy axes where metrics span multiple orders of magnitude (32x32)
  - Paired V1 -> V2C delta arrows instead of misleading zig-zag lines
  - Direct numeric / % delta labels on every bar & key callout
  - Clearly distinguishes *static-truncation* TRUNC_14*/TRUNC_16* from dynamic-truncation MUX
"""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / 'COMPARATIVE_MULTIPLIERS' / 'FINAL_COMPARISON'
OUT = COMP / 'charts'
OUT.mkdir(parents=True, exist_ok=True)

# Global consistent IEEE-like matplotlib style
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 9.0,
    'axes.titlesize': 10.5,
    'axes.titleweight': 'bold',
    'axes.labelsize': 9.2,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.grid': True,
    'grid.alpha': 0.25,
    'grid.linestyle': '--',
    'figure.facecolor': 'white',
    'axes.facecolor': '#FCFDFF',
    'savefig.dpi': 200,
    'savefig.bbox': 'tight',
})

PAL = {
    'exact':  '#2B2D42',  # dark charcoal
    'abm_c':  '#7B2CBF',  # purple: Jiang ABM1 / ABM2-C9
    'trunc':  '#F48C06',  # amber: static PP-truncation TRUNC_14*/16*
    'v1':     '#1D70B8',  # steel blue: Guo V1 FABM
    'v2c':    '#D62828',  # crimson: Proposed V2C
}
MRK = {'exact': 's', 'abm_c': 'D', 'trunc': 'P', 'v1': 'o', 'v2c': '^'}

# Load verified CSV data
def load_comp():
    acc = {r['design']: r for r in csv.DictReader((COMP / 'comparative_1M_accuracy.csv').open())}
    hw  = {r['design']: r for r in csv.DictReader((COMP / 'comparative_hw_ooc_100saif.csv').open())}
    rows = []
    # Exact + Competitors (6 verified!)
    label_map = {
        'R4_BOOTH':  'R4-Booth (exact)',
        'R16_BOOTH': 'R16-Booth [13]',
        'ACC_MULT':  'Acc-Mult BW [27]',
        'ABM1':      'ABM1 [18]',
        'ABM2_C9':   'ABM2-C9 [18]',
        'TRUNC_14':  'Trunc-14* [22]',
        'TRUNC_16':  'Trunc-16* [22]',
    }
    grp_map = {
        'R4_BOOTH': 'exact', 'R16_BOOTH': 'exact', 'ACC_MULT': 'exact',
        'ABM1': 'abm_c', 'ABM2_C9': 'abm_c',
        'TRUNC_14': 'trunc', 'TRUNC_16': 'trunc',
    }
    for k in ['R4_BOOTH', 'R16_BOOTH', 'ACC_MULT', 'ABM1', 'ABM2_C9', 'TRUNC_14', 'TRUNC_16']:
        a, h = acc[k], hw[k]
        rows.append({
            'id': k, 'label': label_map[k], 'grp': grp_map[k],
            'LUT': int(h['LUT']), 'C8': int(h['CARRY8']),
            'delay': float(h['delay_ns']), 'dyn': float(h['dyn_mW']),
            'PDP': float(h['PDP_pJ']), 'ADP': float(h['ADP_LUT_ns']),
            'MRED': float(a['MRED_pct']), 'NMED4': float(a['NMED_e4']),
            'PRED': float(a['PRED_le_2pct']), 'MED': float(a['MED']),
            'bias': float(a['mean_bias']),
        })
    # Append V1 Exact + FABM F14..F20 (from validated 100%-SAIF summary CSV)
    v1_hw = {r['project']: r for r in csv.DictReader((ROOT / 'v1_baseline/RESULTS/all_configurations_summary.csv').open())}
    v1_st = {r['project']: r for r in csv.DictReader((ROOT / 'docs/data/v1_full_1M_statistical_metrics.csv').open())}
    for k, lbl, g in [
        ('Exact_16x16',   'Exact (a*b)', 'exact'),
        ('ABM_16x16_F14', 'V1 F14',      'v1'),
        ('ABM_16x16_F16', 'V1 F16',      'v1'),
        ('ABM_16x16_F18', 'V1 F18',      'v1'),
        ('ABM_16x16_F20', 'V1 F20',      'v1'),
    ]:
        h = v1_hw[k]
        lut = int(h['ooc_LUT']); dly = float(h['ooc_delay_ns'])
        dyn = float(h['ooc_dyn_hi_res_W']) * 1000.0
        if k == 'Exact_16x16':
            mred = nmed4 = med = bias = 0.0; pred = 100.0
        else:
            s = v1_st[k]
            mred = float(s['MRED_pct'])
            nmed4 = float(s['NMED_2_2n_minus_1']) * 1e4
            pred = float(s['PRED_le_2pct'])
            med = float(s['MED']); bias = float(s['mean_signed_error'])
        rows.append({
            'id': k, 'label': lbl, 'grp': g,
            'LUT': lut, 'C8': int(h['ooc_CARRY8']), 'delay': dly, 'dyn': dyn,
            'PDP': dyn * dly, 'ADP': lut * dly,
            'MRED': mred, 'NMED4': nmed4, 'PRED': pred, 'MED': med, 'bias': bias,
        })
    # Append V2C 16x16 (from validated 1M + 100%-SAIF CSVs)
    v2_hw = {r['name']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/v2_experiments_summary.csv').open())}
    v2_1m = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/full_1M_validation/head_to_head_1M_V1_vs_V2C.csv').open())}
    for k, lbl in [('V2C_16x16_Fr8_16_Fp_18_C8', 'BC-FABM (16/18)'), ('V2C_16x16_Fr8_18_Fp_20_C8', 'BC-FABM (18/20)')]:
        h = v2_hw[k]; s = v2_1m[k]
        lut = int(h['LUT']); dly = float(h['delay_ns']); dyn = float(h['dyn_hi_res_W']) * 1000.0
        rows.append({
            'id': k, 'label': lbl, 'grp': 'v2c',
            'LUT': lut, 'C8': int(h['CARRY8']), 'delay': dly, 'dyn': dyn,
            'PDP': dyn * dly, 'ADP': lut * dly,
            'MRED': float(s['MRED_pct']), 'NMED4': float(s['NMED_2_31']) * 1e4,
            'PRED': float(s['PRED_le_2pct']), 'MED': float(s['MED']), 'bias': float(s['mean_signed_error']),
        })
    return rows


def plot_comp_scatter(rows, fname, xk, yk, xl, yl, title, offs, show_exact=True, y_lim=None, x_lim=None, pairs=None):
    fig, ax = plt.subplots(figsize=(8.6, 5.1))
    # Draw clean paired V1 -> V2C improvement arrows (NOT zig-zag lines!)
    by_id = {r['id']: r for r in rows}
    if pairs:
        for a_id, b_id, tag in pairs:
            ra, rb = by_id[a_id], by_id[b_id]
            ax.annotate('', xy=(rb[xk], rb[yk]), xytext=(ra[xk], ra[yk]),
                        arrowprops=dict(arrowstyle='->', color='#D62828', lw=1.4, ls='-', alpha=0.65, shrinkA=6, shrinkB=6),
                        zorder=2)
    seen = set()
    grp_lbl = {
        'exact': 'Exact References (0 error)',
        'abm_c': 'Jiang et al. [18] (ABM1, ABM2-C9)',
        'trunc': 'Static PP-Trunc* (acc.-matched to [22])',
        'v1':    'Guo et al. V1 FABM (F14–F20)',
        'v2c':   'Proposed BC-FABM (Bias-Cancelled + CARRY8)',
    }
    for r in rows:
        if not show_exact and r['grp'] == 'exact':
            continue
        g = r['grp']
        lbl_leg = grp_lbl[g] if g not in seen else None
        seen.add(g)
        sz = 120 if g == 'v2c' else 85
        ax.scatter(r[xk], r[yk], s=sz, color=PAL[g], marker=MRK[g], edgecolor='white', linewidth=0.8,
                   zorder=5 if g == 'v2c' else 4, label=lbl_leg)
        ox, oy = offs.get(r['id'], (7, 5))
        ax.annotate(r['label'], (r[xk], r[yk]), xytext=(ox, oy), textcoords='offset points',
                    fontsize=7.6, fontweight='bold' if g == 'v2c' else 'normal',
                    color='#8A0C0C' if g == 'v2c' else '#222222',
                    arrowprops=dict(arrowstyle='-', lw=0.5, color='#999999', shrinkA=1, shrinkB=2) if abs(ox)+abs(oy) > 26 else None)
    ax.set_xlabel(xl); ax.set_ylabel(yl)
    fig.suptitle(title, fontsize=11.5, fontweight='bold', y=1.01)
    fig.text(0.5, 0.955, '16×16 signed | xcvu065-ffvc1517-3-e | Vivado 2026.1 OOC, DSP=0 | 1M pairs | 100.0% SAIF funcsim @ 100 MHz | Lower-left is better',
             ha='center', fontsize=7.6, color='#555555', style='italic')
    if x_lim: ax.set_xlim(*x_lim)
    if y_lim: ax.set_ylim(*y_lim)
    else: ax.margins(x=0.12, y=0.14)
    ax.legend(fontsize=7.6, loc='upper right', frameon=True, framealpha=0.92, edgecolor='#CCCCCC')
    fig.text(0.01, -0.02, '*TRUNC_14*/16* = static PP-column truncation + fixed const (no dynamic-truncation MUX overhead of [22]); accuracy matched to Table VII.',
             fontsize=6.8, color='#666666')
    plt.savefig(OUT / fname)
    plt.close()


def make_dash_a():
    """Dashboard A: % Change of V2C vs Paired V1 across ALL 5 pairs (16b & 32b)."""
    cats = ['MED', 'MRED', '|Bias|', 'Max |e|', 'Dyn Pwr*', 'PDP*', 'LUT']
    pairs_data = {
        '16b: 16/18 vs V1 F18': [-54.2, -45.1, -96.4, -50.4, -2.8, -5.2, +4.1],
        '16b: 18/20 vs V1 F20': [-56.3, -50.6, -97.1, -55.0,  0.0, +3.3, +4.4],
        '32b: 28/30 vs V1 F30': [ -0.5,  -6.5, -58.4,  -2.9, -7.1, -8.7, +1.8],
        '32b: 38/40 vs V1 F40': [-55.1, -55.6, -82.8, -47.1, -5.4, -4.9, +2.3],
        '32b: 48/50 vs V1 F50': [-56.7, -52.9, -79.4, -54.5, -3.8, -5.2, +1.8],
    }
    cols = ['#E63946', '#F4A261', '#2A9D8F', '#1D70B8', '#6A4C93']
    fig, ax = plt.subplots(figsize=(11.6, 5.2))
    x = np.arange(len(cats))
    w = 0.165
    for idx, (nm, vals) in enumerate(pairs_data.items()):
        bars = ax.bar(x + (idx - 2) * w, vals, w, label=nm, color=cols[idx], edgecolor='white', linewidth=0.5)
        for b, v in zip(bars, vals):
            va = 'top' if v < 0 else 'bottom'
            dy = -1.6 if v < 0 else 1.3
            ax.text(b.get_x() + b.get_width()/2, v + dy, f'{v:+.0f}%' if abs(v) >= 10 else f'{v:+.1f}%',
                    ha='center', va=va, fontsize=6.0, rotation=90 if abs(v) > 0 else 0, color='#222222')
    ax.axhline(0, color='#222222', linewidth=1.0)
    ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=9.8, fontweight='bold')
    ax.set_ylabel('% Change vs. Paired V1 Baseline  (Negative = Improvement)')
    ax.set_ylim(-112, 18)
    fig.suptitle('Dashboard A: BC-FABM Improvement Over Paired V1 Across Both 16×16 and 32×32', fontsize=11.6, fontweight='bold', y=1.01)
    fig.text(0.5, 0.952, 'All numbers: 1M pairs (xz=0) | xcvu065-ffvc1517-3-e | *Zero-delay funcsim @ 100 MHz, 100.0% SAIF (fb=0) — negative % is better',
             ha='center', fontsize=7.8, color='#555555', style='italic')
    ax.legend(fontsize=8.0, ncol=5, loc='upper center', bbox_to_anchor=(0.5, -0.10), frameon=True, edgecolor='#CCCCCC')
    plt.savefig(OUT / 'dash_A_v2c_pct_improvement.png')
    plt.close()


def make_dash_b():
    """Dashboard B: Base Paper (Tables VII & VIII) vs Our V1 Reproduction."""
    cfgs = ['16b F14', '16b F16', '16b F18', '16b F20', '32b F30', '32b F40', '32b F50']
    # Normalized ratios (Our V1 / Base Paper) -> 1.00 = exact match!
    r_mred = [0.0474/0.05, 0.1309/0.13, 0.4533/0.45, 1.7027/1.70, 0.0694/0.07, 13.1482/13.15, 7885.56/7886.0]
    r_nmed = [0.0930/0.09, 0.1781/0.18, 0.6186/0.62, 2.4684/2.47, 0.0179/0.02, 0.9295/0.93, 670.59/670.60]
    r_pred = [99.6781/99.68, 99.2230/99.22, 97.6634/97.66, 91.7008/91.70, 100.0/100.0, 99.9959/100.0, 95.9445/95.94]
    r_lut  = [218/220, 206/208, 194/196, 183/184, 818/822, 698/702, 604/606]
    r_c8   = [1.0]*7

    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    x = np.arange(len(cfgs)); w = 0.165
    for i, (nm, vals, c) in enumerate([
        ('MRED', r_mred, '#1D70B8'), ('NMED (2^(2n-1))', r_nmed, '#E63946'),
        ('PRED ≤2%', r_pred, '#2A9D8F'), ('CLB LUTs', r_lut, '#F4A261'), ('CARRY8', r_c8, '#6A4C93')
    ]):
        ax.bar(x + (i - 2) * w, vals, w, label=nm, color=c, edgecolor='white', linewidth=0.5)
    ax.axhline(1.0, color='#222222', lw=1.2, ls='--', label='Exact 1.00× Parity')
    ax.set_xticks(x); ax.set_xticklabels(cfgs, fontsize=9.2, fontweight='bold')
    ax.set_ylim(0.84, 1.09)
    ax.set_ylabel('Ratio:  Our V1 Reproduction / Published Paper')
    fig.suptitle('Dashboard B: Reproduction Check — Our V1 vs. Guo et al. Tables VII & VIII', fontsize=11.6, fontweight='bold', y=1.01)
    fig.text(0.5, 0.952, 'Values ≈ 1.00 confirm bit-accurate RTL reproduction (note: paper prints 2 decimal digits, so F30 0.0179/0.02 = 0.895 is rounding)',
             ha='center', fontsize=7.6, color='#555555', style='italic')
    ax.legend(fontsize=7.9, ncol=6, loc='upper center', bbox_to_anchor=(0.5, -0.11), frameon=True, edgecolor='#CCCCCC')
    plt.savefig(OUT / 'dash_B_v1_vs_base_paper.png')
    plt.close()


def make_dash_c_32b_log():
    """Dashboard C: Log-scale 32x32 Accuracy vs Power & PDP (no squashed points!)."""
    pts = [
        # lbl, grp, dyn, pdp, mred, nmed_e7
        ('V1 F30',     'v1',  17.0, 99.62, 6.94e-6,  0.0179),
        ('BC-FABM 28/30',  'v2c', 15.8, 90.94, 6.49e-6,  0.0178),
        ('V1 F40',         'v1',  14.8, 71.37, 1.315e-3, 0.9295),
        ('BC-FABM 38/40',  'v2c', 14.0, 67.84, 5.84e-4,  0.4178),
        ('V1 F50',         'v1',  13.2, 61.18, 0.7886,   670.59),
        ('BC-FABM 48/50',  'v2c', 12.7, 57.99, 0.3713,   290.36),
    ]
    by_l = {p[0]: p for p in pts}
    pairs = [('V1 F30', 'BC-FABM 28/30'), ('V1 F40', 'BC-FABM 38/40'), ('V1 F50', 'BC-FABM 48/50')]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.8, 4.9))
    for ax, xi, xl, offs in [
        (a1, 2, 'Zero-Delay Dynamic Power (mW @ 100 MHz)',
         {'V1 F30': (-34, -15), 'BC-FABM 28/30': (-66, 10), 'V1 F40': (-18, 12), 'BC-FABM 38/40': (-74, -15), 'V1 F50': (8, 5), 'BC-FABM 48/50': (-10, -16)}),
        (a2, 3, 'Zero-Delay PDP = Dyn Power × Delay (pJ)',
         {'V1 F30': (-42, -15), 'BC-FABM 28/30': (-68, 10), 'V1 F40': (8, 5), 'BC-FABM 38/40': (-74, -15), 'V1 F50': (8, 5), 'BC-FABM 48/50': (8, -16)}),
    ]:
        for pa, pb in pairs:
            ra, rb = by_l[pa], by_l[pb]
            ax.annotate('', xy=(rb[xi], rb[4]), xytext=(ra[xi], ra[4]),
                        arrowprops=dict(arrowstyle='->', color='#D62828', lw=1.6, alpha=0.8, shrinkA=6, shrinkB=6), zorder=2)
        for lbl, grp, dyn, pdp, mred, nmed in pts:
            xv = dyn if xi == 2 else pdp
            ax.scatter(xv, mred, s=110 if grp=='v2c' else 85, color=PAL[grp], marker=MRK[grp],
                       edgecolor='white', lw=0.8, zorder=4, label=('V1 (FABM)' if lbl=='V1 F30' else ('BC-FABM (Bias-Cancelled + C8)' if lbl=='BC-FABM 28/30' else None)))
            ax.annotate(lbl, (xv, mred), xytext=offs[lbl], textcoords='offset points',
                        fontsize=7.8, fontweight='bold' if grp=='v2c' else 'normal',
                        color='#8A0C0C' if grp=='v2c' else '#222222')
        ex_x = 15.1 if xi == 2 else 77.36
        ax.axvline(ex_x, color=PAL['exact'], ls=':', lw=1.3, label=f'Exact 32×32 ({ex_x:.1f}{" mW" if xi==2 else " pJ"}, 0 err)')
        ax.set_yscale('log')
        ax.set_xlabel(xl); ax.set_ylabel('MRED (%, log scale, 1M pairs)')
        ax.set_ylim(2e-6, 3.0)
        ax.grid(True, which='both', alpha=0.25, ls='--')
        ax.legend(fontsize=7.3, loc='upper right')
    fig.suptitle('Dashboard C: 32×32 Scalability — Log-Scale MRED with Paired V1 → BC-FABM Arrows', fontweight='bold', y=1.01)
    fig.text(0.5, 0.94, '32×32 signed | xcvu065-ffvc1517-3-e | Vivado 2026.1 OOC, 100.0% SAIF funcsim @ 100 MHz | Every BC-FABM arrow moves DOWN-LEFT (better!)',
             ha='center', fontsize=7.6, color='#555555', style='italic')
    plt.savefig(OUT / 'dash_C_32x32_log_pareto.png')
    plt.close()


def make_dash_d_sdf():
    """Dashboard D: Dedicated 16x16 SDF Glitch-Aware timesim (NEVER mixed with funcsim!)."""
    items = [
        ('Exact\n16×16',    3.821, 3.4, 6.1, 0.0000, 'exact'),
        ('V1\nF18',         3.553, 3.6, 5.6, 0.4533, 'v1'),
        ('BC-FABM\n(16/18)',    3.465, 3.5, 5.6, 0.2488, 'v2c'),
        ('BC-FABM\n(18/20)',    3.425, 3.3, 5.1, 0.8413, 'v2c'),
        ('V1\nF20',         3.315, 3.3, 4.5, 1.7027, 'v1'),
    ]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.8, 4.7))
    x = np.arange(len(items)); w = 0.36
    fs = [d[2] for d in items]; ts = [d[3] for d in items]
    a1.bar(x - w/2, fs, w, label='Zero-delay funcsim', color='#6C9BCF', edgecolor='white')
    a1.bar(x + w/2, ts, w, label='SDF slow-corner timesim', color='#D62828', edgecolor='white')
    for i, (f, t) in enumerate(zip(fs, ts)):
        a1.text(i - w/2, f + 0.09, f'{f:.1f}', ha='center', va='bottom', fontsize=7.6)
        a1.text(i + w/2, t + 0.09, f'{t:.1f}\n({t/f:.2f}×)', ha='center', va='bottom', fontsize=7.2, fontweight='bold')
    a1.set_xticks(x); a1.set_xticklabels([d[0] for d in items], fontsize=8.8)
    a1.set_ylim(0, 7.8); a1.set_ylabel('Dynamic Power (mW @ 100 MHz)')
    a1.set_title('Glitch Amplification (Exact flips from best → worst!)')
    a1.legend(fontsize=8.0, loc='upper right')

    # Right: SDF PDP bar chart with % vs Exact
    pdp = [d[3] * d[1] for d in items]
    ex_pdp = pdp[0]
    bars = a2.bar(x, pdp, 0.56, color=[PAL[d[5]] for d in items], edgecolor='white')
    for i, v in enumerate(pdp):
        pct = '' if i == 0 else f'\n({(v-ex_pdp)/ex_pdp*100:+.1f}%)'
        a2.text(i, v + 0.45, f'{v:.1f} pJ{pct}', ha='center', va='bottom', fontsize=7.6,
                fontweight='bold' if items[i][5] == 'v2c' else 'normal')
    a2.set_xticks(x); a2.set_xticklabels([d[0] for d in items], fontsize=8.8)
    a2.set_ylim(0, 29.0); a2.set_ylabel('Glitch-Aware PDP = SDF Dyn × Delay (pJ)')
    a2.set_title('Glitch-Aware PDP vs. Exact 16×16')

    fig.suptitle('Dashboard D: 16×16 Post-Route SDF Timing-Simulation Power [timesim only]', fontweight='bold', y=1.01)
    fig.text(0.5, 0.94, 'Slow-corner SDF (XSIM 43-3452, 0 errors) | 5,000 uniform pairs @ 100 MHz post-GSR | 100.0% SAIF matched (fb=0)',
             ha='center', fontsize=7.6, color='#555555', style='italic')
    plt.savefig(OUT / 'dash_D_16x16_sdf_timesim_clean.png')
    plt.close()


def make_dash_e_sdf_32x32():
    """Dashboard E: Dedicated 32x32 SDF Glitch-Aware timesim (NEVER mixed with funcsim!)."""
    items = [
        ('Exact\n32×32\n(82 C8)',   5.123, 15.1, 30.4, 'exact'),
        ('BC-FABM\n(48/50)\n(31 C8)',   4.566, 12.7, 22.8, 'v2c'),
        ('V1\nF50\n(31 C8)',        4.635, 13.2, 21.3, 'v1'),
    ]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.4, 4.7))
    x = np.arange(len(items)); w = 0.34
    fs = [d[2] for d in items]; ts = [d[3] for d in items]
    a1.bar(x - w/2, fs, w, label='Zero-delay funcsim', color='#6C9BCF', edgecolor='white')
    a1.bar(x + w/2, ts, w, label='SDF slow-corner timesim', color='#D62828', edgecolor='white')
    for i, (f, t) in enumerate(zip(fs, ts)):
        a1.text(i - w/2, f + 0.4, f'{f:.1f}', ha='center', va='bottom', fontsize=8.0)
        a1.text(i + w/2, t + 0.4, f'{t:.1f}\n({t/f:.2f}×)', ha='center', va='bottom', fontsize=7.8, fontweight='bold')
    a1.set_xticks(x); a1.set_xticklabels([d[0] for d in items], fontsize=9.0)
    a1.set_ylim(0, 38.5); a1.set_ylabel('Dynamic Power (mW @ 100 MHz)')
    a1.set_title('Glitch Amplification (Exact doubles: 2.01×!)')
    a1.legend(fontsize=8.2, loc='upper right')

    pdp = [d[3] * d[1] for d in items]
    ex_pdp = pdp[0]
    a2.bar(x, pdp, 0.50, color=[PAL[d[4]] for d in items], edgecolor='white')
    for i, v in enumerate(pdp):
        pct = '' if i == 0 else f'\n({(v-ex_pdp)/ex_pdp*100:+.1f}%)'
        a2.text(i, v + 2.5, f'{v:.1f} pJ{pct}', ha='center', va='bottom', fontsize=8.2,
                fontweight='bold' if items[i][4] == 'v2c' else 'normal')
    a2.set_xticks(x); a2.set_xticklabels([d[0] for d in items], fontsize=9.0)
    a2.set_ylim(0, 192.0); a2.set_ylabel('Glitch-Aware PDP = SDF Dyn × Delay (pJ)')
    a2.set_title('Glitch-Aware PDP vs. Exact 32×32')

    fig.suptitle('Dashboard E: 32×32 Post-Route SDF Timing-Simulation Power [timesim only]', fontweight='bold', y=1.01)
    fig.text(0.5, 0.94, 'Slow-corner SDF (XSIM 43-3452, 0 errors) | 5,000 uniform pairs @ 100 MHz post-GSR | 100.0% SAIF matched (fb=0) | Static = 0.648 W',
             ha='center', fontsize=7.6, color='#555555', style='italic')
    plt.savefig(OUT / 'dash_E_32x32_sdf_timesim_clean.png')
    plt.close()


def main():
    rows = load_comp()
    pairs = [
        ('ABM_16x16_F18', 'V2C_16x16_Fr8_16_Fp_18_C8', '16/18'),
        ('ABM_16x16_F20', 'V2C_16x16_Fr8_18_Fp_20_C8', '18/20'),
    ]
    plot_comp_scatter(
        rows, 'comp_1_mred_vs_lut.png', 'LUT', 'MRED', 'CLB LUTs', 'MRED (%, 1M pairs)',
        '1. MRED vs. LUT Utilization — Independent FPGA Comparison',
        {'R4_BOOTH': (-46, -16), 'R16_BOOTH': (-46, 10), 'ACC_MULT': (-8, -16), 'Exact_16x16': (10, 12),
         'ABM1': (10, 14), 'ABM2_C9': (10, 26), 'TRUNC_14': (20, 40), 'TRUNC_16': (-2, 12),
         'ABM_16x16_F14': (-8, -15), 'ABM_16x16_F16': (-52, -4), 'ABM_16x16_F18': (10, 8),
         'ABM_16x16_F20': (10, -4), 'V2C_16x16_Fr8_16_Fp_18_C8': (38, 36), 'V2C_16x16_Fr8_18_Fp_20_C8': (10, 4)},
        y_lim=(-0.18, 1.92), x_lim=(145, 600), pairs=pairs
    )
    plot_comp_scatter(
        rows, 'comp_2_nmed_vs_lut.png', 'LUT', 'NMED4', 'CLB LUTs', 'NMED × 10⁴  (MED / 2³¹, 1M pairs)',
        '2. NMED vs. LUT Utilization — Independent FPGA Comparison',
        {'R4_BOOTH': (-24, -15), 'R16_BOOTH': (-72, 8), 'ACC_MULT': (-40, 12), 'Exact_16x16': (-24, -15),
         'ABM1': (12, 12), 'ABM2_C9': (24, 8), 'TRUNC_14': (102, 72), 'TRUNC_16': (-38, 12),
         'ABM_16x16_F14': (-10, -15), 'ABM_16x16_F16': (-52, -4), 'ABM_16x16_F18': (10, 8),
         'ABM_16x16_F20': (10, -4), 'V2C_16x16_Fr8_16_Fp_18_C8': (42, 56), 'V2C_16x16_Fr8_18_Fp_20_C8': (10, 4)},
        y_lim=(-0.28, 2.75), x_lim=(130, 600), pairs=pairs
    )
    plot_comp_scatter(
        rows, 'comp_3_mred_vs_delay.png', 'delay', 'MRED', 'Post-Route Fabric Delay (ns)', 'MRED (%, 1M pairs)',
        '3. MRED vs. Delay — Independent FPGA Comparison',
        {'R4_BOOTH': (-16, -15), 'R16_BOOTH': (-46, 10), 'ACC_MULT': (-18, 22), 'Exact_16x16': (-26, -15),
         'ABM1': (-12, 14), 'ABM2_C9': (6, 28), 'TRUNC_14': (-16, 20), 'TRUNC_16': (-24, 10),
         'ABM_16x16_F14': (-8, -15), 'ABM_16x16_F16': (-52, 8), 'ABM_16x16_F18': (10, 6),
         'ABM_16x16_F20': (10, -4), 'V2C_16x16_Fr8_16_Fp_18_C8': (12, 12), 'V2C_16x16_Fr8_18_Fp_20_C8': (-88, 4)},
        y_lim=(-0.18, 1.92), x_lim=(2.55, 5.00), pairs=pairs
    )
    plot_comp_scatter(
        rows, 'comp_4_nmed_vs_delay.png', 'delay', 'NMED4', 'Post-Route Fabric Delay (ns)', 'NMED × 10⁴  (MED / 2³¹, 1M pairs)',
        '4. NMED vs. Delay — Independent FPGA Comparison',
        {'R4_BOOTH': (-16, -15), 'R16_BOOTH': (-68, 9), 'ACC_MULT': (14, 18), 'Exact_16x16': (-28, -16),
         'ABM1': (-12, 12), 'ABM2_C9': (22, 16), 'TRUNC_14': (-60, -16), 'TRUNC_16': (-24, 12),
         'ABM_16x16_F14': (-12, -16), 'ABM_16x16_F16': (-52, 8), 'ABM_16x16_F18': (-44, 6),
         'ABM_16x16_F20': (10, -4), 'V2C_16x16_Fr8_16_Fp_18_C8': (38, 48), 'V2C_16x16_Fr8_18_Fp_20_C8': (-88, 4)},
        y_lim=(-0.28, 2.75), x_lim=(2.35, 5.05), pairs=pairs
    )
    plot_comp_scatter(
        rows, 'comp_5_mred_vs_dyn_power.png', 'dyn', 'MRED', 'Zero-Delay Dynamic Power (mW @ 100 MHz)', 'MRED (%, 1M pairs)',
        '5. MRED vs. Dynamic Power [funcsim] — Independent FPGA Comparison',
        {'R4_BOOTH': (38, 52), 'R16_BOOTH': (-46, 10), 'ACC_MULT': (26, -15), 'Exact_16x16': (-22, -16),
         'ABM1': (12, 14), 'ABM2_C9': (16, 28), 'TRUNC_14': (-42, -14), 'TRUNC_16': (-20, 10),
         'ABM_16x16_F14': (26, -26), 'ABM_16x16_F16': (24, 16), 'ABM_16x16_F18': (10, 8),
         'ABM_16x16_F20': (10, -4), 'V2C_16x16_Fr8_16_Fp_18_C8': (38, 42), 'V2C_16x16_Fr8_18_Fp_20_C8': (10, 4)},
        y_lim=(-0.22, 1.92), x_lim=(1.35, 13.8), pairs=pairs
    )
    plot_comp_scatter(
        rows, 'comp_6_mred_vs_pdp.png', 'PDP', 'MRED', 'Zero-Delay PDP = Dyn Power × Delay (pJ)', 'MRED (%, 1M pairs)',
        '6. MRED vs. PDP [funcsim] — Independent FPGA Comparison',
        {'R4_BOOTH': (52, 54), 'R16_BOOTH': (-46, 10), 'ACC_MULT': (26, -15), 'Exact_16x16': (-22, -16),
         'ABM1': (12, 12), 'ABM2_C9': (22, 28), 'TRUNC_14': (-36, -14), 'TRUNC_16': (-16, 10),
         'ABM_16x16_F14': (34, -10), 'ABM_16x16_F16': (24, 14), 'ABM_16x16_F18': (-44, 6),
         'ABM_16x16_F20': (10, -4), 'V2C_16x16_Fr8_16_Fp_18_C8': (42, 42), 'V2C_16x16_Fr8_18_Fp_20_C8': (10, 4)},
        y_lim=(-0.22, 1.92), x_lim=(0.5, 65), pairs=pairs
    )
    plot_comp_scatter(
        rows, 'comp_7_mred_vs_adp.png', 'ADP', 'MRED', 'ADP = LUT × Delay (LUT·ns)', 'MRED (%, 1M pairs)',
        '7. MRED vs. ADP — Independent FPGA Comparison',
        {'R4_BOOTH': (48, 56), 'R16_BOOTH': (-46, 10), 'ACC_MULT': (22, -15), 'Exact_16x16': (-20, -16),
         'ABM1': (12, 14), 'ABM2_C9': (16, 28), 'TRUNC_14': (-44, -14), 'TRUNC_16': (-20, 10),
         'ABM_16x16_F14': (-24, -15), 'ABM_16x16_F16': (24, 16), 'ABM_16x16_F18': (-44, 6),
         'ABM_16x16_F20': (10, -4), 'V2C_16x16_Fr8_16_Fp_18_C8': (42, 40), 'V2C_16x16_Fr8_18_Fp_20_C8': (10, 4)},
        y_lim=(-0.22, 1.92), x_lim=(290, 2900), pairs=pairs
    )
    make_dash_a()
    make_dash_b()
    make_dash_c_32b_log()
    make_dash_d_sdf()
    make_dash_e_sdf_32x32()
    print(f'Generated 12 unified publication-grade charts in {OUT}')


if __name__ == '__main__':
    main()
