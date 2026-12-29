#!/usr/bin/env python3
"""Archive V1 baseline (non-destructively) into v1_baseline/ and build unified 9-project summary."""
from pathlib import Path
import csv
import math
import re
import shutil
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V1 = ROOT / 'v1_baseline'

PROJECTS = [
    ('Exact_16x16', 16, 0, 'exact'),
    ('ABM_16x16_F14', 16, 14, 'approx'),
    ('ABM_16x16_F16', 16, 16, 'approx'),
    ('ABM_16x16_F18', 16, 18, 'approx'),
    ('ABM_16x16_F20', 16, 20, 'approx'),
    ('Exact_32x32', 32, 0, 'exact'),
    ('ABM_32x32_F30', 32, 30, 'approx'),
    ('ABM_32x32_F40', 32, 40, 'approx'),
    ('ABM_32x32_F50', 32, 50, 'approx'),
]


def copy_if_exists(src: Path, dst: Path):
    if src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def parse_float(pattern, text):
    m = re.search(pattern, text, re.I | re.M)
    if not m:
        return None
    try:
        return float(m.group(1).replace(',', '').lstrip('<'))
    except Exception:
        return None


def parse_int(pattern, text):
    v = parse_float(pattern, text)
    return int(round(v)) if v is not None else None


def parse_timing_report(path: Path, is_routed: bool):
    if not path.exists():
        return {}
    txt = path.read_text(errors='ignore')
    if 'Slack:' not in txt:
        return {'total_delay_ns': 'PARSE_ERROR'}
    fp = txt.split('Slack:')[1]
    src = re.search(r'Source:\s+(\S+)', fp)
    dst = re.search(r'Destination:\s+(\S+)', fp)
    d = re.search(
        r'Data Path Delay:\s+([0-9.]+)\s*ns\s*\(\s*logic\s+([0-9.]+)\s*ns\s*\([^)]*\)\s*,?\s*route\s+([0-9.]+)\s*ns',
        fp,
        re.I,
    )
    out = {
        'startpoint': src.group(1) if src else 'PARSE_ERROR',
        'endpoint': dst.group(1) if dst else 'PARSE_ERROR',
        'total_delay_ns': float(d.group(1)) if d else 'PARSE_ERROR',
        'logic_delay_ns': float(d.group(2)) if d else 'PARSE_ERROR',
        'route_delay_ns': float(d.group(3)) if d else 'PARSE_ERROR',
    }
    if is_routed and d:
        total = float(d.group(1))
        m_in = re.search(r'IBUFCTRL_INST/O\s+net\s+\([^)]+\)\s+([0-9.]+)\s+([0-9.]+)', fp)
        m_out = re.search(r'net\s+\(fo=1,\s+routed\)\s+([0-9.]+)\s+([0-9.]+)\s+product_OBUF\[\d+\]\s', fp)
        if m_in and m_out:
            pad_in = float(m_in.group(2))
            t_last_cell = float(m_out.group(2)) - float(m_out.group(1))
            pad_out = total - t_last_cell
            fabric = t_last_cell - pad_in
            out['pad_in_ns'] = round(pad_in, 3)
            out['fabric_only_delay_ns'] = round(fabric, 3)
            out['pad_out_ns'] = round(pad_out, 3)
    return out


def parse_power_report(path: Path):
    if not path.exists():
        return {}
    txt = path.read_text(errors='ignore')
    m_match = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', txt)
    matched_pct = float(m_match.group(1)) if m_match else None
    clb_raw = re.search(r'\|\s*CLB Logic\s*\|\s*(<?[0-9.]+)', txt)
    sig_raw = re.search(r'\|\s*Signals\s*\|\s*(<?[0-9.]+)', txt)
    io_raw = re.search(r'\|\s*I/O\s*\|\s*(<?[0-9.]+)', txt)
    return {
        'total_power_W': parse_float(r'Total On-Chip Power(?:\s*\(W\))?\s*[:|]\s*([0-9.]+)', txt),
        'dynamic_power_W': parse_float(r'Dynamic(?:\s*\(W\))?\s*[:|]\s*([0-9.]+)', txt),
        'static_power_W': parse_float(r'Device Static(?:\s*\(W\))?\s*[:|]\s*([0-9.]+)', txt),
        'clb_logic_power_W': float(clb_raw.group(1).lstrip('<')) if clb_raw else None,
        'signals_power_W': float(sig_raw.group(1).lstrip('<')) if sig_raw else None,
        'io_power_W': float(io_raw.group(1).lstrip('<')) if io_raw else None,
        'saif_matched_pct': matched_pct,
        'saif_matched_nets': f'{m_match.group(2)}/{m_match.group(3)}' if m_match else 'PARSE_ERROR',
        'saif_quality_flag': 'OK' if (matched_pct is not None and matched_pct >= 95.0) else f'WARN_LOW_SAIF_{matched_pct}%',
    }


def archive_v1():
    # Create archive directory tree
    for sub in [
        'RTL', 'TESTBENCH', 'CONSTRAINTS',
        'REPORTS/TIMING', 'REPORTS/POWER', 'REPORTS/UTILIZATION',
        'RESULTS', 'SCRIPTS', 'PRESENTATION',
    ]:
        (V1 / sub).mkdir(parents=True, exist_ok=True)

    for name, width, F, kind in PROJECTS:
        p = ROOT / name
        if not p.exists():
            continue
        # RTL
        for f in (p / 'rtl').glob('*.v'):
            copy_if_exists(f, V1 / 'RTL' / name / f.name)
        # Testbench + stimulus + metrics script (skip large sim_results.csv to avoid duplicating >400 MB)
        for fname in ['tb_top.v', 'calculate_metrics.py', f'random_signed_{width}bit_numbers.txt']:
            copy_if_exists(p / 'sim' / fname, V1 / 'TESTBENCH' / name / fname)
        # Per-project Tcl script
        copy_if_exists(p / 'create_and_run.tcl', V1 / 'SCRIPTS' / name / 'create_and_run.tcl')
        # Raw reports sorted by category
        rdir = p / 'reports'
        if rdir.exists():
            for f in rdir.iterdir():
                if not f.is_file():
                    continue
                if 'timing' in f.name or 'io_paths' in f.name:
                    copy_if_exists(f, V1 / 'REPORTS' / 'TIMING' / f.name)
                elif 'power' in f.name or 'saif' in f.name or 'switching' in f.name:
                    copy_if_exists(f, V1 / 'REPORTS' / 'POWER' / f.name)
                elif 'utilization' in f.name:
                    copy_if_exists(f, V1 / 'REPORTS' / 'UTILIZATION' / f.name)
                elif 'accuracy' in f.name:
                    copy_if_exists(f, V1 / 'RESULTS' / 'per_project_accuracy' / f.name)

    # Root scripts and presentation files
    for s in ['aggregate_results.py', 'generate_paper_results.py', 'run_all_sequential.ps1', 'run_all_sequential.sh', 'HOW_TO_RUN.md']:
        copy_if_exists(ROOT / s, V1 / 'SCRIPTS' / s)
    if (ROOT / 'REPORT' / 'PPT').exists():
        for f in (ROOT / 'REPORT' / 'PPT').glob('*'):
            if f.is_file():
                copy_if_exists(f, V1 / 'PRESENTATION' / f.name)
        if (ROOT / 'REPORT' / 'PPT' / 'images').exists():
            for f in (ROOT / 'REPORT' / 'PPT' / 'images').glob('*'):
                if f.is_file():
                    copy_if_exists(f, V1 / 'PRESENTATION' / 'images' / f.name)


def build_summary():
    rows = []
    for name, width, F, kind in PROJECTS:
        p = ROOT / name
        rdir = p / 'reports'
        row = {
            'project': name,
            'kind': kind,
            'width': width,
            'F': F if kind == 'approx' else 'exact',
            'config_params': f'N={width}, F={F}' if kind == 'approx' else f'N={width}, exact (* use_dsp="no" *)',
            'fpga_part': 'xcvu065-ffvc1517-3-e',
            'vivado_version': '2026.1',
            'clock_constraints': 'none (combinational I/O paths)',
            'test_vector_count': 1000000,
            'power_methodology': 'behav_SAIF + default_12.5_fallback (see saif_quality_flag)',
        }
        # Accuracy CSV
        acc_path = rdir / f'{name}_accuracy.csv'
        if acc_path.exists():
            with acc_path.open(newline='') as f:
                acc = next(csv.DictReader(f), {})
            for k in [
                'samples', 'simulation_status', 'exact_matches', 'accuracy_pct',
                'error_probability_pct', 'MED_mean_error_distance', 'NMED',
                'NMED_2_2n_minus_1', 'MRED_nonzero_reference', 'MRED_pct',
                'PRED_gt_2pct_nonzero_reference_pct', 'PRED_le_2pct_nonzero_reference_pct',
                'mean_signed_error', 'max_absolute_error', 'zero_reference_samples',
            ]:
                v = acc.get(k, '')
                try:
                    row[k] = float(v) if k != 'simulation_status' and v != '' else v
                except Exception:
                    row[k] = v
            row['NMED_2_2n_minus_2'] = row.pop('NMED', '')
            row['MED'] = row.pop('MED_mean_error_distance', '')
            row['PRED_le_2pct'] = row.pop('PRED_le_2pct_nonzero_reference_pct', '')
            row['PRED_gt_2pct'] = row.pop('PRED_gt_2pct_nonzero_reference_pct', '')
        else:
            row['simulation_status'] = 'NOT_RUN'

        # Utilization
        for stage in ['post_synth', 'post_route']:
            upath = rdir / f'{name}_{stage}_utilization.rpt'
            if upath.exists():
                utxt = upath.read_text(errors='ignore')
                row[f'{stage}_LUT'] = parse_int(r'(?:CLB|Slice)\s+LUTs\*?\s*\|\s*([0-9,]+)', utxt)
                row[f'{stage}_FF'] = parse_int(r'(?:CLB|Slice)\s+Registers\s*\|\s*([0-9,]+)', utxt)
                row[f'{stage}_CARRY8'] = parse_int(r'CARRY8\s*\|\s*([0-9,]+)', utxt)
                row[f'{stage}_DSP'] = parse_int(r'DSPs?\s*\|\s*([0-9,]+)', utxt)
                row[f'{stage}_BRAM'] = parse_float(r'Block RAM Tile\s*\|\s*([0-9.,]+)', utxt)

        # Timing
        ts = parse_timing_report(rdir / f'{name}_post_synth_io_paths.rpt', is_routed=False)
        for k, v in ts.items():
            row[f'post_synth_{k}'] = v
        tr = parse_timing_report(rdir / f'{name}_post_route_io_paths.rpt', is_routed=True)
        for k, v in tr.items():
            row[f'post_route_{k}'] = v

        # Timing summary WNS/TNS
        tsum_path = rdir / f'{name}_post_route_timing_summary.rpt'
        if tsum_path.exists():
            tsum = tsum_path.read_text(errors='ignore')
            wns = parse_float(r'WNS\s*\(ns\)\s*[:|]?\s*(-?[0-9.]+)', tsum)
            tns = parse_float(r'TNS\s*\(ns\)\s*[:|]?\s*(-?[0-9.]+)', tsum)
            row['WNS_ns'] = wns if wns is not None else 'UNCONSTRAINED'
            row['TNS_ns'] = tns if tns is not None else 'UNCONSTRAINED'

        # Power
        for stage in ['post_synth', 'post_route']:
            pwr = parse_power_report(rdir / f'{name}_{stage}_power_saif.rpt')
            for k, v in pwr.items():
                row[f'{stage}_{k}'] = v

        # Efficiency (note: PDP using V1 power is flagged if SAIF < 95%)
        lut_r = row.get('post_route_LUT')
        d_r = row.get('post_route_total_delay_ns')
        d_fab = row.get('post_route_fabric_only_delay_ns')
        lp_s = row.get('post_synth_clb_logic_power_W')
        d_s = row.get('post_synth_total_delay_ns')
        if isinstance(lut_r, (int, float)) and isinstance(d_r, (int, float)):
            row['ADP_route_LUT_ns'] = round(lut_r * d_r, 2)
        if isinstance(lut_r, (int, float)) and isinstance(d_fab, (int, float)):
            row['ADP_fabric_LUT_ns'] = round(lut_r * d_fab, 2)
        if isinstance(lp_s, (int, float)) and isinstance(d_s, (int, float)):
            row['PDP_post_synth_logic_mW_ns_UNVALIDATED'] = round(lp_s * 1000.0 * d_s, 3)

        rows.append(row)

    # Compute % savings vs matching Exact baseline
    exact_by_w = {r['width']: r for r in rows if r['kind'] == 'exact'}
    for r in rows:
        ex = exact_by_w.get(r['width'])
        if not ex or r['kind'] == 'exact':
            r['lut_savings_vs_exact_pct'] = 0.0
            r['carry8_savings_vs_exact_pct'] = 0.0
            r['total_delay_savings_vs_exact_pct'] = 0.0
            r['fabric_delay_savings_vs_exact_pct'] = 0.0
            r['power_comparison_status'] = 'BASELINE_LOW_SAIF'
            continue
        r['lut_savings_vs_exact_pct'] = round((r['post_route_LUT'] / ex['post_route_LUT'] - 1.0) * 100.0, 2)
        r['carry8_savings_vs_exact_pct'] = round((r['post_route_CARRY8'] / ex['post_route_CARRY8'] - 1.0) * 100.0, 2)
        r['total_delay_savings_vs_exact_pct'] = round((r['post_route_total_delay_ns'] / ex['post_route_total_delay_ns'] - 1.0) * 100.0, 2)
        r['fabric_delay_savings_vs_exact_pct'] = round((r['post_route_fabric_only_delay_ns'] / ex['post_route_fabric_only_delay_ns'] - 1.0) * 100.0, 2)
        r['power_comparison_status'] = 'INVALID_V1_SAIF_MISMATCH_SEE_AUDIT'

    out_dir = V1 / 'RESULTS'
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(out_dir / 'all_configurations_summary.csv', index=False)

    defs = [
        {'metric': 'MED', 'definition': 'Mean absolute error distance: (1/M) * sum(|P_hat - P_ref|)'},
        {'metric': 'NMED_2_2n_minus_1', 'definition': 'Paper-compatible NMED: MED / 2^(2n-1)'},
        {'metric': 'NMED_2_2n_minus_2', 'definition': 'Alternative NMED: MED / 2^(2n-2)'},
        {'metric': 'MRED_pct', 'definition': 'Mean relative error (%) over non-zero exact references'},
        {'metric': 'PRED_le_2pct', 'definition': '% of non-zero-reference samples with relative error <= 2%'},
        {'metric': 'fabric_only_delay_ns', 'definition': 'Internal CLB/CARRY8/routing delay excluding INBUF/IBUFCTRL/OBUF & pad nets'},
        {'metric': 'saif_quality_flag', 'definition': 'OK if >=95% design nets matched SAIF; WARN otherwise'},
        {'metric': 'PDP_post_synth_logic_mW_ns_UNVALIDATED', 'definition': 'Flagged UNVALIDATED in V1 due to 5-8% SAIF match on Exact vs 88-91% on ABM and 1000:1 a/b toggle asymmetry'},
    ]
    with pd.ExcelWriter(out_dir / 'all_configurations_summary.xlsx', engine='openpyxl') as xw:
        df.to_excel(xw, index=False, sheet_name='All 9 V1 Results')
        pd.DataFrame(defs).to_excel(xw, index=False, sheet_name='Metric Definitions')

    readme = """# V1 Baseline Archive (Read-Only Snapshot)

- **Tool:** AMD Vivado Design Suite `2026.1` (win64)
- **FPGA Part:** `xcvu065-ffvc1517-3-e` (Virtex UltraScale, speed `-3`, temp `E`)
- **Projects (9 total):** `Exact_16x16`, `ABM_16x16_F14/16/18/20`, `Exact_32x32`, `ABM_32x32_F30/40/50`
- **Clock Constraints:** None (combinational I/O path reporting; `WNS`/`TNS` are `UNCONSTRAINED`)
- **Accuracy Stimulus:** `1,000 x 1,000 = 1,000,000` ordered pairs from `random_signed_{16,32}bit_numbers.txt`
- **Note on Raw Reports:** Original project folders remain untouched. Large `sim_results.csv` files remain in `<project>/sim/` to avoid duplicating >400 MB.

## Known V1 Measurement Caveats (Audit Findings)
1. **Power/SAIF Mismatch:** `Exact_16x16` (8% SAIF match) and `Exact_32x32` (5% match) fell back to `default_toggle_rate 12.5` (`signal rate = 12500`, ~250x higher than SAIF `b[*]` rate `~50`). Also `tb_top.v` held `mul_A` fixed for 1,000 cycles (`a[*]` rate `~0.05` vs `b[*]` rate `~50`). Re-measure power with shuffled independent pairs and post-synth functional netlist SAIF before citing `%` power savings.
2. **Unconstrained I/O Delay:** 60%-68% of 16x16 total I/O delay is pad + pad-routing delay; see `post_route_fabric_only_delay_ns` and upcoming `OOC` / registered runs.

## Reproduction Commands
```powershell
cd <project_dir>
& 'C:\\AMDDesignTools\\2026.1\\Vivado\\bin\\vivado.bat' -mode batch -source create_and_run.tcl -log <project>.log -journal <project>.jou
cd ..
python v1_baseline/SCRIPTS/build_v1_archive_and_summary.py
```
"""
    (V1 / 'README.md').write_text(readme, encoding='utf-8')
    print(f'Archived V1 and wrote 9-project summary to {out_dir}')
    print(df[['project', 'width', 'F', 'post_route_LUT', 'lut_savings_vs_exact_pct', 'post_route_CARRY8', 'post_route_total_delay_ns', 'post_route_fabric_only_delay_ns', 'fabric_delay_savings_vs_exact_pct', 'post_synth_saif_matched_pct']].to_string(index=False))


if __name__ == '__main__':
    archive_v1()
    build_summary()
