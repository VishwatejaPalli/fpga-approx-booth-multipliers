#!/usr/bin/env python3
"""Merge fair_ooc_baseline_summary.csv into v1_baseline/RESULTS/all_configurations_summary.{csv,xlsx}
and compute verified fair savings vs Exact_* without overwriting raw V1 report columns.
"""
from pathlib import Path
import csv
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / 'v1_baseline' / 'RESULTS'
FAIR_CSV = RES / 'fair_baseline' / 'fair_ooc_baseline_summary.csv'
MAIN_CSV = RES / 'all_configurations_summary.csv'
MAIN_XLSX = RES / 'all_configurations_summary.xlsx'


def main():
    df_main = pd.read_csv(MAIN_CSV)
    df_fair = pd.read_csv(FAIR_CSV)

    # Drop any old ooc_ columns before merging cleanly
    keep_cols = [c for c in df_main.columns if not c.startswith(('ooc_', 'fair_'))]
    df_main = df_main[keep_cols]
    df = df_main.merge(df_fair, on=['project', 'width'], how='left')

    # Compute verified fair % savings vs Exact_16x16 / Exact_32x32 (OOC fabric delay, 100%-SAIF dyn power, PDP, LUT, CARRY8)
    ex_map = {}
    for w in (16, 32):
        sub = df[df['project'] == f'Exact_{w}x{w}']
        if len(sub) == 1 and pd.notna(sub.iloc[0]['ooc_delay_ns']):
            ex_map[w] = sub.iloc[0]

    fair_pdp_pj, fair_lut_pct, fair_c8_pct, fair_dly_pct, fair_dyn_pct, fair_pdp_pct, fair_flag = [], [], [], [], [], [], []
    for _, r in df.iterrows():
        w = int(r['width'])
        if pd.isna(r['ooc_delay_ns']) or w not in ex_map:
            fair_pdp_pj.append(None); fair_lut_pct.append(None); fair_c8_pct.append(None)
            fair_dly_pct.append(None); fair_dyn_pct.append(None); fair_pdp_pct.append(None); fair_flag.append('PENDING')
            continue
        dyn = float(r['ooc_dyn_hi_res_W']) if r['ooc_dyn_hi_res_W'] >= 0 else float(r['ooc_dynamic_power_W'])
        dly = float(r['ooc_delay_ns'])
        pdp = dyn * dly * 1000.0  # pJ per operation @ 100 MHz equiv (actually mW * ns = pJ)
        ex = ex_map[w]
        ex_dyn = float(ex['ooc_dyn_hi_res_W']) if ex['ooc_dyn_hi_res_W'] >= 0 else float(ex['ooc_dynamic_power_W'])
        ex_dly = float(ex['ooc_delay_ns'])
        ex_pdp = ex_dyn * ex_dly * 1000.0
        fair_pdp_pj.append(round(pdp, 3))
        fair_lut_pct.append(round((r['ooc_LUT'] - ex['ooc_LUT']) / ex['ooc_LUT'] * 100.0, 2))
        fair_c8_pct.append(round((r['ooc_CARRY8'] - ex['ooc_CARRY8']) / ex['ooc_CARRY8'] * 100.0, 2))
        fair_dly_pct.append(round((dly - ex_dly) / ex_dly * 100.0, 2))
        fair_dyn_pct.append(round((dyn - ex_dyn) / ex_dyn * 100.0, 2))
        fair_pdp_pct.append(round((pdp - ex_pdp) / ex_pdp * 100.0, 2))
        ok = (r['ooc_saif_matched_pct'] >= 98.0) and (int(r['ooc_fallback_12500_nets']) == 0)
        fair_flag.append('VALIDATED_SAIF_100' if ok else f"CHECK_SAIF_{r['ooc_saif_matched_pct']}_FB{r['ooc_fallback_12500_nets']}")

    df['fair_ooc_PDP_pJ'] = fair_pdp_pj
    df['fair_LUT_vs_Exact_pct'] = fair_lut_pct
    df['fair_CARRY8_vs_Exact_pct'] = fair_c8_pct
    df['fair_delay_vs_Exact_pct'] = fair_dly_pct
    df['fair_dyn_pwr_vs_Exact_pct'] = fair_dyn_pct
    df['fair_PDP_vs_Exact_pct'] = fair_pdp_pct
    df['fair_saif_validation'] = fair_flag

    df.to_csv(MAIN_CSV, index=False)
    df.to_excel(MAIN_XLSX, index=False, sheet_name='All_9_Configs')
    print(f'Updated {MAIN_CSV} and {MAIN_XLSX} ({len(df)} rows)')
    cols = ['project', 'ooc_LUT', 'ooc_CARRY8', 'ooc_delay_ns', 'ooc_dyn_hi_res_W', 'fair_ooc_PDP_pJ', 'ooc_saif_matched_pct', 'ooc_fallback_12500_nets', 'fair_dyn_pwr_vs_Exact_pct', 'fair_delay_vs_Exact_pct', 'fair_saif_validation']
    print(df[cols].to_string(index=False))


if __name__ == '__main__':
    main()
