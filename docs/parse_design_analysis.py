from pathlib import Path
import csv, re

OUT = Path(__file__).resolve().parent / 'data' / 'physical_reports'
rows = []
for p in sorted(OUT.glob('*_design_analysis.rpt')):
    t = p.read_text(errors='ignore')
    name = p.stem.replace('_design_analysis', '')
    def g(pat):
        m = re.search(pat, t)
        return m.group(1).strip() if m else 'N/R'
    util = (OUT / f'{name}_phys_util.rpt').read_text(errors='ignore')
    lut = int(re.search(r'CLB LUTs\*?\s*\|\s*([0-9,]+)', util).group(1).replace(',', ''))
    clb_m = re.search(r'CLB\s*\|\s*([0-9,]+)', util)
    clb = int(clb_m.group(1).replace(',', '')) if clb_m else -1
    ff_m = re.search(r'CLB Registers\s*\|\s*([0-9,]+)', util)
    ff = int(ff_m.group(1).replace(',', '')) if ff_m else 0
    c8 = int(re.search(r'CARRY8\s*\|\s*([0-9,]+)', util).group(1).replace(',', ''))
    ll = g(r'\|\s*Logic Levels\s*\|\s*(\d+)\s*\|')
    rts = g(r'\|\s*Routes\s*\|\s*(\d+)\s*\|')
    hf_cp = g(r'\|\s*High Fanout\s*\|\s*(\d+)\s*\|')
    lpath = g(r'\|\s*Logical Path\s*\|\s*([^|]+)\|')
    cong = 'None > Level 5' if 'No congestion windows are found above level 5' in t else 'Check report'
    hf_p = OUT / f'{name}_high_fanout.rpt'
    top3 = []
    if hf_p.exists():
        ht = hf_p.read_text(errors='ignore').split('Driver Type')[-1]
        for line in ht.splitlines():
            m = re.match(r'\|\s*([^|\s]+)\s*\|\s*(\d+)\s*\|\s*\w+\s*\|', line)
            if m:
                top3.append(f'{m.group(1)} ({m.group(2)})')
                if len(top3) == 3: break
    row = {
        'design': name, 'LUT': lut, 'CLB': clb, 'FF': ff, 'CARRY8': c8,
        'logic_levels': ll, 'routes': rts, 'high_fo_on_crit_path': hf_cp,
        'top3_fanout_nets': ', '.join(top3), 'congestion': cong, 'logical_path': lpath,
    }
    rows.append(row)
    print(f"{name:26s} | LUT={lut:4d} CLB={clb:3d} C8={c8:2d} FF={ff:3d} | LL={ll:2s} Rts={rts:2s} HFcp={hf_cp:1s} | {', '.join(top3)}")

with (Path(__file__).resolve().parent / 'data' / 'fpga_physical_metrics_full.csv').open('w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    wr.writeheader(); wr.writerows(rows)
