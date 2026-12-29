#!/usr/bin/env python3
"""Generate paper-ready CSV, XLSX, and plots in results_v2/ from summary/all_configurations_summary.csv."""
from pathlib import Path
import csv
import math
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
SRC_CSV = ROOT / 'summary' / 'all_configurations_summary.csv'
OUT = ROOT / 'results_v2'
OUT.mkdir(exist_ok=True)

with SRC_CSV.open(newline='') as f:
    rows = list(csv.DictReader(f))

for r in rows:
    for k, v in list(r.items()):
        if k in ('project', 'simulation_status', 'post_route_WNS_ns', 'post_route_TNS_ns'):
            continue
        try:
            r[k] = int(v) if k in ('width', 'F', 'post_synth_LUT', 'post_synth_FF', 'post_synth_DSP', 'post_synth_CARRY8', 'post_route_LUT', 'post_route_FF', 'post_route_DSP', 'post_route_CARRY8', 'post_route_io_path_reports', 'saif_file_present', 'saif_size_bytes', 'post_synth_saif_unmatched_entries', 'post_route_saif_unmatched_entries') else float(v)
        except Exception:
            pass

df = pd.DataFrame(rows)
df.to_csv(OUT / 'all_configurations_summary.csv', index=False)

definitions = [
    {'metric': 'MAE / MED', 'definition': 'Mean absolute product error: (1/M) * sum(|P_hat - P_ref|)'},
    {'metric': 'NMED', 'definition': 'MAE / 2^(2n-2)'},
    {'metric': 'NMED_2_2n_minus_1', 'definition': 'Paper-compatible NMED: MAE / 2^(2n-1)'},
    {'metric': 'MRED_nonzero_reference', 'definition': 'Mean relative error over non-zero exact references (fraction)'},
    {'metric': 'MRED_pct', 'definition': 'MRED_nonzero_reference * 100 (%)'},
    {'metric': 'PRED_gt_2pct_nonzero_reference_pct', 'definition': 'Percentage of non-zero-reference samples with relative error > 2%'},
    {'metric': 'PRED_le_2pct_nonzero_reference_pct', 'definition': 'Paper-compatible PRED: 100 - PRED_gt_2pct (%)'},
    {'metric': 'post_synth_logic_power_W', 'definition': 'CLB Logic dynamic power (W) from post-synthesis SAIF-annotated report_power'},
    {'metric': 'post_synth_total_power_W', 'definition': 'Total On-Chip Power (W) = Dynamic + Device Static (post-synthesis)'},
    {'metric': 'post_route_io_max_delay_ns', 'definition': 'Worst combinational input-to-output Data Path Delay (ns) post-route'},
]

with pd.ExcelWriter(OUT / 'all_configurations_summary.xlsx', engine='openpyxl') as xw:
    df.to_excel(xw, index=False, sheet_name='All Results')
    pd.DataFrame(definitions).to_excel(xw, index=False, sheet_name='Metric Definitions')

# Line plots vs F separated by width
line_specs = [
    ('NMED_2_2n_minus_1', 'Paper-Compatible NMED vs F', 'NMED (MAE / 2^(2n-1))'),
    ('MRED_pct', 'MRED (%) vs F', 'MRED (%)'),
    ('PRED_le_2pct_nonzero_reference_pct', 'PRED (<= 2%) vs F', 'PRED <= 2% (%)'),
    ('post_synth_logic_power_W', 'Post-Synthesis CLB Logic Power vs F', 'Logic Power (W)'),
    ('post_route_LUT', 'Post-Route LUTs vs F', 'CLB LUTs'),
    ('post_route_io_max_delay_ns', 'Post-Route Combinational Max Delay vs F', 'Delay (ns)'),
]

for metric, title, ylabel in line_specs:
    by_width = {}
    for r in rows:
        v = r.get(metric, '')
        try:
            if v != '' and math.isfinite(float(v)):
                by_width.setdefault(r['width'], []).append((r['F'], float(v)))
        except Exception:
            pass
    if by_width:
        plt.figure()
        for w in sorted(by_width):
            pts = sorted(by_width[w])
            plt.plot([x for x, _ in pts], [y for _, y in pts], marker='o', label=f'{w}x{w}')
        plt.xlabel('F')
        plt.ylabel(ylabel)
        plt.title(title)
        plt.legend()
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(OUT / f'{metric}.png', dpi=180)
        plt.close()

# Pareto trade-off plots
pareto_specs = [
    ('post_route_LUT', 'NMED_2_2n_minus_1', 'Pareto: NMED vs Post-Route LUTs', 'Post-Route CLB LUTs', 'NMED (MAE / 2^(2n-1))', 'pareto_nmed_vs_lut.png'),
    ('post_route_io_max_delay_ns', 'NMED_2_2n_minus_1', 'Pareto: NMED vs Post-Route Delay', 'Post-Route Max Delay (ns)', 'NMED (MAE / 2^(2n-1))', 'pareto_nmed_vs_delay.png'),
]

for x_col, y_col, title, xlabel, ylabel, fname in pareto_specs:
    plt.figure()
    for w in sorted({r['width'] for r in rows}):
        sub = [r for r in rows if r['width'] == w]
        xs = [float(r[x_col]) for r in sub]
        ys = [float(r[y_col]) for r in sub]
        plt.plot(xs, ys, marker='o', label=f'{w}x{w}')
        for r in sub:
            plt.annotate(f"F={r['F']}", (float(r[x_col]), float(r[y_col])), textcoords='offset points', xytext=(5, 4), fontsize=8)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(OUT / fname, dpi=180)
    plt.close()

print('Wrote paper-ready results to', OUT)
