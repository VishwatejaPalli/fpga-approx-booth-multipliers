#!/usr/bin/env python3
"""Phase 4 Final Fair Comparison:
Separately reports (1) Reproduced V1 Baseline (OOC, 100% SAIF), (2) Improved V2 Architectures (Tracks A/B/D/Combined),
and (3) Published Guo et al. IEEE TVLSI 2026 numbers (with explicit platform/tool caveats).
Generates final CSV/XLSX and 3 required Pareto plots (incl. Accuracy vs PDP).
"""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
V1_CSV = ROOT / 'v1_baseline' / 'RESULTS' / 'all_configurations_summary.csv'
V2_CSV = ROOT / 'v2' / 'RESULTS' / 'v2_experiments_summary.csv'
V2_TVT = ROOT / 'v2' / 'accuracy_optimization' / 'v2_trackB_train_val_test.csv'
V2_1M = ROOT / 'v2' / 'RESULTS' / 'full_1M_validation' / 'head_to_head_1M_V1_vs_V2C.csv'
OUT = ROOT / 'v2' / 'RESULTS' / 'final_comparison'
OUT.mkdir(parents=True, exist_ok=True)


# Published Guo et al., IEEE TVLSI vol. 34, no. 3, Mar. 2026 (Vivado 2018.2, xcvu065-ffvc1517, post-synth logic power, 1M pairs)
PUBLISHED_PAPER = [
    {'category': 'Published (Guo et al. 2026)', 'design': 'Paper_FABM_16x16_F14', 'width': 16, 'LUT': 220, 'CARRY8': 8, 'MRED_pct_1M': 0.05, 'notes': 'Vivado 2018.2; post-synth logic power; speed/temp grade unspecified'},
    {'category': 'Published (Guo et al. 2026)', 'design': 'Paper_FABM_16x16_F16', 'width': 16, 'LUT': 208, 'CARRY8': 8, 'MRED_pct_1M': 0.13, 'notes': 'Vivado 2018.2; post-synth logic power; speed/temp grade unspecified'},
    {'category': 'Published (Guo et al. 2026)', 'design': 'Paper_FABM_16x16_F18', 'width': 16, 'LUT': 196, 'CARRY8': 8, 'MRED_pct_1M': 0.45, 'notes': 'Vivado 2018.2; post-synth logic power; speed/temp grade unspecified'},
    {'category': 'Published (Guo et al. 2026)', 'design': 'Paper_FABM_16x16_F20', 'width': 16, 'LUT': 184, 'CARRY8': 8, 'MRED_pct_1M': 1.70, 'notes': 'Vivado 2018.2; post-synth logic power; speed/temp grade unspecified'},
    {'category': 'Published (Guo et al. 2026)', 'design': 'Paper_FABM_32x32_F30', 'width': 32, 'LUT': 822, 'CARRY8': 31, 'MRED_pct_1M': 0.000007, 'notes': 'Vivado 2018.2; post-synth logic power; speed/temp grade unspecified'},
    {'category': 'Published (Guo et al. 2026)', 'design': 'Paper_FABM_32x32_F40', 'width': 32, 'LUT': 702, 'CARRY8': 31, 'MRED_pct_1M': 0.0013, 'notes': 'Vivado 2018.2; post-synth logic power; speed/temp grade unspecified'},
    {'category': 'Published (Guo et al. 2026)', 'design': 'Paper_FABM_32x32_F50', 'width': 32, 'LUT': 606, 'CARRY8': 31, 'MRED_pct_1M': 0.79, 'notes': 'Vivado 2018.2; post-synth logic power; speed/temp grade unspecified'},
]


def main():
    df_v1 = pd.read_csv(V1_CSV)
    df_v2 = pd.read_csv(V2_CSV) if V2_CSV.exists() else pd.DataFrame()
    df_tvt = pd.read_csv(V2_TVT) if V2_TVT.exists() else pd.DataFrame()
    df_1m = pd.read_csv(V2_1M).set_index('design') if V2_1M.exists() else pd.DataFrame()
    # Map structural refactors verified bit-identical (0 mismatches / 20k funcsim) to their exact 1M row
    EXACT_1M_REF = {
        'ABM_16x16_F14': 'ABM_16x16_F14',
        'ABM_16x16_F16': 'ABM_16x16_F16',
        'ABM_16x16_F18': 'ABM_16x16_F18',
        'ABM_16x16_F20': 'ABM_16x16_F20',
        'A2_16x16_F18_CARRY8': 'A2_16x16_F18_CARRY8',
        'A3_16x16_F18_INFERRED': 'A2_16x16_F18_CARRY8',
        'A4_16x16_F18_PIPE2': 'A2_16x16_F18_CARRY8',
        'D1_16x16_F18_ISO_FREE': 'A2_16x16_F18_CARRY8',
        'D2_16x16_F18_ISO_KEEP': 'A2_16x16_F18_CARRY8',
        'V2C_16x16_Fr8_18_Fp_20_C8': 'V2C_16x16_Fr8_18_Fp_20_C8',
        'V2_16x16_Fr8_18_Fp_20': 'V2C_16x16_Fr8_18_Fp_20_C8',
        'V2C_16x16_Fr8_16_Fp_18_C8': 'V2C_16x16_Fr8_16_Fp_18_C8',
        'V2_16x16_Fr8_16_Fp_18': 'V2C_16x16_Fr8_16_Fp_18_C8',
    }

    rows = []
    # 1. Reproduced V1 Baseline (16x16 combinational, OOC, 100% SAIF, unified 1M accuracy)
    for _, r in df_v1[df_v1['width'] == 16].iterrows():
        nm = r['project']
        dyn_mw = float(r['ooc_dyn_hi_res_W']) * 1000.0
        dly = float(r['ooc_delay_ns'])
        pdp = dyn_mw * dly
        if nm in EXACT_1M_REF and not df_1m.empty:
            r1m = df_1m.loc[EXACT_1M_REF[nm]]
            nmed_1m = float(r1m['NMED_2_31'])
            mred_1m = float(r1m['MRED_pct'])
            pred_1m = float(r1m['PRED_le_2pct'])
            med_1m = float(r1m['MED'])
        else:
            nmed_1m = None if 'Exact' in nm else float(r['NMED_2_2n_minus_1'])
            mred_1m = 0.0 if 'Exact' in nm else float(r['MRED_pct'])
            pred_1m = 100.0 if 'Exact' in nm else float(r['PRED_le_2pct'])
            med_1m = 0.0 if 'Exact' in nm else float(r['MED'])
        rows.append({
            'category': 'Reproduced V1 (Vivado 2026.1 OOC)',
            'design': nm,
            'arch_type': 'combinational',
            'LUT': int(r['ooc_LUT']),
            'FF': 0,
            'CARRY8': int(r['ooc_CARRY8']),
            'delay_ns': round(dly, 3),
            'logic_delay_ns': round(float(r['ooc_logic_delay_ns']), 3),
            'route_delay_ns': round(float(r['ooc_route_delay_ns']), 3),
            'dyn_power_mW': round(dyn_mw, 2),
            'clb_logic_mW': round(float(r['ooc_clb_hi_res_W']) * 1000.0, 2),
            'signals_mW': round(float(r['ooc_sig_hi_res_W']) * 1000.0, 2),
            'PDP_pJ': round(pdp, 2),
            'ADP_LUT_ns': round(int(r['ooc_LUT']) * dly, 1),
            'saif_match_pct': float(r['ooc_saif_matched_pct']),
            'fallback_12500': int(r['ooc_fallback_12500_nets']),
            'MED_1M': med_1m,
            'NMED_2_31_1M': nmed_1m,
            'MRED_pct_1M': mred_1m,
            'PRED_le_2pct_1M': pred_1m,
            'notes': '1M-pair V1 stimulus accuracy; fair OOC 100%-SAIF @100MHz',
        })

    # 2. V2 Architectures (combinational separated cleanly from pipelined_2stage; unified 1M accuracy)
    if not df_v2.empty:
        for _, r in df_v2.iterrows():
            nm = r['name']
            dyn_mw = float(r['dyn_hi_res_W']) * 1000.0
            dly = float(r['delay_ns'])
            pdp = dyn_mw * dly
            is_pipe = r['arch_type'] == 'pipelined_2stage'
            ref_key = EXACT_1M_REF.get(nm)
            if ref_key and not df_1m.empty:
                r1m = df_1m.loc[ref_key]
                med_val = float(r1m['MED'])
                nmed_val = float(r1m['NMED_2_31'])
                mred_val = float(r1m['MRED_pct'])
                pred_val = float(r1m['PRED_le_2pct'])
                acc_src = 'direct 1M XSim RTL' if ref_key == nm else f'1M via bit-identical {ref_key} (0 mm / 20k funcsim)'
            else:
                med_val = float(r['MED']); nmed_val = float(r['NMED_2_31']); mred_val = float(r['MRED_pct']); pred_val = float(r['PRED_le_2pct'])
                acc_src = '20k funcsim'
            if is_pipe:
                dyn_100eq_mw = dyn_mw * (float(r['clk_period_ns']) / 10.0)
                note = f"2-stage pipelined (separate arch; clk={r['clk_period_ns']}ns, Fmax={r['Fmax_MHz_est']} MHz, latency=3 cyc incl. I/O regs; dyn@100MHz_eq={dyn_100eq_mw:.2f} mW; GSR holds first 31 cyc=0, post-GSR 19,969/19,969 exact match to A2); {acc_src}"
            else:
                note = f'V2 OOC 100%-SAIF @100MHz; {acc_src} (xz=0)'
            if nm.startswith('V2_') or nm.startswith('V2C_'):
                note += '; decoupled (F_r8 < F_ppa)'
            rows.append({
                'category': 'V2 Pipelined (Separate)' if is_pipe else 'V2 Combinational (Vivado 2026.1 OOC)',
                'design': nm,
                'arch_type': r['arch_type'],
                'LUT': int(r['LUT']),
                'FF': int(r['FF']),
                'CARRY8': int(r['CARRY8']),
                'delay_ns': round(dly, 3),
                'logic_delay_ns': round(float(r['logic_delay_ns']), 3),
                'route_delay_ns': round(float(r['route_delay_ns']), 3),
                'dyn_power_mW': round(dyn_mw, 2),
                'clb_logic_mW': round(float(r['clb_hi_res_W']) * 1000.0, 2),
                'signals_mW': round(float(r['sig_hi_res_W']) * 1000.0, 2),
                'PDP_pJ': round(pdp, 2),
                'ADP_LUT_ns': round(int(r['LUT']) * dly, 1),
                'saif_match_pct': float(r['saif_matched_pct']),
                'fallback_12500': int(r['fallback_12500_nets']),
                'MED_1M': med_val,
                'NMED_2_31_1M': nmed_val,
                'MRED_pct_1M': round(mred_val, 4),
                'PRED_le_2pct_1M': round(pred_val, 4),
                'notes': note,
            })

    df_out = pd.DataFrame(rows)
    df_pub = pd.DataFrame(PUBLISHED_PAPER)
    df_v1_32 = df_v1[df_v1['width'] == 32].copy()

    out_xlsx = OUT / 'final_v1_v2_comparison.xlsx'
    with pd.ExcelWriter(out_xlsx, engine='openpyxl') as xw:
        df_out.to_excel(xw, index=False, sheet_name='16x16_V1_vs_V2')
        df_v1_32.to_excel(xw, index=False, sheet_name='32x32_V1_Baseline')
        df_pub.to_excel(xw, index=False, sheet_name='Guo2026_Published')
        if not df_tvt.empty:
            df_tvt.to_excel(xw, index=False, sheet_name='TrackB_TrainValTest')
    df_out.to_csv(OUT / 'final_16x16_v1_vs_v2.csv', index=False)

    # Generate 3 required Pareto plots for combinational 16x16 approximate designs (unified 1M accuracy & 100%-SAIF OOC)
    comb = df_out[(df_out['arch_type'] == 'combinational') & (~df_out['design'].str.contains('Exact')) & df_out['NMED_2_31_1M'].notna()].copy()
    v1_pts = comb[comb['category'].str.startswith('Reproduced V1')]
    v2_b = comb[comb['design'].str.startswith(('V2_', 'V2C_'))]
    v2_ad = comb[comb['design'].str.startswith(('A', 'D')) & (~comb['design'].str.startswith('ABM_'))]

    ex_row = df_out[df_out['design'] == 'Exact_16x16'].iloc[0]

    LABEL_OFFSETS = {
        'ABM_16x16_F14': (6, 4),
        'ABM_16x16_F16': (6, -10),
        'ABM_16x16_F18': (6, 6),
        'ABM_16x16_F20': (6, 4),
        'V2_16x16_Fr8_18_Fp_20': (6, 6),
        'V2C_16x16_Fr8_18_Fp_20_C8': (-60, -14),
        'V2_16x16_Fr8_16_Fp_18': (6, -12),
        'V2C_16x16_Fr8_16_Fp_18_C8': (-68, 8),
        'A2_16x16_F18_CARRY8': (-52, -13),
        'A3_16x16_F18_INFERRED': (-30, 8),
        'D1_16x16_F18_ISO_FREE': (-42, 8),
        'D2_16x16_F18_ISO_KEEP': (-36, -14),
    }

    for xcol, xlabel, fname, title in [
        ('LUT', 'Post-Route OOC CLB LUTs', 'pareto_16x16_nmed_vs_lut.png', '16×16 Accuracy vs Area (1M Pairs, OOC xcvu065-ffvc1517-3-e)'),
        ('delay_ns', 'Post-Route OOC Fabric Delay (ns)', 'pareto_16x16_nmed_vs_delay.png', '16×16 Accuracy vs Delay (1M Pairs, OOC Fabric Only)'),
        ('PDP_pJ', 'Dynamic PDP (pJ = mW × ns, 100%-SAIF Zero-Delay)', 'pareto_16x16_nmed_vs_pdp.png', '16×16 Accuracy vs PDP (1M Pairs, 100%-SAIF OOC)'),
    ]:
        fig, ax = plt.subplots(figsize=(8.6, 5.4))
        ax.scatter(v1_pts[xcol], v1_pts['NMED_2_31_1M'], s=85, color='#191970', marker='o', label='V1 ABM (F14–F20)', zorder=4)
        for _, r in v1_pts.iterrows():
            dx, dy = LABEL_OFFSETS.get(r['design'], (5, 4))
            ax.annotate(r['design'].replace('ABM_16x16_', ''), (r[xcol], r['NMED_2_31_1M']),
                        xytext=(dx, dy), textcoords='offset points', fontsize=7.8, color='#191970', fontweight='bold')
        if not v2_b.empty:
            ax.scatter(v2_b[xcol], v2_b['NMED_2_31_1M'], s=105, color='#008080', marker='D', label='V2 Decoupled / Combined', zorder=5)
            for _, r in v2_b.iterrows():
                lbl = r['design'].replace('V2_16x16_', '').replace('V2C_16x16_', 'V2C:').replace('_Fp_', '/').replace('Fr8_', '')
                dx, dy = LABEL_OFFSETS.get(r['design'], (5, -10))
                ax.annotate(lbl, (r[xcol], r['NMED_2_31_1M']),
                            xytext=(dx, dy), textcoords='offset points', fontsize=7.2, color='#006666')
        if not v2_ad.empty:
            ax.scatter(v2_ad[xcol], v2_ad['NMED_2_31_1M'], s=75, color='#CC6600', marker='^', label='V2 Track A/D (F18 base)', zorder=4)
            for _, r in v2_ad.iterrows():
                lbl = r['design'].replace('_16x16_F18_', '_')
                dx, dy = LABEL_OFFSETS.get(r['design'], (-10, 7))
                ax.annotate(lbl, (r[xcol], r['NMED_2_31_1M']),
                            xytext=(dx, dy), textcoords='offset points', fontsize=7.0, color='#994400')
        ax.axvline(ex_row[xcol], color='crimson', linestyle='--', linewidth=1.1, label=f"Exact_16x16 ({ex_row[xcol]})")
        ax.set_yscale('log')
        ax.set_xlabel(xlabel)
        ax.set_ylabel('NMED = MED / 2^31 (1M pairs, log scale, lower is better)')
        ax.set_title(title)
        ax.margins(x=0.14, y=0.16)
        ax.grid(True, which='both', alpha=0.3)
        ax.legend(fontsize=8, loc='best')
        plt.tight_layout()
        plt.savefig(OUT / fname, dpi=170)
        plt.close()

    print(f'Wrote {out_xlsx}, final_16x16_v1_vs_v2.csv, and 3 Pareto plots to {OUT}')


if __name__ == '__main__':
    main()
