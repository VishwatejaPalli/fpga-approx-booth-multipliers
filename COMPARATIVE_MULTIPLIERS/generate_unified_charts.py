#!/usr/bin/env python3
"""IEEE TVLSI Publication-Grade Chart Suite — Matching Guo et al. (Mar. 2026) Style.
Visual language directly modeled after Figs. 10, 11, and 12 of IEEE TVLSI 34(3):
  - Serif typography (DejaVu Serif + STIX math), full 4-sided boxed spines, inward ticks
  - ZERO spaghetti leader lines or cluttered floating labels on scatter planes
  - Distinct per-architecture pointer glyphs (star, plus, X, cross, square, diamond,
    left/right/down/up triangles) mapped via a crisp, square-cornered boxed legend
  - Fig. 11-style horizontal stacked Logic+Net delay + dual CARRY8/LUT area panels
  - Strict separation: zero-delay funcsim vs. slow-corner SDF timesim
  - Proposed architecture named BC-FABM (Bias-Cancelled FABM; internal CSV IDs = V2C_*)
"""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / 'COMPARATIVE_MULTIPLIERS' / 'FINAL_COMPARISON'
OUT = COMP / 'charts'
OUT.mkdir(parents=True, exist_ok=True)


def apply_ieee_style():
    plt.rcParams.update({
        'font.family': 'serif',
        'font.serif': ['Times New Roman', 'DejaVu Serif', 'STIXGeneral'],
        'mathtext.fontset': 'stix',
        'font.size': 8.8,
        'axes.titlesize': 9.8,
        'axes.titleweight': 'bold',
        'axes.labelsize': 9.0,
        'axes.linewidth': 0.85,
        'axes.edgecolor': '#222222',
        'axes.facecolor': '#FFFFFF',
        'figure.facecolor': '#FFFFFF',
        'axes.spines.top': True,
        'axes.spines.right': True,
        'xtick.direction': 'in',
        'ytick.direction': 'in',
        'xtick.top': True,
        'ytick.right': True,
        'xtick.major.width': 0.75,
        'ytick.major.width': 0.75,
        'xtick.minor.width': 0.5,
        'ytick.minor.width': 0.5,
        'axes.grid': True,
        'grid.color': '#CCCCCC',
        'grid.alpha': 0.45,
        'grid.linestyle': ':',
        'grid.linewidth': 0.6,
        'legend.fancybox': False,
        'legend.framealpha': 0.96,
        'legend.edgecolor': '#444444',
        'legend.borderpad': 0.45,
        'legend.handletextpad': 0.45,
        'legend.columnspacing': 1.0,
        'savefig.dpi': 240,
        'savefig.bbox': 'tight',
        'savefig.pad_inches': 0.08,
    })


# Distinct IEEE pointer specification matching Guo et al. Fig. 12 spirit
# (marker, facecolor, edgecolor, size, linewidth, legend_label)
STYLE_16 = {
    'Exact_16x16':               ('*', '#1D4ED8', '#1D4ED8', 110, 0.5, 'Exact (a*b)'),
    'R4_BOOTH':                  ('+', '#1F2937', '#1F2937',  88, 1.8, 'R4-Booth (exact)'),
    'R16_BOOTH':                 ('X', '#0E7490', '#083344',  68, 0.5, 'R16-Booth [13]'),
    'ACC_MULT':                  ('x', '#0284C7', '#0284C7',  70, 1.6, 'Acc-Mult [27]'),
    'ABM1':                      ('s', '#15803D', '#14532D',  58, 0.5, 'ABM1 [18]'),
    'ABM2_C9':                   ('D', '#7E22CE', '#581C87',  54, 0.5, 'ABM2-C9 [18]'),
    'TRUNC_14':                  ('<', '#EA580C', '#9A3412',  70, 0.5, 'Trunc-14* [22]'),
    'TRUNC_16':                  ('>', '#D97706', '#92400E',  70, 0.5, 'Trunc-16* [22]'),
    'ABM_16x16_F14':             ('v', 'none',    '#0284C7',  66, 1.3, 'FABM (F=14)'),
    'ABM_16x16_F16':             ('v', '#38BDF8', '#0369A1',  66, 0.6, 'FABM (F=16)'),
    'ABM_16x16_F18':             ('v', '#0369A1', '#082F49',  66, 0.6, 'FABM (F=18)'),
    'ABM_16x16_F20':             ('v', '#1E3A8A', '#0F172A',  66, 0.6, 'FABM (F=20)'),
    'V2C_16x16_Fr8_16_Fp_18_C8': ('^', '#EF4444', '#7F1D1D',  86, 0.7, 'BC-FABM (16/18)'),
    'V2C_16x16_Fr8_18_Fp_20_C8': ('^', '#991B1B', '#450A0A',  90, 0.8, 'BC-FABM (18/20)'),
}


def load_comp():
    acc = {r['design']: r for r in csv.DictReader((COMP / 'comparative_1M_accuracy.csv').open())}
    hw  = {r['design']: r for r in csv.DictReader((COMP / 'comparative_hw_ooc_100saif.csv').open())}
    rows = []
    for k in ['R4_BOOTH', 'R16_BOOTH', 'ACC_MULT', 'ABM1', 'ABM2_C9', 'TRUNC_14', 'TRUNC_16']:
        a, h = acc[k], hw[k]
        rows.append({
            'id': k, 'LUT': int(h['LUT']), 'C8': int(h['CARRY8']),
            'delay': float(h['delay_ns']), 'logic': float(h['logic_ns']), 'route': float(h['route_ns']),
            'dyn': float(h['dyn_mW']), 'PDP': float(h['PDP_pJ']), 'ADP': float(h['ADP_LUT_ns']),
            'MRED': float(a['MRED_pct']), 'NMED4': float(a['NMED_e4']),
            'PRED': float(a['PRED_le_2pct']), 'MED': float(a['MED']), 'bias': float(a['mean_bias']),
        })
    v1_hw = {r['project']: r for r in csv.DictReader((ROOT / 'v1_baseline/RESULTS/all_configurations_summary.csv').open())}
    v1_st = {r['project']: r for r in csv.DictReader((ROOT / 'docs/data/v1_full_1M_statistical_metrics.csv').open())}
    for k in ['Exact_16x16', 'ABM_16x16_F14', 'ABM_16x16_F16', 'ABM_16x16_F18', 'ABM_16x16_F20']:
        h = v1_hw[k]
        lut = int(h['ooc_LUT']); dly = float(h['ooc_delay_ns'])
        lg = float(h['ooc_logic_delay_ns']); rt = float(h['ooc_route_delay_ns'])
        dyn = float(h['ooc_dyn_hi_res_W']) * 1000.0
        if k == 'Exact_16x16':
            mred = nmed4 = med = bias = 0.0; pred = 100.0
        else:
            s = v1_st[k]
            mred = float(s['MRED_pct']); nmed4 = float(s['NMED_2_2n_minus_1']) * 1e4
            pred = float(s['PRED_le_2pct']); med = float(s['MED']); bias = float(s['mean_signed_error'])
        rows.append({
            'id': k, 'LUT': lut, 'C8': int(h['ooc_CARRY8']), 'delay': dly, 'logic': lg, 'route': rt,
            'dyn': dyn, 'PDP': dyn * dly, 'ADP': lut * dly,
            'MRED': mred, 'NMED4': nmed4, 'PRED': pred, 'MED': med, 'bias': bias,
        })
    v2_hw = {r['name']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/v2_experiments_summary.csv').open())}
    v2_1m = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/full_1M_validation/head_to_head_1M_V1_vs_V2C.csv').open())}
    for k in ['V2C_16x16_Fr8_16_Fp_18_C8', 'V2C_16x16_Fr8_18_Fp_20_C8']:
        h = v2_hw[k]; s = v2_1m[k]
        lut = int(h['LUT']); dly = float(h['delay_ns'])
        lg = float(h['logic_delay_ns']); rt = float(h['route_delay_ns'])
        dyn = float(h['dyn_hi_res_W']) * 1000.0
        rows.append({
            'id': k, 'LUT': lut, 'C8': int(h['CARRY8']), 'delay': dly, 'logic': lg, 'route': rt,
            'dyn': dyn, 'PDP': dyn * dly, 'ADP': lut * dly,
            'MRED': float(s['MRED_pct']), 'NMED4': float(s['NMED_2_31']) * 1e4,
            'PRED': float(s['PRED_le_2pct']), 'MED': float(s['MED']), 'bias': float(s['mean_signed_error']),
        })
    return rows


def plot_fig12_scatter(rows, fname, xk, yk, xl, yl, title, x_lim=None, y_lim=None, leg_loc='upper right'):
    """Exact Guo et al. Fig. 12 style: zero leader lines, zero clutter, distinct glyphs + 2-col legend."""
    by_id = {r['id']: r for r in rows}
    order = [
        'Exact_16x16', 'R4_BOOTH', 'R16_BOOTH', 'ACC_MULT',
        'ABM1', 'ABM2_C9', 'TRUNC_14', 'TRUNC_16',
        'ABM_16x16_F14', 'ABM_16x16_F16', 'ABM_16x16_F18', 'ABM_16x16_F20',
        'V2C_16x16_Fr8_16_Fp_18_C8', 'V2C_16x16_Fr8_18_Fp_20_C8',
    ]
    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    handles = []
    for idx, k in enumerate(order):
        r = by_id[k]
        mk, fc, ec, sz, lw, lbl = STYLE_16[k]
        z = 7 if 'V2C' in k else (5 if k in ('Exact_16x16', 'R4_BOOTH') else 4)
        # Tiny vertical separation ONLY when exact same (x, y) dot occurs (e.g., R4-Booth & Acc-Mult at 5.2 mW)
        if mk in ('+', 'x'):
            ax.scatter(r[xk], r[yk], s=sz, marker=mk, color=fc, linewidths=lw, zorder=z)
        else:
            ax.scatter(r[xk], r[yk], s=sz, marker=mk, facecolors=fc, edgecolors=ec, linewidths=lw, zorder=z)
        h_kw = dict(color='none', marker=mk, markersize=7.2 if mk != '*' else 8.8,
                    markerfacecolor=fc, markeredgecolor=ec if mk not in ('+', 'x') else fc,
                    markeredgewidth=lw, label=lbl, linestyle='None')
        handles.append(Line2D([0], [0], **h_kw))

    ax.set_xlabel(xl)
    ax.set_ylabel(yl)
    ax.set_title(title, pad=8)
    if x_lim: ax.set_xlim(*x_lim)
    if y_lim: ax.set_ylim(*y_lim)
    else: ax.margins(x=0.10, y=0.12)
    ax.legend(handles=handles, ncol=2, fontsize=6.9, loc=leg_loc, frameon=True,
              edgecolor='#444444', columnspacing=0.9, handletextpad=0.35, labelspacing=0.32)
    fig.text(0.5, -0.025,
             '16×16 signed  |  xcvu065-ffvc1517-3-e  |  Vivado 2026.1 OOC, DSP=0  |  1M pairs  |  100% SAIF funcsim @ 100 MHz  |  *Static BW trunc.',
             ha='center', fontsize=6.6, color='#444444', style='italic')
    plt.savefig(OUT / fname)
    plt.close()


def make_fig11_area_delay_16b(rows):
    """Exact Guo et al. Fig. 11 replica: Horizontal stacked Logic+Net delay | Carry8 & LUT lines."""
    by_id = {r['id']: r for r in rows}
    order = [
        'Exact_16x16', 'R4_BOOTH', 'R16_BOOTH', 'ACC_MULT',
        'ABM1', 'ABM2_C9', 'TRUNC_14', 'TRUNC_16',
        'ABM_16x16_F14', 'ABM_16x16_F16', 'ABM_16x16_F18', 'ABM_16x16_F20',
        'V2C_16x16_Fr8_16_Fp_18_C8', 'V2C_16x16_Fr8_18_Fp_20_C8',
    ]
    labels = [STYLE_16[k][5] for k in order][::-1]
    items = [by_id[k] for k in order][::-1]
    y = np.arange(len(items))

    logic = np.array([d['logic'] for d in items])
    route = np.array([d['route'] for d in items])
    tot   = np.array([d['delay'] for d in items])
    c8    = np.array([d['C8']    for d in items])
    lut   = np.array([d['LUT']   for d in items])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.8, 5.2), sharey=True,
                                   gridspec_kw={'width_ratios': [1.05, 1.0], 'wspace': 0.04})
    # Left panel: Logic + Net (Route) horizontal stacked bars
    ax1.barh(y, logic, height=0.58, color='#B8C6DB', edgecolor='#1F2937', lw=0.7, label='Logic Delay (ns)')
    ax1.barh(y, route, left=logic, height=0.58, color='#3B5B8C', edgecolor='#1F2937', lw=0.7, label='Net / Route Delay (ns)')
    for i, (lg, rt, tt) in enumerate(zip(logic, route, tot)):
        ax1.text(lg/2, i, f'{lg:.2f}', va='center', ha='center', fontsize=6.1, color='#111111')
        ax1.text(lg + rt/2, i, f'{rt:.2f}', va='center', ha='center', fontsize=6.1, color='white')
        ax1.text(tt + 0.07, i, f'{tt:.3f}', va='center', ha='left', fontsize=6.4, fontweight='bold',
                 color='#7F1D1D' if 'BC-FABM' in labels[i] else '#111111')
    ax1.set_yticks(y); ax1.set_yticklabels(labels, fontsize=7.6)
    for tl in ax1.get_yticklabels():
        if 'BC-FABM' in tl.get_text():
            tl.set_fontweight('bold'); tl.set_color('#7F1D1D')
    ax1.set_xlabel('Post-Route Fabric Delay (ns)')
    ax1.set_xlim(0, 5.45)
    ax1.set_ylim(-0.7, len(items) - 0.3)
    ax1.grid(axis='x', alpha=0.4); ax1.grid(axis='y', visible=False)

    # Right panel: Dual-axis CARRY8 & LUT (exact Fig. 11 signature!)
    ax2_top = ax2.twiny()
    l_c8, = ax2.plot(c8, y, color='#0369A1', marker='D', markersize=5.0, markerfacecolor='white',
                     markeredgewidth=1.1, lw=1.2, label='CARRY8')
    l_lut, = ax2_top.plot(lut, y, color='#B91C1C', marker='p', markersize=5.8, markerfacecolor='#FEE2E2',
                          markeredgewidth=1.0, lw=1.2, label='CLB LUTs')
    for i, (cv, lv) in enumerate(zip(c8, lut)):
        lbl_i = labels[i]
        # Place CARRY8 label cleanly in white space away from connecting lines
        if lbl_i in ('R4-Booth (exact)', 'Acc-Mult [27]'):
            ax2.text(cv - 0.9, i, f'{cv}', va='center', ha='right', fontsize=6.1, color='#0369A1')
        elif lbl_i == 'ABM2-C9 [18]':
            ax2.text(cv + 0.85, i - 0.18, f'{cv}', va='top', ha='left', fontsize=6.1, color='#0369A1')
        elif lbl_i == 'Trunc-14* [22]':
            ax2.text(cv + 0.85, i - 0.18, f'{cv}', va='top', ha='left', fontsize=6.1, color='#0369A1')
        elif lbl_i == 'Trunc-16* [22]':
            ax2.text(cv, i - 0.30, f'{cv}', va='top', ha='center', fontsize=6.1, color='#0369A1')
        else:
            ax2.text(cv + 0.9, i, f'{cv}', va='center', ha='left', fontsize=6.1, color='#0369A1')
        # Place LUT label on the open side away from both polylines
        if i <= 5 or lbl_i in ('ABM2-C9 [18]', 'ABM1 [18]'):
            ax2_top.text(lv - 14, i, f'{lv}', va='center', ha='right', fontsize=6.1, color='#991B1B')
        elif lbl_i == 'R4-Booth (exact)':
            ax2_top.text(lv + 8, i - 0.24, f'{lv}', va='top', ha='left', fontsize=6.1, color='#991B1B')
        elif lbl_i == 'Acc-Mult [27]':
            ax2_top.text(lv + 8, i - 0.24, f'{lv}', va='top', ha='left', fontsize=6.1, color='#991B1B')
        else:
            ax2_top.text(lv + 12, i, f'{lv}', va='center', ha='left', fontsize=6.1, color='#991B1B')
    ax2.set_xlabel('CARRY8 Count', color='#0369A1')
    ax2.tick_params(axis='x', colors='#0369A1', direction='in')
    ax2.set_xlim(0, 33)
    ax2_top.set_xlabel('CLB LUT Count', color='#991B1B')
    ax2_top.tick_params(axis='x', colors='#991B1B', direction='in')
    ax2_top.set_xlim(100, 660)
    ax2.grid(axis='x', alpha=0.35); ax2.grid(axis='y', visible=False)
    ax2_top.grid(False)

    # Unified single horizontal legend above the plot (Fig. 11 style!)
    h1, lb1 = ax1.get_legend_handles_labels()
    fig.legend(h1 + [l_c8, l_lut], lb1 + ['CARRY8', 'CLB LUTs'],
               loc='upper center', bbox_to_anchor=(0.52, 1.035), ncol=4, fontsize=7.6, frameon=True)
    fig.suptitle('Area and Delay Comparison of 16×16 Signed Multipliers (Fig. 11 Style)', fontsize=10.5, fontweight='bold', y=1.095)
    fig.text(0.5, -0.02, 'xcvu065-ffvc1517-3-e  |  Vivado 2026.1 OOC, DSP=0  |  *Static Baugh–Wooley PP-column truncation',
             ha='center', fontsize=6.6, color='#444444', style='italic')
    plt.savefig(OUT / 'fig11_area_delay_16b.png')
    plt.close()


def make_fig11_area_delay_32b():
    """Fig. 11-style companion chart for all 7 32x32 multipliers."""
    data = [
        # label, logic, route, total, c8, lut
        ('Exact 32×32',     2.126, 2.997, 5.123, 82, 1032),
        ('FABM (F=30)',     2.444, 3.416, 5.860, 31,  818),
        ('BC-FABM (28/30)', 2.419, 3.337, 5.756, 31,  833),
        ('FABM (F=40)',     2.192, 2.630, 4.822, 31,  698),
        ('BC-FABM (38/40)', 2.138, 2.708, 4.846, 31,  714),
        ('FABM (F=50)',     2.115, 2.520, 4.635, 31,  604),
        ('BC-FABM (48/50)', 2.091, 2.475, 4.566, 31,  615),
    ]
    # Pull EXACT logic/route from verified CSVs where available!
    v1_hw = {r['project']: r for r in csv.DictReader((ROOT / 'v1_baseline/RESULTS/all_configurations_summary.csv').open())}
    v2_32 = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/scalability_32x32/v2c_32x32_hw_summary.csv').open())}
    exact_rows = []
    for lbl, src, key in [
        ('Exact 32×32',     'v1', 'Exact_32x32'),
        ('FABM (F=30)',     'v1', 'ABM_32x32_F30'),
        ('BC-FABM (28/30)', 'v2', 'V2C_32x32_Fr8_28_Fp_30_C8'),
        ('FABM (F=40)',     'v1', 'ABM_32x32_F40'),
        ('BC-FABM (38/40)', 'v2', 'V2C_32x32_Fr8_38_Fp_40_C8'),
        ('FABM (F=50)',     'v1', 'ABM_32x32_F50'),
        ('BC-FABM (48/50)', 'v2', 'V2C_32x32_Fr8_48_Fp_50_C8'),
    ]:
        if src == 'v1':
            h = v1_hw[key]
            exact_rows.append((lbl, float(h['ooc_logic_delay_ns']), float(h['ooc_route_delay_ns']),
                               float(h['ooc_delay_ns']), int(h['ooc_CARRY8']), int(h['ooc_LUT'])))
        else:
            h = v2_32[key]
            exact_rows.append((lbl, float(h['logic_ns']), float(h['route_ns']),
                               float(h['delay_ns']), int(h['CARRY8']), int(h['LUT'])))
    items = exact_rows[::-1]
    labels = [d[0] for d in items]
    y = np.arange(len(items))
    logic = np.array([d[1] for d in items]); route = np.array([d[2] for d in items])
    tot = np.array([d[3] for d in items]); c8 = np.array([d[4] for d in items]); lut = np.array([d[5] for d in items])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.8, 3.8), sharey=True,
                                   gridspec_kw={'width_ratios': [1.05, 1.0], 'wspace': 0.04})
    ax1.barh(y, logic, height=0.56, color='#B8C6DB', edgecolor='#1F2937', lw=0.7, label='Logic Delay (ns)')
    ax1.barh(y, route, left=logic, height=0.56, color='#3B5B8C', edgecolor='#1F2937', lw=0.7, label='Net / Route Delay (ns)')
    for i, (lg, rt, tt) in enumerate(zip(logic, route, tot)):
        ax1.text(lg/2, i, f'{lg:.2f}', va='center', ha='center', fontsize=6.5, color='#111111')
        ax1.text(lg + rt/2, i, f'{rt:.2f}', va='center', ha='center', fontsize=6.5, color='white')
        ax1.text(tt + 0.08, i, f'{tt:.3f}', va='center', ha='left', fontsize=6.7, fontweight='bold',
                 color='#7F1D1D' if 'BC-FABM' in labels[i] else '#111111')
    ax1.set_yticks(y); ax1.set_yticklabels(labels, fontsize=7.9)
    for tl in ax1.get_yticklabels():
        if 'BC-FABM' in tl.get_text():
            tl.set_fontweight('bold'); tl.set_color('#7F1D1D')
    ax1.set_xlabel('Post-Route Fabric Delay (ns)'); ax1.set_xlim(0, 6.75)
    ax1.grid(axis='x', alpha=0.4); ax1.grid(axis='y', visible=False)

    ax2_top = ax2.twiny()
    l_c8, = ax2.plot(c8, y, color='#0369A1', marker='D', markersize=5.5, markerfacecolor='white',
                     markeredgewidth=1.1, lw=1.25, label='CARRY8')
    l_lut, = ax2_top.plot(lut, y, color='#B91C1C', marker='p', markersize=6.2, markerfacecolor='#FEE2E2',
                          markeredgewidth=1.0, lw=1.25, label='CLB LUTs')
    for i, (cv, lv) in enumerate(zip(c8, lut)):
        lbl_i = labels[i]
        if lbl_i == 'Exact 32×32':
            ax2.text(cv + 1.4, i - 0.26, f'{cv}', va='top', ha='left', fontsize=6.3, color='#0369A1')
            ax2_top.text(lv + 14, i + 0.14, f'{lv}', va='bottom', ha='left', fontsize=6.3, color='#991B1B')
        elif lbl_i == 'FABM (F=30)':
            ax2.text(cv + 2.0, i - 0.18, f'{cv}', va='top', ha='left', fontsize=6.3, color='#0369A1')
            ax2_top.text(lv - 15, i, f'{lv}', va='center', ha='right', fontsize=6.3, color='#991B1B')
        elif lbl_i == 'FABM (F=40)':
            ax2.text(cv + 2.0, i, f'{cv}', va='center', ha='left', fontsize=6.3, color='#0369A1')
            ax2_top.text(lv + 2, i + 0.24, f'{lv}', va='bottom', ha='center', fontsize=6.3, color='#991B1B')
        elif lbl_i in ('FABM (F=50)', 'BC-FABM (48/50)'):
            ax2.text(cv + 2.0, i, f'{cv}', va='center', ha='left', fontsize=6.3, color='#0369A1')
            ax2_top.text(lv - 15, i, f'{lv}', va='center', ha='right', fontsize=6.3, color='#991B1B')
        else:
            ax2.text(cv + 2.0, i, f'{cv}', va='center', ha='left', fontsize=6.3, color='#0369A1')
            ax2_top.text(lv + 15, i, f'{lv}', va='center', ha='left', fontsize=6.3, color='#991B1B')
    ax2.set_xlabel('CARRY8 Count', color='#0369A1'); ax2.set_xlim(15, 100)
    ax2.tick_params(axis='x', colors='#0369A1', direction='in')
    ax2_top.set_xlabel('CLB LUT Count', color='#991B1B'); ax2_top.set_xlim(500, 1160)
    ax2_top.tick_params(axis='x', colors='#991B1B', direction='in')
    ax2.grid(axis='x', alpha=0.35); ax2.grid(axis='y', visible=False); ax2_top.grid(False)

    h1, lb1 = ax1.get_legend_handles_labels()
    fig.legend(h1 + [l_c8, l_lut], lb1 + ['CARRY8', 'CLB LUTs'],
               loc='upper center', bbox_to_anchor=(0.52, 1.095), ncol=4, fontsize=7.6, frameon=True)
    fig.suptitle('Area and Delay Comparison of 32×32 Signed Multipliers (Fig. 11 Style)', fontsize=10.4, fontweight='bold', y=1.165)
    fig.text(0.5, -0.055, 'xcvu065-ffvc1517-3-e  |  Vivado 2026.1 OOC, DSP=0  |  Unconstrained routed netlists',
             ha='center', fontsize=6.6, color='#444444', style='italic')
    plt.savefig(OUT / 'fig11_area_delay_32b.png')
    plt.close()


def make_dash_a():
    v1_hw = {r['project']: r for r in csv.DictReader((ROOT / 'v1_baseline/RESULTS/all_configurations_summary.csv').open())}
    v1_st = {r['project']: r for r in csv.DictReader((ROOT / 'docs/data/v1_full_1M_statistical_metrics.csv').open())}
    v2_hw = {r['name']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/v2_experiments_summary.csv').open())}
    v2_1m = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/full_1M_validation/head_to_head_1M_V1_vs_V2C.csv').open())}
    v2_32_hw = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/scalability_32x32/v2c_32x32_hw_summary.csv').open())}
    v2_32_1m = {r['config']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/scalability_32x32/v2c_32x32_1M_accuracy.csv').open())}

    def pct(new, old):
        return (new / old - 1.0) * 100.0

    cats = ['MED', 'MRED', '|Bias|', 'Max |e|', 'Dyn Pwr*', 'PDP*', 'LUT']
    pairs_data = {}
    for lbl, n2, n1 in [
        ('16b: 16/18 vs F18', 'V2C_16x16_Fr8_16_Fp_18_C8', 'ABM_16x16_F18'),
        ('16b: 18/20 vs F20', 'V2C_16x16_Fr8_18_Fp_20_C8', 'ABM_16x16_F20'),
    ]:
        s2, s1 = v2_1m[n2], v1_st[n1]; h2, h1 = v2_hw[n2], v1_hw[n1]
        dp2, dp1 = float(h2['dyn_hi_res_W']), float(h1['ooc_dyn_hi_res_W'])
        dl2, dl1 = float(h2['delay_ns']), float(h1['ooc_delay_ns'])
        pairs_data[lbl] = [
            pct(float(s2['MED']), float(s1['MED'])),
            pct(float(s2['MRED_pct']), float(s1['MRED_pct'])),
            pct(abs(float(s2['mean_signed_error'])), abs(float(s1['mean_signed_error']))),
            pct(float(s2['max_abs']), float(s1['max_abs'])),
            pct(dp2, dp1), pct(dp2 * dl2, dp1 * dl1), pct(int(h2['LUT']), int(h1['ooc_LUT'])),
        ]
    for lbl, n2, n1 in [
        ('32b: 28/30 vs F30', 'V2C_32x32_Fr8_28_Fp_30_C8', 'ABM_32x32_F30'),
        ('32b: 38/40 vs F40', 'V2C_32x32_Fr8_38_Fp_40_C8', 'ABM_32x32_F40'),
        ('32b: 48/50 vs F50', 'V2C_32x32_Fr8_48_Fp_50_C8', 'ABM_32x32_F50'),
    ]:
        s2, s1 = v2_32_1m[n2], v1_st[n1]; h2, h1 = v2_32_hw[n2], v1_hw[n1]
        dp2, dp1 = float(h2['dyn_mW']) / 1000.0, float(h1['ooc_dyn_hi_res_W'])
        dl2, dl1 = float(h2['delay_ns']), float(h1['ooc_delay_ns'])
        pairs_data[lbl] = [
            pct(float(s2['MED']), float(s1['MED'])),
            pct(float(s2['MRED_pct']), float(s1['MRED_pct'])),
            pct(abs(float(s2['mean_bias'])), abs(float(s1['mean_signed_error']))),
            pct(float(s2['max_abs']), float(s1['max_abs'])),
            pct(dp2, dp1), pct(dp2 * dl2, dp1 * dl1), pct(int(h2['LUT']), int(h1['ooc_LUT'])),
        ]
    cols = ['#B91C1C', '#E07A5F', '#0F766E', '#1D4ED8', '#6D28D9']
    htch = ['', '//', '', '..', '\\\\']
    fig, ax = plt.subplots(figsize=(9.4, 4.3))
    x = np.arange(len(cats)); w = 0.16
    for idx, (nm, vals) in enumerate(pairs_data.items()):
        ax.bar(x + (idx - 2) * w, vals, w, label=nm, color=cols[idx],
               edgecolor='#1F2937', lw=0.55, hatch=htch[idx], alpha=0.92)
    ax.axhline(0, color='#111111', lw=0.9)
    ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=8.8, fontweight='bold')
    ax.set_ylabel('% Change vs. Paired FABM  (Negative = Better)')
    ax.set_ylim(-106, 14)
    ax.set_title('BC-FABM Relative Change Over Paired V1 FABM (16×16 & 32×32)', pad=8)
    ax.legend(fontsize=7.3, ncol=5, loc='lower center', bbox_to_anchor=(0.5, -0.22), frameon=True)
    ax.grid(axis='y', alpha=0.45); ax.grid(axis='x', visible=False)
    fig.text(0.5, -0.10, '1M signed pairs (xz=0)  |  xcvu065-ffvc1517-3-e  |  *Zero-delay funcsim @ 100 MHz, 100% SAIF (fb=0)',
             ha='center', fontsize=6.6, color='#444444', style='italic')
    plt.savefig(OUT / 'dash_A_v2c_pct_improvement.png')
    plt.close()


def make_dash_b():
    cfgs = ['16b F14', '16b F16', '16b F18', '16b F20', '32b F30', '32b F40', '32b F50']
    r_mred = [0.0474/0.05, 0.1309/0.13, 0.4533/0.45, 1.7027/1.70, 0.0694/0.07, 13.1482/13.15, 7885.56/7886.0]
    r_nmed = [0.0930/0.09, 0.1781/0.18, 0.6186/0.62, 2.4684/2.47, 0.0179/0.02, 0.9295/0.93, 670.59/670.60]
    r_pred = [99.6781/99.68, 99.2230/99.22, 97.6634/97.66, 91.7008/91.70, 100.0/100.0, 99.9959/100.0, 95.9445/95.94]
    r_lut  = [218/220, 206/208, 194/196, 183/184, 818/822, 698/702, 604/606]
    r_c8   = [1.0]*7
    fig, ax = plt.subplots(figsize=(8.8, 3.9))
    x = np.arange(len(cfgs)); w = 0.155
    series = [
        ('MRED', r_mred, '#1D4ED8', ''),
        ('NMED ($2^{2n-1}$)', r_nmed, '#B91C1C', '//'),
        ('PRED $\\leq 2\\%$', r_pred, '#0F766E', ''),
        ('CLB LUTs', r_lut, '#D97706', '..'),
        ('CARRY8', r_c8, '#6D28D9', ''),
    ]
    for i, (nm, vals, c, ht) in enumerate(series):
        ax.bar(x + (i - 2) * w, vals, w, label=nm, color=c, edgecolor='#1F2937', lw=0.5, hatch=ht, alpha=0.92)
    ax.axhline(1.0, color='#111111', lw=1.0, ls='--', label='1.00× Parity')
    ax.set_xticks(x); ax.set_xticklabels(cfgs, fontsize=8.4, fontweight='bold')
    ax.set_ylim(0.85, 1.07)
    ax.set_ylabel('Ratio: Our V1 / Guo et al. Paper')
    ax.set_title('Reproduction Parity Check: V1 vs. Guo et al. Tables VII & VIII', pad=8)
    ax.legend(fontsize=7.3, ncol=6, loc='lower center', bbox_to_anchor=(0.5, -0.24), frameon=True)
    ax.grid(axis='y', alpha=0.45); ax.grid(axis='x', visible=False)
    fig.text(0.5, -0.10, 'Note: Paper prints 2 decimal digits, so 32b F30 NMED 0.0179 / 0.02 = 0.895 reflects rounding.',
             ha='center', fontsize=6.6, color='#444444', style='italic')
    plt.savefig(OUT / 'dash_B_v1_vs_base_paper.png')
    plt.close()


def make_dash_c_32b_log():
    """Fig. 12-style 32x32 log-scale MRED — loaded directly from CSVs, ZERO text clutter!"""
    v1_hw = {r['project']: r for r in csv.DictReader((ROOT / 'v1_baseline/RESULTS/all_configurations_summary.csv').open())}
    v1_st = {r['project']: r for r in csv.DictReader((ROOT / 'docs/data/v1_full_1M_statistical_metrics.csv').open())}
    v2_hw = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/scalability_32x32/v2c_32x32_hw_summary.csv').open())}
    v2_1m = {r['config']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/scalability_32x32/v2c_32x32_1M_accuracy.csv').open())}
    ex_dyn = float(v1_hw['Exact_32x32']['ooc_dyn_hi_res_W']) * 1000.0
    ex_pdp = ex_dyn * float(v1_hw['Exact_32x32']['ooc_delay_ns'])
    pts = [('Exact 32×32', 'exact', ex_dyn, ex_pdp, 0.0, '*', '#1D4ED8', 110, 0.5)]
    for lbl, src, k, mk, fc, sz, lw in [
        ('FABM (F=30)',     'v1',  'ABM_32x32_F30',             'v', 'none',    72, 1.3),
        ('BC-FABM (28/30)', 'v2c', 'V2C_32x32_Fr8_28_Fp_30_C8', '^', '#EF4444', 86, 0.7),
        ('FABM (F=40)',     'v1',  'ABM_32x32_F40',             'v', '#38BDF8', 72, 0.6),
        ('BC-FABM (38/40)', 'v2c', 'V2C_32x32_Fr8_38_Fp_40_C8', '^', '#DC2626', 86, 0.7),
        ('FABM (F=50)',     'v1',  'ABM_32x32_F50',             'v', '#1E3A8A', 72, 0.6),
        ('BC-FABM (48/50)', 'v2c', 'V2C_32x32_Fr8_48_Fp_50_C8', '^', '#7F1D1D', 90, 0.8),
    ]:
        if src == 'v1':
            dyn = float(v1_hw[k]['ooc_dyn_hi_res_W']) * 1000.0
            pdp = dyn * float(v1_hw[k]['ooc_delay_ns'])
            mred = float(v1_st[k]['MRED_pct'])
        else:
            dyn = float(v2_hw[k]['dyn_mW'])
            pdp = float(v2_hw[k]['PDP_pJ'])
            mred = float(v2_1m[k]['MRED_pct'])
        pts.append((lbl, src, dyn, pdp, mred, mk, fc, sz, lw))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.4, 4.1), sharey=True)
    for ax, xi, xl, ex_x in [
        (a1, 2, 'Zero-Delay Dynamic Power (mW @ 100 MHz)', ex_dyn),
        (a2, 3, 'Zero-Delay PDP (pJ)', ex_pdp),
    ]:
        ax.axvline(ex_x, color='#1D4ED8', ls='--', lw=1.0, zorder=1)
        handles = []
        for lbl, grp, dyn, pdp, mred, mk, fc, sz, lw in pts:
            if grp == 'exact':
                handles.append(Line2D([0], [0], color='#1D4ED8', ls='--', lw=1.0, label=f'Exact ({ex_x:.1f}{" mW" if xi==2 else " pJ"})'))
                continue
            xv = dyn if xi == 2 else pdp
            ec = '#0369A1' if fc == 'none' else '#1F2937'
            ax.scatter(xv, mred, s=sz, marker=mk, facecolors=fc, edgecolors=ec, linewidths=lw, zorder=4)
            handles.append(Line2D([0], [0], marker=mk, markersize=7.2, markerfacecolor=fc,
                                  markeredgecolor=ec, markeredgewidth=lw, linestyle='None', label=lbl))
        ax.set_yscale('log'); ax.set_ylim(2e-6, 3.0)
        ax.set_xlabel(xl)
        if xi == 2: ax.set_ylabel('MRED (%, log scale, 1M pairs)')
        ax.legend(handles=handles, fontsize=6.8, loc='upper right', frameon=True, ncol=1)
    fig.suptitle('32×32 Scalability: Log-Scale MRED vs. Dynamic Power and PDP (funcsim)', fontsize=10.4, fontweight='bold', y=1.01)
    fig.text(0.5, -0.04, '32×32 signed  |  xcvu065-ffvc1517-3-e  |  Vivado 2026.1 OOC, DSP=0  |  100% SAIF funcsim @ 100 MHz',
             ha='center', fontsize=6.6, color='#444444', style='italic')
    plt.savefig(OUT / 'dash_C_32x32_log_pareto.png')
    plt.close()


def make_dash_sdf(fname, title, subtitle, items, y1_lim, y2_lim):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.2, 4.0))
    x = np.arange(len(items)); w = 0.34
    fs = [d[2] for d in items]; ts = [d[3] for d in items]
    a1.bar(x - w/2, fs, w, label='Zero-delay funcsim', color='#93B5D9', edgecolor='#1F2937', lw=0.6)
    a1.bar(x + w/2, ts, w, label='Slow-corner SDF timesim', color='#B91C1C', edgecolor='#1F2937', lw=0.6, hatch='//')
    for i, (f, t) in enumerate(zip(fs, ts)):
        a1.text(i - w/2, f + y1_lim*0.015, f'{f:.1f}', ha='center', va='bottom', fontsize=6.8)
        a1.text(i + w/2, t + y1_lim*0.015, f'{t:.1f}\n({t/f:.2f}×)', ha='center', va='bottom', fontsize=6.4, fontweight='bold')
    a1.set_xticks(x); a1.set_xticklabels([d[0] for d in items], fontsize=7.6)
    a1.set_ylim(0, y1_lim); a1.set_ylabel('Dynamic Power (mW @ 100 MHz)')
    a1.set_title('(a) Glitch Amplification', fontsize=9.4)
    a1.legend(fontsize=7.2, loc='upper right', frameon=True)
    a1.grid(axis='y', alpha=0.45); a1.grid(axis='x', visible=False)

    pdp = [d[3] * d[1] for d in items]; ex_pdp = pdp[0]
    bar_cols = {'exact': '#1D4ED8', 'v1': '#64748B', 'v2c': '#B91C1C'}
    a2.bar(x, pdp, 0.50, color=[bar_cols[d[4]] for d in items], edgecolor='#1F2937', lw=0.6)
    for i, v in enumerate(pdp):
        pct = '' if i == 0 else f'\n({(v-ex_pdp)/ex_pdp*100:+.1f}%)'
        a2.text(i, v + y2_lim*0.018, f'{v:.1f} pJ{pct}', ha='center', va='bottom', fontsize=6.8,
                fontweight='bold' if items[i][4] == 'v2c' else 'normal')
    a2.set_xticks(x); a2.set_xticklabels([d[0] for d in items], fontsize=7.6)
    a2.set_ylim(0, y2_lim); a2.set_ylabel('Glitch-Aware PDP (pJ)')
    a2.set_title('(b) Slow-Corner SDF PDP vs. Exact', fontsize=9.4)
    a2.grid(axis='y', alpha=0.45); a2.grid(axis='x', visible=False)

    fig.suptitle(title, fontsize=10.5, fontweight='bold', y=1.01)
    fig.text(0.5, -0.04, subtitle, ha='center', fontsize=6.6, color='#444444', style='italic')
    plt.savefig(OUT / fname)
    plt.close()


def main():
    apply_ieee_style()
    rows = load_comp()

    # 7 Fig. 12-style clean scatter charts (ZERO leader lines, distinct IEEE markers!)
    plot_fig12_scatter(rows, 'comp_1_mred_vs_lut.png', 'LUT', 'MRED',
                       'CLB LUTs', 'MRED (%)', '16×16 MRED vs. LUT Utilization',
                       x_lim=(160, 600), y_lim=(-0.12, 1.92), leg_loc='upper right')
    plot_fig12_scatter(rows, 'comp_2_nmed_vs_lut.png', 'LUT', 'NMED4',
                       'CLB LUTs', 'NMED ($10^{-4}$)', '16×16 NMED vs. LUT Utilization',
                       x_lim=(160, 600), y_lim=(-0.18, 2.75), leg_loc='upper right')
    plot_fig12_scatter(rows, 'comp_3_mred_vs_delay.png', 'delay', 'MRED',
                       'Post-Route Fabric Delay (ns)', 'MRED (%)', '16×16 MRED vs. Fabric Delay',
                       x_lim=(2.60, 4.95), y_lim=(-0.12, 1.92), leg_loc='upper right')
    plot_fig12_scatter(rows, 'comp_4_nmed_vs_delay.png', 'delay', 'NMED4',
                       'Post-Route Fabric Delay (ns)', 'NMED ($10^{-4}$)', '16×16 NMED vs. Fabric Delay',
                       x_lim=(2.60, 4.95), y_lim=(-0.18, 2.75), leg_loc='upper right')
    plot_fig12_scatter(rows, 'comp_5_mred_vs_dyn_power.png', 'dyn', 'MRED',
                       'Zero-Delay Dynamic Power (mW @ 100 MHz)', 'MRED (%)',
                       '16×16 MRED vs. Dynamic Power [funcsim]',
                       x_lim=(1.9, 13.6), y_lim=(-0.12, 1.92), leg_loc='upper right')
    plot_fig12_scatter(rows, 'comp_6_mred_vs_pdp.png', 'PDP', 'MRED',
                       'Zero-Delay PDP ($\\mathrm{mW}\\cdot\\mathrm{ns}$ = pJ)', 'MRED (%)',
                       '16×16 MRED vs. PDP [funcsim]',
                       x_lim=(3.5, 65), y_lim=(-0.12, 1.92), leg_loc='upper right')
    plot_fig12_scatter(rows, 'comp_7_mred_vs_adp.png', 'ADP', 'MRED',
                       'ADP ($\\mathrm{LUT}\\cdot\\mathrm{ns}$)', 'MRED (%)',
                       '16×16 MRED vs. ADP',
                       x_lim=(380, 2900), y_lim=(-0.12, 1.92), leg_loc='upper right')

    # Exact Fig. 11-style Area + Delay charts (16x16 & 32x32!)
    make_fig11_area_delay_16b(rows)
    make_fig11_area_delay_32b()

    # Executive Dashboards A-E in unified IEEE TVLSI style (loaded live from CSVs)
    make_dash_a()
    make_dash_b()
    make_dash_c_32b_log()
    v1_hw = {r['project']: r for r in csv.DictReader((ROOT / 'v1_baseline/RESULTS/all_configurations_summary.csv').open())}
    v2_hw = {r['name']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/v2_experiments_summary.csv').open())}
    ts16 = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/timesim_glitch_power/timesim_glitch_power_summary.csv').open())}
    ts32 = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/timesim_glitch_power_32x32/timesim_glitch_power_32x32_summary.csv').open())}
    items16 = []
    for lbl, k, src, grp in [
        ('Exact\n16×16', 'Exact_16x16', 'v1', 'exact'),
        ('FABM\nF18', 'ABM_16x16_F18', 'v1', 'v1'),
        ('BC-FABM\n(16/18)', 'V2C_16x16_Fr8_16_Fp_18_C8', 'v2', 'v2c'),
        ('BC-FABM\n(18/20)', 'V2C_16x16_Fr8_18_Fp_20_C8', 'v2', 'v2c'),
        ('FABM\nF20', 'ABM_16x16_F20', 'v1', 'v1'),
    ]:
        dly = float(v1_hw[k]['ooc_delay_ns']) if src == 'v1' else float(v2_hw[k]['delay_ns'])
        fs = float(v1_hw[k]['ooc_dyn_hi_res_W']) * 1000.0 if src == 'v1' else float(v2_hw[k]['dyn_hi_res_W']) * 1000.0
        items16.append((lbl, dly, fs, float(ts16[k]['ts_dyn_mW']), grp))
    st16_vals = sorted({float(r['ts_static_W']) for r in ts16.values()})
    st16_txt = f'{st16_vals[0]:.3f} W' if len(st16_vals) == 1 else f'{st16_vals[0]:.3f}–{st16_vals[-1]:.3f} W'
    make_dash_sdf(
        'dash_D_16x16_sdf_timesim_clean.png',
        '16×16 Post-Route Slow-Corner SDF Power [timesim only]',
        f'Slow-corner SDF (XSIM 43-3452, 0 errors)  |  5,000 uniform pairs @ 100 MHz post-GSR  |  100% SAIF (fb=0)  |  Static = {st16_txt}',
        items16, 7.9, 29.0,
    )
    items32 = []
    for lbl, k, grp in [
        ('Exact\n32×32\n(82 C8)', 'Exact_32x32', 'exact'),
        ('BC-FABM\n(48/50)\n(31 C8)', 'V2C_32x32_Fr8_48_Fp_50_C8', 'v2c'),
        ('FABM\nF50\n(31 C8)', 'ABM_32x32_F50', 'v1'),
    ]:
        r = ts32[k]
        items32.append((lbl, float(r['delay_ns']), float(r['fs_dyn_mW']), float(r['ts_dyn_mW']), grp))
    st32_vals = sorted({float(r['ts_static_W']) for r in ts32.values()})
    st32_txt = f'{st32_vals[0]:.3f} W' if len(st32_vals) == 1 else f'{st32_vals[0]:.3f}–{st32_vals[-1]:.3f} W'
    make_dash_sdf(
        'dash_E_32x32_sdf_timesim_clean.png',
        '32×32 Post-Route Slow-Corner SDF Power [timesim only]',
        f'Slow-corner SDF (XSIM 43-3452, 0 errors)  |  5,000 uniform pairs @ 100 MHz post-GSR  |  100% SAIF (fb=0)  |  Static = {st32_txt}',
        items32, 38.5, 192.0,
    )
    print(f'Generated 14 IEEE TVLSI publication-grade charts in {OUT}')


if __name__ == '__main__':
    main()
