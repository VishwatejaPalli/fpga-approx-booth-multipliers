#!/usr/bin/env python3
"""Re-visualize ALL remaining report charts in unified IEEE TVLSI style (Guo et al. Figs. 10-12).
Zero leader-line clutter, serif typography, full 4-sided boxed axes, inward ticks,
distinct per-architecture pointer glyphs, crisp legends, BC-FABM naming!
Rebuilds 19 PNGs:
  - docs/figures/stage7/ (7 charts)
  - docs/figures/stage4_*.png (3 charts)
  - docs/figures/err_vs_*.png (4 charts — exact real CSVs + v2_train_16bit_100k.txt)
  - v2/RESULTS/final_comparison/pareto_16x16_nmed_vs_{lut,delay,pdp}.png (3 charts)
  - v2/RESULTS/app_benchmarks/v2_fir_{freq_response,operand_swap_response}.png (2 charts)
"""
from pathlib import Path
import csv, math, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'COMPARATIVE_MULTIPLIERS'))
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
sys.path.insert(0, str(ROOT / 'v2'))
from generate_unified_charts import apply_ieee_style


# Distinct IEEE pointer specs matching Fig. 12 of Guo et al.
ST_V = {
    'Exact':            ('*', '#1D4ED8', '#1D4ED8', 110, 0.5),
    'FABM (F=14)':      ('v', 'none',    '#0284C7',  66, 1.3),
    'FABM (F=16)':      ('v', '#38BDF8', '#0369A1',  66, 0.6),
    'FABM (F=18)':      ('v', '#0369A1', '#082F49',  66, 0.6),
    'FABM (F=20)':      ('v', '#1E3A8A', '#0F172A',  66, 0.6),
    'BC-FABM (16/18)':  ('^', '#EF4444', '#7F1D1D',  86, 0.7),
    'BC-FABM (18/20)':  ('^', '#991B1B', '#450A0A',  90, 0.8),
    'FABM (F=30)':      ('v', 'none',    '#0284C7',  66, 1.3),
    'FABM (F=40)':      ('v', '#38BDF8', '#0369A1',  66, 0.6),
    'FABM (F=50)':      ('v', '#1E3A8A', '#0F172A',  66, 0.6),
    'BC-FABM (28/30)':  ('^', '#F87171', '#7F1D1D',  84, 0.7),
    'BC-FABM (38/40)':  ('^', '#DC2626', '#7F1D1D',  86, 0.7),
    'BC-FABM (48/50)':  ('^', '#7F1D1D', '#450A0A',  90, 0.8),
}


def ieee_scatter_ax(ax, pts, xl, yl, sub, loc='best', ncol=1, log_y=False):
    handles = []
    for lbl, xv, yv in pts:
        mk, fc, ec, sz, lw = ST_V[lbl]
        ax.scatter(xv, yv, s=sz, marker=mk, facecolors=fc, edgecolors=ec, linewidths=lw,
                   zorder=6 if 'BC-FABM' in lbl else 4)
        handles.append(Line2D([0], [0], marker=mk, markersize=7.2 if mk != '*' else 8.8,
                              markerfacecolor=fc, markeredgecolor=ec, markeredgewidth=lw,
                              linestyle='None', label=lbl))
    if log_y:
        ax.set_yscale('log')
    ax.set_xlabel(xl); ax.set_ylabel(yl); ax.set_title(sub, pad=6)
    ax.margins(x=0.14, y=0.16)
    ax.legend(handles=handles, fontsize=6.6, loc=loc, ncol=ncol, frameon=True)


def rebuild_stage7():
    OUT = ROOT / 'docs' / 'figures' / 'stage7'
    OUT.mkdir(parents=True, exist_ok=True)
    v1_hw = {r['project']: r for r in csv.DictReader((ROOT / 'v1_baseline/RESULTS/all_configurations_summary.csv').open())}
    v1_st = {r['project']: r for r in csv.DictReader((ROOT / 'docs/data/v1_full_1M_statistical_metrics.csv').open())}
    v2_hw = {r['name']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/v2_experiments_summary.csv').open())}
    v2_1m = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/full_1M_validation/head_to_head_1M_V1_vs_V2C.csv').open())}
    v2_32_hw = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/scalability_32x32/v2c_32x32_hw_summary.csv').open())}
    v2_32_1m = {r['config']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/scalability_32x32/v2c_32x32_1M_accuracy.csv').open())}
    ts16 = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/timesim_glitch_power/timesim_glitch_power_summary.csv').open())}

    D16 = []
    for lbl, k, src in [
        ('Exact',           'Exact_16x16',               'v1'),
        ('FABM (F=14)',     'ABM_16x16_F14',             'v1'),
        ('FABM (F=16)',     'ABM_16x16_F16',             'v1'),
        ('FABM (F=18)',     'ABM_16x16_F18',             'v1'),
        ('FABM (F=20)',     'ABM_16x16_F20',             'v1'),
        ('BC-FABM (16/18)', 'V2C_16x16_Fr8_16_Fp_18_C8', 'v2'),
        ('BC-FABM (18/20)', 'V2C_16x16_Fr8_18_Fp_20_C8', 'v2'),
    ]:
        if src == 'v1':
            h = v1_hw[k]
            lut, dly, fs = int(h['ooc_LUT']), float(h['ooc_delay_ns']), float(h['ooc_dyn_hi_res_W']) * 1000.0
            mred = 0.0 if k == 'Exact_16x16' else float(v1_st[k]['MRED_pct'])
            nmed = 0.0 if k == 'Exact_16x16' else float(v1_st[k]['NMED_2_2n_minus_1']) * 1e4
        else:
            h, s = v2_hw[k], v2_1m[k]
            lut, dly, fs = int(h['LUT']), float(h['delay_ns']), float(h['dyn_hi_res_W']) * 1000.0
            mred, nmed = float(s['MRED_pct']), float(s['NMED_2_31']) * 1e4
        ts = float(ts16[k]['ts_dyn_mW']) if k in ts16 else None
        D16.append((lbl, lut, dly, fs, ts, mred, nmed))

    D32 = []
    for lbl, k, src in [
        ('Exact',           'Exact_32x32',               'v1'),
        ('FABM (F=30)',     'ABM_32x32_F30',             'v1'),
        ('FABM (F=40)',     'ABM_32x32_F40',             'v1'),
        ('FABM (F=50)',     'ABM_32x32_F50',             'v1'),
        ('BC-FABM (28/30)', 'V2C_32x32_Fr8_28_Fp_30_C8', 'v2'),
        ('BC-FABM (38/40)', 'V2C_32x32_Fr8_38_Fp_40_C8', 'v2'),
        ('BC-FABM (48/50)', 'V2C_32x32_Fr8_48_Fp_50_C8', 'v2'),
    ]:
        if src == 'v1':
            h = v1_hw[k]
            lut, dly, fs = int(h['ooc_LUT']), float(h['ooc_delay_ns']), float(h['ooc_dyn_hi_res_W']) * 1000.0
            mred = 0.0 if k == 'Exact_32x32' else float(v1_st[k]['MRED_pct'])
            nmed = 0.0 if k == 'Exact_32x32' else float(v1_st[k]['NMED_2_2n_minus_1']) * 1e5
        else:
            h, s = v2_32_hw[k], v2_32_1m[k]
            lut, dly, fs = int(h['LUT']), float(h['delay_ns']), float(h['dyn_mW'])
            mred, nmed = float(s['MRED_pct']), float(s['NMED_2_63']) * 1e5
        D32.append((lbl, lut, dly, fs, mred, nmed))
    specs = [
        ('1_mred_vs_lut.png', 'MRED vs. LUT Utilization',
         'CLB LUTs', 'MRED (%)', 'CLB LUTs', 'MRED (%)',
         [(d[0], d[1], d[5]) for d in D16], [(d[0], d[1], d[4]) for d in D32], 'upper right', 'upper right'),
        ('2_nmed_vs_delay.png', 'NMED vs. Post-Route Fabric Delay',
         'Routed Delay (ns)', 'NMED ($10^{-4}$)', 'Routed Delay (ns)', 'NMED ($10^{-5}$)',
         [(d[0], d[2], d[6]) for d in D16], [(d[0], d[2], d[5]) for d in D32], 'upper right', 'upper right'),
        ('3_nmed_vs_power.png', 'NMED vs. Dynamic Power @ 100 MHz',
         'SDF Glitch-Aware Dyn. Power (mW)', 'NMED ($10^{-4}$)', 'Zero-Delay Dyn. Power (mW)', 'NMED ($10^{-5}$)',
         [(d[0], d[4], d[6]) for d in D16 if d[4] is not None], [(d[0], d[3], d[5]) for d in D32], 'upper right', 'upper right'),
        ('4_mred_vs_pdp.png', 'MRED vs. Zero-Delay PDP [funcsim]',
         'PDP (pJ)', 'MRED (%)', 'PDP (pJ)', 'MRED (%)',
         [(d[0], d[2]*d[3], d[5]) for d in D16], [(d[0], d[2]*d[3], d[4]) for d in D32], 'upper right', 'upper right'),
        ('5_delay_vs_lut.png', 'Post-Route Delay vs. LUT Utilization',
         'CLB LUTs', 'Routed Delay (ns)', 'CLB LUTs', 'Routed Delay (ns)',
         [(d[0], d[1], d[2]) for d in D16], [(d[0], d[1], d[2]) for d in D32], 'upper left', 'upper right'),
        ('6_power_vs_delay.png', 'Zero-Delay Dynamic Power vs. Delay [funcsim]',
         'Routed Delay (ns)', 'Dynamic Power (mW)', 'Routed Delay (ns)', 'Dynamic Power (mW)',
         [(d[0], d[2], d[3]) for d in D16], [(d[0], d[2], d[3]) for d in D32], 'upper left', 'upper left'),
    ]
    for fn, title, xl1, yl1, xl2, yl2, p1, p2, l1, l2 in specs:
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.4, 3.9))
        ieee_scatter_ax(a1, p1, xl1, yl1, '(a) 16×16 (1M pairs)', loc=l1)
        ieee_scatter_ax(a2, p2, xl2, yl2, '(b) 32×32 (1M pairs)', loc=l2)
        fig.suptitle(title, fontsize=10.5, fontweight='bold', y=1.01)
        plt.savefig(OUT / fn); plt.close()

    # 7) Application Quality Comparison (loaded live from CSVs, zero clutter)
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(10.8, 3.7))
    jrows = list(csv.DictReader((ROOT / 'v2/RESULTS/app_benchmarks/v2_jpeg_dct_results.csv').open()))
    frip = {r['config']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/app_benchmarks/v2_fir_ripple_and_fr_dev.csv').open())}
    fori = {(r['config'], r['orientation']): r for r in csv.DictReader((ROOT / 'v2/RESULTS/app_benchmarks/v2_fir_operand_orientation.csv').open())}
    cfgs_app = [
        ('Exact',   'Exact_16x16',    'exact'),
        ('F=16',    'V1_F16',         'a=x,b=h'),
        ('F=18',    'V1_F18',         'a=x,b=h'),
        ('F=20',    'V1_F20',         'a=x,b=h'),
        ('BC\n16/18', 'V2_Fr8=16_Fp=18', 'a=h,b=x'),
        ('BC\n18/20', 'V2_Fr8=18_Fp=20', 'a=h,b=x'),
    ]
    j_lbl = [c[0] for c in cfgs_app]
    j_mean = [float(np.mean([float(r['PSNR_dB']) for r in jrows if r['config'] == c[1]])) for c in cfgs_app]
    j_edge = [float([r['PSNR_dB'] for r in jrows if r['config'] == c[1] and r['image'] == 'geometric_edges'][0]) for c in cfgs_app]
    jc = ['#1D4ED8', '#64748B', '#475569', '#334155', '#DC2626', '#991B1B']
    xj = np.arange(len(j_lbl)); w = 0.36
    ax1.bar(xj - w/2, j_mean, w, label='3-Image Mean', color=jc, edgecolor='#1F2937', lw=0.55)
    ax1.bar(xj + w/2, j_edge, w, label='Geometric Edges', color=jc, alpha=0.55, edgecolor='#1F2937', lw=0.55, hatch='//')
    ax1.set_xticks(xj); ax1.set_xticklabels(j_lbl, fontsize=7.2)
    ax1.set_ylim(31.5, 44.3); ax1.set_ylabel('PSNR (dB)')
    ax1.set_title('(a) JPEG 8×8 DCT (Q50)', fontsize=9.2)
    ax1.grid(axis='y', alpha=0.45); ax1.grid(axis='x', visible=False); ax1.legend(fontsize=6.7, loc='upper center', ncol=2)

    # Half-up rounding so 57.55 displays as 57.6 (matching standard rounding, not banker's rounding)
    f_sb = [float(frip[c[1]]['stopband_min_atten_dB_8_16kHz']) for c in cfgs_app]
    f_mse = [float(fori[(c[1], c[2])]['output_MSE_vs_exact']) for c in cfgs_app[1:]]
    ax2.bar(xj, f_sb, 0.56, color=jc, edgecolor='#1F2937', lw=0.55)
    for i, v in enumerate(f_sb):
        vr = math.floor(v * 10.0 + 0.5) / 10.0
        ax2.text(i, v + 0.5, f'{vr:.1f}', ha='center', va='bottom', fontsize=6.4, fontweight='bold' if i >= 4 else 'normal')
    ax2.set_xticks(xj); ax2.set_xticklabels(j_lbl, fontsize=7.2)
    ax2.set_ylim(30, 63); ax2.set_ylabel('Min Stopband Atten. (dB)')
    ax2.set_title('(b) 41-Tap FIR Stopband (8–16 kHz)', fontsize=8.8)
    ax2.grid(axis='y', alpha=0.45); ax2.grid(axis='x', visible=False)

    ax3.bar(range(5), f_mse, 0.56, color=jc[1:], edgecolor='#1F2937', lw=0.55)
    ax3.set_yscale('log')
    for i, v in enumerate(f_mse):
        ax3.text(i, v * 1.22, f'{v:,.0f}', ha='center', va='bottom', fontsize=6.3, fontweight='bold' if i >= 3 else 'normal')
    ax3.set_xticks(range(5)); ax3.set_xticklabels(j_lbl[1:], fontsize=7.2)
    ax3.set_ylim(50, 110000); ax3.set_ylabel('Output MSE (log scale)')
    ax3.set_title('(c) 41-Tap FIR MSE', fontsize=9.2)
    ax3.grid(axis='y', alpha=0.45, which='both'); ax3.grid(axis='x', visible=False)
    fig.suptitle('Application Quality Comparison: Exact, V1 FABM, and BC-FABM (FIR: a=h, b=x)', fontsize=10.2, fontweight='bold', y=1.02)
    plt.savefig(OUT / '7_application_quality_comparison.png'); plt.close()
    print('Rebuilt 7 Stage 7 charts')


def rebuild_stage4():
    FIG = ROOT / 'docs' / 'figures'
    v1_hw = {r['project']: r for r in csv.DictReader((ROOT / 'v1_baseline/RESULTS/all_configurations_summary.csv').open())}
    v1_st = {r['project']: r for r in csv.DictReader((ROOT / 'docs/data/v1_full_1M_statistical_metrics.csv').open())}
    v2_hw = {r['name']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/v2_experiments_summary.csv').open())}
    v2_1m = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/full_1M_validation/head_to_head_1M_V1_vs_V2C.csv').open())}
    ts16 = {r['design']: r for r in csv.DictReader((ROOT / 'v2/RESULTS/timesim_glitch_power/timesim_glitch_power_summary.csv').open())}
    DATA = []
    for lbl, k, src in [
        ('Exact',           'Exact_16x16',               'v1'),
        ('FABM (F=18)',     'ABM_16x16_F18',             'v1'),
        ('FABM (F=20)',     'ABM_16x16_F20',             'v1'),
        ('BC-FABM (16/18)', 'V2C_16x16_Fr8_16_Fp_18_C8', 'v2'),
        ('BC-FABM (18/20)', 'V2C_16x16_Fr8_18_Fp_20_C8', 'v2'),
    ]:
        if src == 'v1':
            dly = float(v1_hw[k]['ooc_delay_ns']); fs = float(v1_hw[k]['ooc_dyn_hi_res_W']) * 1000.0
            mred = 0.0 if k == 'Exact_16x16' else float(v1_st[k]['MRED_pct'])
            nmed = 0.0 if k == 'Exact_16x16' else float(v1_st[k]['NMED_2_2n_minus_1']) * 1e4
        else:
            dly = float(v2_hw[k]['delay_ns']); fs = float(v2_hw[k]['dyn_hi_res_W']) * 1000.0
            mred = float(v2_1m[k]['MRED_pct']); nmed = float(v2_1m[k]['NMED_2_31']) * 1e4
        t = ts16[k]
        DATA.append((lbl, dly, fs, float(t['ts_dyn_mW']), float(t['ts_total_W']), mred, nmed))
    x = np.arange(len(DATA)); w = 0.34
    fig, ax = plt.subplots(figsize=(7.6, 3.9))
    fs_p = [d[2] for d in DATA]; ts_p = [d[3] for d in DATA]
    ax.bar(x - w/2, fs_p, w, label='Zero-delay funcsim', color='#93B5D9', edgecolor='#1F2937', lw=0.6)
    ax.bar(x + w/2, ts_p, w, label='SDF slow-corner timesim', color='#B91C1C', edgecolor='#1F2937', lw=0.6, hatch='//')
    for i, (f, t) in enumerate(zip(fs_p, ts_p)):
        ax.text(i - w/2, f + 0.09, f'{f:.1f}', ha='center', va='bottom', fontsize=6.9)
        ax.text(i + w/2, t + 0.09, f'{t:.1f}\n({t/f:.2f}×)', ha='center', va='bottom', fontsize=6.5, fontweight='bold')
    ax.set_xticks(x); ax.set_xticklabels([d[0] for d in DATA], fontsize=8.0)
    ax.set_ylabel('Dynamic Power (mW @ 100 MHz)'); ax.set_ylim(0, 7.6)
    ax.set_title('16×16 Zero-Delay vs. SDF Glitch-Aware Dynamic Power', pad=8)
    ax.grid(axis='y', alpha=0.45); ax.grid(axis='x', visible=False); ax.legend(fontsize=7.6)
    plt.savefig(FIG / 'stage4_funcsim_vs_timesim_power.png'); plt.close()

    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    ieee_scatter_ax(ax, [(d[0], d[3], d[5]) for d in DATA],
                    'Glitch-Aware Dynamic Power (mW, SDF timesim)', 'MRED (%)',
                    'MRED vs. Glitch-Aware Dynamic Power (16×16)', loc='upper right')
    plt.savefig(FIG / 'stage4_mred_vs_dyn_power.png'); plt.close()

    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    ieee_scatter_ax(ax, [(d[0], d[4]*1000.0, d[6]) for d in DATA],
                    'Total On-Chip Power (mW; Static Floor = 648 mW)', 'NMED ($10^{-4}$)',
                    'NMED vs. Total On-Chip Power (16×16 SDF)', loc='upper right')
    ax.set_xlim(651.5, 654.5)
    plt.savefig(FIG / 'stage4_nmed_vs_total_power.png'); plt.close()
    print('Rebuilt 3 Stage 4 charts')


def rebuild_err_vs():
    FIGS = ROOT / 'docs' / 'figures'
    st_path = ROOT / 'docs' / 'data' / 'v1_full_1M_statistical_metrics.csv'
    rows = list(csv.DictReader(st_path.open()))
    r16 = sorted([r for r in rows if '16x16' in r['project']], key=lambda r: int(r['project'].split('F')[1]))
    r32 = sorted([r for r in rows if '32x32' in r['project']], key=lambda r: int(r['project'].split('F')[1]))
    f16 = [int(r['project'].split('F')[1]) for r in r16]
    f32 = [int(r['project'].split('F')[1]) for r in r32]

    # Exact Guo et al. Fig. 10 2x2 style!
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.8))
    fig.subplots_adjust(hspace=0.40, wspace=0.40)
    for col, fs, rs, ttl in [(0, f16, r16, '16×16'), (1, f32, r32, '32×32')]:
        ax = axes[0, col]
        ax.plot(fs, [float(r['MED']) for r in rs], '-o', color='#1D4ED8', markerfacecolor='white', markersize=5.5, lw=1.25, label='MED')
        ax.plot(fs, [float(r['error_std_dev']) for r in rs], '--s', color='#0F766E', markersize=5.2, lw=1.2, label='Std Dev ($\\sigma$)')
        ax.plot(fs, [float(r['max_abs']) for r in rs], ':^', color='#B91C1C', markersize=5.8, lw=1.3, label='Max $|e|$')
        ax.set_yscale('log'); ax.set_xticks(fs)
        ax.set_xlabel('Approximate bits ($f$)'); ax.set_ylabel('Error (LSB, log scale)')
        ax.set_title(f'({ "ab"[col] }) {ttl} Error Magnitude vs. $f$', fontsize=9.4)
        ax.legend(fontsize=7.1, loc='upper left')

        axm = axes[1, col]; axp = axm.twinx()
        l1, = axm.plot(fs, [float(r['MRED_pct']) for r in rs], '-v', color='#1D4ED8', markersize=5.5, lw=1.25, label='MRED (%)')
        l2, = axp.plot(fs, [float(r['PRED_le_2pct']) for r in rs], '--D', color='#B91C1C', markerfacecolor='white', markersize=5.0, lw=1.2, label='PRED $\\leq 2\\%$ (%)')
        axm.set_xticks(fs); axm.set_xlabel('Approximate bits ($f$)')
        axm.set_ylabel('MRED (%)', color='#1D4ED8'); axm.tick_params(axis='y', colors='#1D4ED8', direction='in')
        axp.set_ylabel('PRED $\\leq 2\\%$ (%)', color='#B91C1C'); axp.tick_params(axis='y', colors='#B91C1C', direction='in')
        axm.set_title(f'({ "cd"[col] }) {ttl} MRED & PRED vs. $f$', fontsize=9.4)
        axm.legend(handles=[l1, l2], fontsize=7.0, loc='center left' if col == 0 else 'center left')
        axp.grid(False)
    fig.suptitle('FABM Accuracy Scaling vs. Approximate Bit Width $f$ (Fig. 10 Style, 1M Pairs)', fontsize=10.5, fontweight='bold', y=0.97)
    plt.savefig(FIGS / 'err_vs_F_16_and_32.png'); plt.close()

    # Sign Quadrant
    qrows = list(csv.DictReader((ROOT / 'v1_baseline/RESULTS/error_analysis/v1_quadrant_breakdown.csv').open()))
    quads = ['+/+', '+/-', '-/+', '-/-']; x = np.arange(len(quads))
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.7))
    pal = ['#1D4ED8', '#0284C7', '#0F766E', '#B91C1C']
    ht = ['', '//', '..', '\\\\']
    for ax, projs, ttl in [
        (axes[0], ['ABM_16x16_F14', 'ABM_16x16_F16', 'ABM_16x16_F18', 'ABM_16x16_F20'], '(a) 16×16 Bias by Sign Quadrant'),
        (axes[1], ['ABM_32x32_F30', 'ABM_32x32_F40', 'ABM_32x32_F50'], '(b) 32×32 Bias by Sign Quadrant'),
    ]:
        wb = 0.78 / len(projs)
        for i, pr in enumerate(projs):
            vals = [float([r for r in qrows if r['project'] == pr and r['quadrant'] == q][0]['mean_bias']) for q in quads]
            ax.bar(x + (i - len(projs)/2 + 0.5)*wb, vals, width=wb, color=pal[i], edgecolor='#1F2937', lw=0.5, hatch=ht[i], label=pr.replace('ABM_', '').replace('_', ' '))
        ax.axhline(0, color='#111111', lw=0.8)
        ax.set_xticks(x); ax.set_xticklabels(quads)
        ax.set_ylabel('Mean Signed Error (LSB)'); ax.set_title(ttl)
        ax.grid(axis='y', alpha=0.45); ax.grid(axis='x', visible=False)
        ax.legend(fontsize=6.9, ncol=len(projs), loc='upper center', bbox_to_anchor=(0.5, -0.14), frameon=True)
    fig.suptitle('Signed Bias Distribution by Operand Sign Quadrant (1M Pairs)', fontsize=10.2, fontweight='bold', y=1.02)
    fig.text(0.5, -0.10, 'Note: In panel (b), 32×32 F30 (-6.47×10⁸) and F40 (-4.73×10¹¹) are <0.3% of F50 (-2.12×10¹⁴) on the shared linear scale.',
             ha='center', fontsize=6.6, color='#444444', style='italic')
    plt.savefig(FIGS / 'err_vs_sign_quadrant.png'); plt.close()

    # Magnitude
    mrows = list(csv.DictReader((ROOT / 'v1_baseline/RESULTS/error_analysis/v1_magnitude_breakdown.csv').open()))
    bins = ['0-25%', '25-50%', '50-75%', '75-100%']; xb = np.arange(len(bins))
    mks = ['v', 's', 'D', '^']
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.7))
    for ax, projs, ttl in [
        (axes[0], ['ABM_16x16_F14', 'ABM_16x16_F16', 'ABM_16x16_F18', 'ABM_16x16_F20'], '(a) 16×16 MRED by Magnitude'),
        (axes[1], ['ABM_32x32_F30', 'ABM_32x32_F40', 'ABM_32x32_F50'], '(b) 32×32 MRED by Magnitude'),
    ]:
        for i, pr in enumerate(projs):
            vals = [float([r for r in mrows if r['project'] == pr and r['mag_bucket'] == b][0]['MRED_pct']) for b in bins]
            ax.plot(xb, vals, marker=mks[i], color=pal[i], lw=1.25, markersize=5.6, label=pr.replace('ABM_', '').replace('_', ' '))
        ax.set_xticks(xb); ax.set_xticklabels(bins)
        ax.set_xlabel('Max(|A|, |B|) / Full Scale'); ax.set_ylabel('MRED (%)'); ax.set_title(ttl)
        ax.legend(fontsize=7.0)
    fig.suptitle('Relative Error vs. Operand Magnitude (1M Pairs)', fontsize=10.2, fontweight='bold', y=1.01)
    plt.savefig(FIGS / 'err_vs_magnitude.png'); plt.close()

    # Booth Code breakdown (reuses exact model helpers from v1_baseline/SCRIPTS/run_exhaustive_subblocks_and_stats.py)
    import run_exhaustive_subblocks_and_stats as rx
    train_file = ROOT / 'v1_baseline/TESTBENCH/fair_stimuli/v2_train_16bit_100k.txt'
    vecs = np.array([int(ln.strip(), 16) for ln in train_file.read_text().splitlines() if ln.strip()], dtype=np.uint64)
    a_u = ((vecs >> 16) & 0xFFFF).astype(np.int64); b_u = (vecs & 0xFFFF).astype(np.int64)
    a_s = rx.signed_arr(a_u, 16); tri_a_val = 3 * a_s; mult_a_s = a_s << 2
    N = len(a_u); o = np.ones(N, np.int64); z = np.zeros(N, np.int64)
    lo_b = 4; k = 16
    x4 = rx.lut6_vec(0x0180018006600660, rx.bit(b_u, lo_b-1), rx.bit(b_u, lo_b), rx.bit(b_u, lo_b+1), rx.bit(b_u, lo_b+2), o, o)
    x3 = rx.lut6_vec(0x0180018006600660, rx.bit(b_u, lo_b-1), rx.bit(b_u, lo_b), rx.bit(b_u, lo_b+1), rx.bit(b_u, lo_b+2), o, z)
    err_val = np.zeros(N, np.int64)
    for i in range(k):
        s1 = rx.lut6_vec(0x001E601818067800, rx.bit(b_u, lo_b-1), rx.bit(b_u, lo_b), rx.bit(b_u, lo_b+1), rx.bit(b_u, lo_b+2), (mult_a_s >> (i+2)) & 1, (mult_a_s >> (i+1)) & 1)
        pp_acc = rx.lut6_vec(0xDFCFDDCCFEFCEECC, (tri_a_val >> i) & 1, s1, (mult_a_s >> i) & 1, x3, x4, rx.bit(b_u, lo_b+2))
        pp_app = rx.lut6_vec(0x0E4C2A6816543270, rx.bit(b_u, lo_b), rx.bit(b_u, lo_b+1), rx.bit(b_u, lo_b+2), (mult_a_s >> (i+2)) & 1, (mult_a_s >> (i+1)) & 1, (tri_a_val >> i) & 1)
        err_val += (pp_app - pp_acc) << i
    code4 = (rx.bit(b_u, lo_b+2) << 3) | (rx.bit(b_u, lo_b+1) << 2) | (rx.bit(b_u, lo_b) << 1) | rx.bit(b_u, lo_b-1)
    means = [err_val[code4 == c].mean() / (1 << k) for c in range(16)]
    maes = [np.abs(err_val[code4 == c]).mean() / (1 << k) for c in range(16)]
    fig, ax = plt.subplots(figsize=(8.8, 3.8))
    xc = np.arange(16)
    colors = ['#B91C1C' if c in (1, 14) else '#1D4ED8' for c in range(16)]
    ax.bar(xc - 0.19, means, 0.36, color=colors, edgecolor='#1F2937', lw=0.5, label='Mean Signed Error / $2^k$ (red = 0001, 1110)')
    ax.bar(xc + 0.19, maes, 0.36, color='#0F766E', edgecolor='#1F2937', lw=0.5, hatch='//', alpha=0.88, label='MAE / $2^k$')
    ax.axhline(0, color='#111111', lw=0.8)
    ax.set_xticks(xc); ax.set_xticklabels([f'{c:04b}' for c in range(16)], rotation=35, fontsize=7.6)
    ax.set_xlabel('Radix-8 Booth Encoding Window $b[3i+2 : 3i-1]$')
    ax.set_ylabel('Normalized PP1 Error ($\\times 2^k$)')
    ax.set_title('Approximate Radix-8 PPG Error by Booth Code (PP1, $k=16$, 100k Pairs)')
    ax.grid(axis='y', alpha=0.45); ax.grid(axis='x', visible=False); ax.legend(fontsize=7.3)
    plt.savefig(FIGS / 'err_vs_booth_code.png'); plt.close()
    print('Rebuilt 4 err_vs_* charts')


def rebuild_pareto_16():
    OUT = ROOT / 'v2' / 'RESULTS' / 'final_comparison'
    rows = list(csv.DictReader((OUT / 'final_16x16_v1_vs_v2.csv').open()))
    # Distinct IEEE markers for internal V1 vs V2 ablation set
    m_map = {
        'Exact_16x16':               ('*', '#1D4ED8', '#1D4ED8', 110, 0.5, 'Exact (a*b)'),
        'ABM_16x16_F14':             ('v', 'none',    '#0284C7',  66, 1.3, 'FABM (F=14)'),
        'ABM_16x16_F16':             ('v', '#38BDF8', '#0369A1',  66, 0.6, 'FABM (F=16)'),
        'ABM_16x16_F18':             ('v', '#0369A1', '#082F49',  66, 0.6, 'FABM (F=18)'),
        'ABM_16x16_F20':             ('v', '#1E3A8A', '#0F172A',  66, 0.6, 'FABM (F=20)'),
        'A2_16x16_F18_CARRY8':       ('s', '#0F766E', '#134E4A',  56, 0.5, 'A2 (F18, C8)'),
        'A3_16x16_F18_INFERRED':     ('D', '#7E22CE', '#581C87',  54, 0.5, 'A3 (Inferred +)'),
        'D1_16x16_F18_ISO_FREE':     ('<', '#EA580C', '#9A3412',  66, 0.5, 'D1 (Iso Free)'),
        'D2_16x16_F18_ISO_KEEP':     ('>', '#D97706', '#92400E',  66, 0.5, 'D2 (Iso Keep)'),
        'V2C_16x16_Fr8_16_Fp_18_C8': ('^', '#EF4444', '#7F1D1D',  86, 0.7, 'BC-FABM (16/18)'),
        'V2C_16x16_Fr8_18_Fp_20_C8': ('^', '#991B1B', '#450A0A',  90, 0.8, 'BC-FABM (18/20)'),
    }
    by = {r['design']: r for r in rows}
    for xk, xl, fn, ttl in [
        ('LUT',      'CLB LUTs',                      'pareto_16x16_nmed_vs_lut.png',   '16×16 Ablation: NMED vs. LUTs [funcsim]'),
        ('delay_ns', 'Post-Route Fabric Delay (ns)',  'pareto_16x16_nmed_vs_delay.png', '16×16 Ablation: NMED vs. Delay [funcsim]'),
        ('PDP_pJ',   'Zero-Delay PDP (pJ)',           'pareto_16x16_nmed_vs_pdp.png',   '16×16 Ablation: NMED vs. PDP [funcsim]'),
    ]:
        fig, ax = plt.subplots(figsize=(6.8, 4.3))
        handles = []
        for k, (mk, fc, ec, sz, lw, lbl) in m_map.items():
            if k not in by: continue
            r = by[k]
            xv = float(r[xk]); yv = float(r['NMED_2_31_1M']) * 1e4
            ax.scatter(xv, yv, s=sz, marker=mk, facecolors=fc, edgecolors=ec, linewidths=lw,
                       zorder=7 if 'V2C' in k else 4)
            handles.append(Line2D([0], [0], marker=mk, markersize=7.2 if mk != '*' else 8.8,
                                  markerfacecolor=fc, markeredgecolor=ec, markeredgewidth=lw,
                                  linestyle='None', label=lbl))
        ax.set_xlabel(xl); ax.set_ylabel('NMED ($10^{-4}$)'); ax.set_title(ttl, pad=8)
        ax.margins(x=0.12, y=0.14)
        ax.legend(handles=handles, ncol=2, fontsize=6.8, loc='upper right', frameon=True)
        plt.savefig(OUT / fn); plt.close()
    print('Rebuilt 3 Pareto 16x16 charts')


def rebuild_fir_charts():
    import run_app_benchmarks as app_v1
    from run_v2_app_benchmarks import model_abm16_decoupled
    OUT = ROOT / 'v2' / 'RESULTS' / 'app_benchmarks'
    fs, fp, fstop, NUM_TAPS = 44100.0, 4000.0, 8000.0, 41
    h_q15 = np.clip(np.rint(app_v1.design_kaiser_lpf_40th_order(fs, fp, fstop, NUM_TAPS, 5.0) * 32767.0), -32768, 32767).astype(np.int64)
    freqs = np.array([200, 1000, 2500, 4000, 6000, 8000, 12000, 16000], dtype=np.float64)

    def sweep(spec, swap):
        vals = []
        for f0 in freqs:
            tn = np.arange(512) / fs
            tone = np.rint(0.6 * 32767.0 * np.sin(2*np.pi*f0*tn)).astype(np.int64)
            wins = np.lib.stride_tricks.sliding_window_view(tone, NUM_TAPS)[:, ::-1]
            hh = np.broadcast_to(h_q15[None, :], wins.shape)
            if spec is None:
                prods = wins * hh
            else:
                a_s, b_s = (hh, wins) if swap else (wins, hh)
                prods = model_abm16_decoupled(a_s.ravel() & 0xFFFF, b_s.ravel() & 0xFFFF, *spec).reshape(wins.shape)
            yt = np.sum(prods, axis=1) / 32767.0
            rms_in = np.sqrt(np.mean(tone[NUM_TAPS:]**2))
            vals.append(20.0 * math.log10(max(np.sqrt(np.mean(yt**2)) / rms_in, 1e-9)))
        return np.array(vals)

    # Chart 1: Standard orientation (a=x, b=h)
    fig, ax = plt.subplots(figsize=(7.6, 4.1))
    for lbl, sp, sw, mk, col, ls in [
        ('Exact',           None,         False, '*', '#1D4ED8', '-'),
        ('FABM (F=16)',     (16, 16, 16), False, 'v', '#38BDF8', '--'),
        ('FABM (F=18)',     (18, 18, 18), False, 'v', '#0369A1', '--'),
        ('FABM (F=20)',     (20, 20, 20), False, 'v', '#1E3A8A', '--'),
        ('BC-FABM (16/18)', (16, 18, 18), False, '^', '#EF4444', '-'),
        ('BC-FABM (18/20)', (18, 20, 20), False, '^', '#991B1B', '-'),
    ]:
        ax.plot(freqs/1000.0, sweep(sp, sw), marker=mk, color=col, ls=ls, lw=1.25, markersize=6.2 if mk!='*' else 8.2, label=lbl)
    ax.axvline(4.0, color='#666666', ls='--', lw=0.8)
    ax.axvline(8.0, color='#111111', ls=':', lw=0.9)
    ax.set_xlabel('Frequency (kHz)'); ax.set_ylabel('Magnitude Response (dB)')
    ax.set_title('41-Tap Kaiser FIR Frequency Response ($a=x, b=h$)')
    ax.legend(fontsize=7.3, loc='lower left', ncol=2)
    plt.savefig(OUT / 'v2_fir_freq_response.png'); plt.close()

    # Chart 2: Operand swap comparison (a=h, b=x for BC-FABM)
    fig, ax = plt.subplots(figsize=(7.6, 4.1))
    for lbl, sp, sw, mk, col, ls in [
        ('Exact',                  None,         False, '*', '#1D4ED8', '-'),
        ('FABM F18 ($a{=}x,b{=}h$)', (18, 18, 18), False, 'v', '#0369A1', '--'),
        ('BC-FABM 16/18 ($a{=}h,b{=}x$)', (16, 18, 18), True, '^', '#EF4444', '-'),
        ('FABM F20 ($a{=}x,b{=}h$)', (20, 20, 20), False, 'v', '#1E3A8A', '--'),
        ('BC-FABM 18/20 ($a{=}h,b{=}x$)', (18, 20, 20), True, '^', '#991B1B', '-'),
        ('BC-FABM 14/16 ($a{=}h,b{=}x$)', (14, 16, 16), True, 'D', '#0F766E', '-.'),
    ]:
        ax.plot(freqs/1000.0, sweep(sp, sw), marker=mk, color=col, ls=ls, lw=1.25, markersize=6.2 if mk!='*' else 8.2, label=lbl)
    ax.axvline(4.0, color='#666666', ls='--', lw=0.8)
    ax.axvline(8.0, color='#111111', ls=':', lw=0.9)
    ax.set_xlabel('Frequency (kHz)'); ax.set_ylabel('Magnitude Response (dB)')
    ax.set_title('41-Tap Kaiser FIR: FABM vs. BC-FABM with Operand Swap ($a=h, b=x$)')
    ax.legend(fontsize=7.0, loc='lower left', ncol=2)
    plt.savefig(OUT / 'v2_fir_operand_swap_response.png'); plt.close()
    print('Rebuilt 2 FIR charts')


def main():
    apply_ieee_style()
    rebuild_stage7()
    rebuild_stage4()
    rebuild_err_vs()
    rebuild_pareto_16()
    rebuild_fir_charts()
    print('ALL 19 REMAINING REPORT CHARTS REBUILT IN IEEE TVLSI STYLE!')


if __name__ == '__main__':
    main()
