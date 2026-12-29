#!/usr/bin/env python3
"""Run read-only physical FPGA analysis on existing routed DCPs (no re-synthesis!)."""
from pathlib import Path
import csv, re, subprocess

ROOT = Path(__file__).resolve().parents[1]
VIV = str(Path(r'C:\AMDDesignTools\2026.1\Vivado\bin\vivado.bat'))
TCL = str(ROOT / 'docs' / 'extract_physical_fpga_metrics.tcl')
OUT = ROOT / 'docs' / 'data' / 'physical_reports'
OUT.mkdir(parents=True, exist_ok=True)

TARGETS = [
    ('Exact_16x16', ROOT / 'v1_baseline/RESULTS/fair_baseline/Exact_16x16/Exact_16x16_ooc_routed.dcp'),
    ('ABM_16x16_F14', ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_16x16_F14/ABM_16x16_F14_ooc_routed.dcp'),
    ('ABM_16x16_F18', ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_16x16_F18/ABM_16x16_F18_ooc_routed.dcp'),
    ('ABM_16x16_F20', ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_16x16_F20/ABM_16x16_F20_ooc_routed.dcp'),
    ('V2C_16x16_Fr8_18_Fp_20_C8', ROOT / 'v2/RESULTS/V2C_16x16_Fr8_18_Fp_20_C8/V2C_16x16_Fr8_18_Fp_20_C8_ooc_routed.dcp'),
    ('V2C_16x16_Fr8_16_Fp_18_C8', ROOT / 'v2/RESULTS/V2C_16x16_Fr8_16_Fp_18_C8/V2C_16x16_Fr8_16_Fp_18_C8_ooc_routed.dcp'),
    ('A3_16x16_F18_INFERRED', ROOT / 'v2/RESULTS/A3_16x16_F18_INFERRED/A3_16x16_F18_INFERRED_ooc_routed.dcp'),
    ('A4_16x16_F18_PIPE2', ROOT / 'v2/RESULTS/A4_16x16_F18_PIPE2/A4_16x16_F18_PIPE2_ooc_routed.dcp'),
    ('D2_16x16_F18_ISO_KEEP', ROOT / 'v2/RESULTS/D2_16x16_F18_ISO_KEEP/D2_16x16_F18_ISO_KEEP_ooc_routed.dcp'),
    ('Exact_32x32', ROOT / 'v1_baseline/RESULTS/fair_baseline/Exact_32x32/Exact_32x32_ooc_routed.dcp'),
    ('ABM_32x32_F30', ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_32x32_F30/ABM_32x32_F30_ooc_routed.dcp'),
    ('ABM_32x32_F50', ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_32x32_F50/ABM_32x32_F50_ooc_routed.dcp'),
]

rows = []
for name, dcp in TARGETS:
    if not dcp.exists():
        print(f'[SKIP] missing {dcp}')
        continue
    if not (OUT / f'{name}_design_analysis.rpt').exists():
        print(f'[{name}] Extracting high-fanout + congestion + logic levels...')
        r = subprocess.run([VIV, '-mode', 'batch', '-source', TCL, '-log', str(OUT / f'{name}.log'), '-nojournal',
                            '-tclargs', name, str(dcp), str(OUT)], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            print(f'[WARN] {name} rc={r.returncode}: {r.stdout[-300:]}')
            continue
    util = (OUT / f'{name}_phys_util.rpt').read_text(errors='ignore')
    hf = (OUT / f'{name}_high_fanout.rpt').read_text(errors='ignore')
    da = (OUT / f'{name}_design_analysis.rpt').read_text(errors='ignore')
    lut = int(re.search(r'CLB LUTs\*?\s*\|\s*([0-9,]+)', util).group(1).replace(',', ''))
    clb_m = re.search(r'CLB\s*\|\s*([0-9,]+)', util)
    clb_cnt = int(clb_m.group(1).replace(',', '')) if clb_m else -1
    ff_m = re.search(r'CLB Registers\s*\|\s*([0-9,]+)', util)
    ff_cnt = int(ff_m.group(1).replace(',', '')) if ff_m else 0
    c8 = int(re.search(r'CARRY8\s*\|\s*([0-9,]+)', util).group(1).replace(',', ''))
    # Parse max fanout net from high_fanout table
    hf_m = re.search(r'\|\s*(\S+)\s*\|\s*([0-9]+)\s*\|', hf.split('High Fanout Nets')[1] if 'High Fanout Nets' in hf else hf)
    hf_net = hf_m.group(1) if hf_m else 'N/A'
    hf_val = int(hf_m.group(2)) if hf_m else -1
    # Check congestion level
    cong_m = re.search(r'Global Congestion.*?Level\s*:\s*(\S+)', da, re.S)
    cong_str = 'No congestion (Level 0)'
    m_cl = re.search(r'Max\s+Congestion\s+Level.*?([0-9]+)', da, re.S)
    if 'No congestion' in da or 'congestion level is 0' in da.lower():
        cong_str = 'Level 0 (none)'
    elif re.search(r'Level\s+([1-9])', da):
        cong_str = 'Level ' + re.search(r'Level\s+([1-9])', da).group(1)
    # Parse max logic level from Logic Level Distribution or Timing Path
    ll_m = re.search(r'Logic Levels:\s*([0-9]+)', da)
    ll_val = int(ll_m.group(1)) if ll_m else -1
    if ll_val < 0:
        ll_nums = re.findall(r'\|\s*\d+\s*\|\s*\d+\s*\|', da)
        # Try finding table of Logic Level Bins
        m_bins = re.search(r'Logic Level Distribution.*?(?=\n\n|\Z)', da, re.S)
        if m_bins:
            ll_val = 'see_rpt'
    rows.append({
        'design': name, 'LUT': lut, 'FF': ff_cnt, 'CARRY8': c8, 'CLB_slices': clb_cnt,
        'top_fanout_net': hf_net, 'max_fanout': hf_val,
        'logic_levels_worst': ll_val, 'congestion': cong_str,
    })
    print(f'  {name:26s} | LUT={lut:4d} CLB={clb_cnt:3d} C8={c8:2d} FF={ff_cnt:3d} | maxFO={hf_val:3d} ({hf_net}) | LL={ll_val} | {cong_str}')

if rows:
    out_csv = ROOT / 'docs' / 'data' / 'fpga_physical_analysis_summary.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    print(f'Wrote {out_csv} ({len(rows)} rows)')
