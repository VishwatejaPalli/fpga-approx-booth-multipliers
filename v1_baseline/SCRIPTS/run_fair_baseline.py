#!/usr/bin/env python3
"""Run fair OOC fabric-only timing + matched funcsim SAIF power for all 9 V1 configs."""
from pathlib import Path
import csv
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
VIV_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
GLBL = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')
STIM_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'
SCRIPTS = ROOT / 'v1_baseline' / 'SCRIPTS'
BASE_OUT = ROOT / 'v1_baseline' / 'RESULTS' / 'fair_baseline'
BASE_OUT.mkdir(parents=True, exist_ok=True)

PROJECTS = [
    ('Exact_16x16', 16),
    ('ABM_16x16_F14', 16),
    ('ABM_16x16_F16', 16),
    ('ABM_16x16_F18', 16),
    ('ABM_16x16_F20', 16),
    ('Exact_32x32', 32),
    ('ABM_32x32_F30', 32),
    ('ABM_32x32_F40', 32),
    ('ABM_32x32_F50', 32),
]


def parse_one(proj, width):
    d = BASE_OUT / proj
    util = (d / f'{proj}_ooc_utilization.rpt').read_text(errors='ignore')
    tim = (d / f'{proj}_ooc_timing.rpt').read_text(errors='ignore')
    pwr = (d / f'{proj}_ooc_power_fair_saif.rpt').read_text(errors='ignore')
    lut = int(re.search(r'CLB LUTs\*?\s*\|\s*([0-9,]+)', util).group(1).replace(',', ''))
    c8 = int(re.search(r'CARRY8\s*\|\s*([0-9,]+)', util).group(1).replace(',', ''))
    fp = tim.split('Slack:')[1]
    dm = re.search(r'Data Path Delay:\s+([0-9.]+)ns\s+\(logic\s+([0-9.]+)ns.*route\s+([0-9.]+)ns', fp)
    src = re.search(r'Source:\s+(\S+)', fp).group(1)
    dst = re.search(r'Destination:\s+(\S+)', fp).group(1)
    m_mat = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', pwr)
    sw_path = d / f'{proj}_ooc_switching_activity.rpt'
    n_fallback_12500 = 0
    if sw_path.exists():
        sw_txt = sw_path.read_text(errors='ignore')
        n_fallback_12500 = sw_txt.count('signal rate = 12500 (D)')
    tot = float(re.search(r'Total On-Chip Power \(W\)\s*\|\s*([0-9.]+)', pwr).group(1))
    dyn = float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', pwr).group(1))
    stat = float(re.search(r'Device Static \(W\)\s*\|\s*([0-9.]+)', pwr).group(1))
    clb = float(re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', pwr).group(1))
    sig = float(re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', pwr).group(1))
    p10_path = d / f'{proj}_ooc_power_fair_saif_10x.rpt'
    dyn_100mhz_hi_res = -1.0
    clb_hi_res = -1.0
    sig_hi_res = -1.0
    if p10_path.exists():
        p10 = p10_path.read_text(errors='ignore')
        dyn_100mhz_hi_res = round(float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', p10).group(1)) / 10.0, 5)
        clb_hi_res = round(float(re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', p10).group(1)) / 10.0, 5)
        sig_hi_res = round(float(re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', p10).group(1)) / 10.0, 5)
    return {
        'project': proj, 'width': width,
        'ooc_LUT': lut, 'ooc_CARRY8': c8,
        'ooc_delay_ns': float(dm.group(1)),
        'ooc_logic_delay_ns': float(dm.group(2)),
        'ooc_route_delay_ns': float(dm.group(3)),
        'ooc_startpoint': src, 'ooc_endpoint': dst,
        'ooc_total_power_W': tot, 'ooc_dynamic_power_W': dyn,
        'ooc_static_power_W': stat, 'ooc_clb_logic_power_W': clb,
        'ooc_signals_power_W': sig,
        'ooc_dyn_hi_res_W': dyn_100mhz_hi_res,
        'ooc_clb_hi_res_W': clb_hi_res,
        'ooc_sig_hi_res_W': sig_hi_res,
        'ooc_saif_matched_pct': float(m_mat.group(1)) if m_mat else -1.0,
        'ooc_saif_matched_nets': f'{m_mat.group(2)}/{m_mat.group(3)}' if m_mat else 'PARSE_ERROR',
        'ooc_fallback_12500_nets': n_fallback_12500,
    }


def run_project(proj, width):
    d = BASE_OUT / proj
    d.mkdir(parents=True, exist_ok=True)
    viv = str(VIV_BIN / 'vivado.bat')
    xvlog = str(VIV_BIN / 'xvlog.bat')
    xelab = str(VIV_BIN / 'xelab.bat')
    xsim = str(VIV_BIN / 'xsim.bat')

    if not (d / f'{proj}_funcsim.v').exists():
        print(f'[{proj}] Step 1: OOC synth + route + funcsim...')
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(SCRIPTS / 'run_fair_ooc_step1.tcl'),
                            '-log', str(d / 'step1.log'), '-nojournal',
                            '-tclargs', proj, str(ROOT)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f'{proj} Step 1 failed:\n{r.stdout[-1000:]}\n{r.stderr[-500:]}')

    if not (d / f'{proj}_fair.saif').exists():
        print(f'[{proj}] Simulating routed funcsim netlist (20k independent pairs)...')
        vec_name = f'fair_saif_{width}bit_20k.txt'
        shutil.copy2(STIM_DIR / vec_name, d / vec_name)
        sim_tcl = d / 'run_saif.tcl'
        saif_path = (d / f'{proj}_fair.saif').as_posix()
        sim_tcl.write_text(
            'if {[catch {\n'
            f'  open_saif {saif_path}\n'
            '  set objs [get_objects -r /tb_fair/dut/*]\n'
            '  puts "SAIF_OBJ_COUNT=[llength $objs]"\n'
            '  if {[llength $objs] == 0} { error "No DUT objects found" }\n'
            '  log_saif $objs\n'
            '  run all\n'
            '  close_saif\n'
            '  puts "SAIF_DONE_OK"\n'
            '} err]} {\n'
            '  puts "SAIF_TCL_ERROR: $err"\n'
            '  exit 1\n'
            '}\n'
            'exit 0\n', encoding='utf-8'
        )
        for cmd, logname in [
            ([xvlog, '--relax', str(d / f'{proj}_funcsim.v'), str(STIM_DIR / f'tb_fair_{width}bit.v'), str(GLBL)], 'xvlog.log'),
            ([xelab, '--relax', '--debug', 'typical', '-L', 'unisims_ver', '-L', 'unimacro_ver', '-L', 'secureip', '--snapshot', 'tb_fair_sim', 'work.tb_fair', 'work.glbl'], 'xelab.log'),
            ([xsim, 'tb_fair_sim', '-onfinish', 'stop', '-tclbatch', 'run_saif.tcl'], 'xsim.log'),
        ]:
            rs = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=600)
            (d / logname).write_text(rs.stdout + '\n' + rs.stderr, encoding='utf-8')
            if rs.returncode != 0 or any(ln.startswith(('ERROR:', 'SAIF_TCL_ERROR:')) for ln in rs.stdout.splitlines()):
                raise RuntimeError(f'{proj} {logname} failed:\n{rs.stdout[-1000:]}\n{rs.stderr[-500:]}')

    saif_raw = d / f'{proj}_fair.saif'
    saif_norm = d / f'{proj}_fair_norm.saif'
    saif_10x = d / f'{proj}_fair_norm_10x.saif'
    if not saif_norm.exists() or saif_raw.stat().st_mtime > saif_norm.stat().st_mtime:
        s = saif_raw.read_text(encoding='utf-8', errors='ignore')
        pat = re.compile(r'\(\\\\([^ \t\r\n]+?)\\\s+\(')
        n_rep = len(pat.findall(s))
        norm = pat.sub(r'(\1 (', s)
        saif_norm.write_text(norm, encoding='utf-8')
        print(f'[{proj}] Normalized {n_rep} escaped SAIF net names -> {saif_norm.name}')
    if not saif_10x.exists() or saif_norm.stat().st_mtime > saif_10x.stat().st_mtime:
        norm = saif_norm.read_text(encoding='utf-8', errors='ignore')
        # Scale DURATION and T0/T1/TX/TZ/TB by 1/10 (exact same static probabilities, 10x toggle rate -> 0.1 mW resolution)
        norm10 = re.sub(r'\(DURATION\s+(\d+)\)', lambda m: f'(DURATION {int(m.group(1))//10})', norm)
        norm10 = re.sub(r'\((T[01XZB])\s+(\d+)\)', lambda m: f'({m.group(1)} {int(m.group(2))//10})', norm10)
        saif_10x.write_text(norm10, encoding='utf-8')

    if not (d / f'{proj}_ooc_power_fair_saif.rpt').exists() or not (d / f'{proj}_ooc_power_fair_saif_10x.rpt').exists():
        print(f'[{proj}] Step 2: SAIF annotation + report_power...')
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(SCRIPTS / 'run_fair_ooc_step2.tcl'),
                            '-log', str(d / 'step2.log'), '-nojournal',
                            '-tclargs', proj, str(ROOT)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f'{proj} Step 2 failed:\n{r.stdout[-1000:]}\n{r.stderr[-500:]}')

    row = parse_one(proj, width)
    print(f"[{proj:14s}] LUT={row['ooc_LUT']:4d} C8={row['ooc_CARRY8']:2d} delay={row['ooc_delay_ns']:6.3f}ns (L={row['ooc_logic_delay_ns']:.3f},R={row['ooc_route_delay_ns']:.3f}) | dyn={row['ooc_dynamic_power_W']:.3f}W(hi={row['ooc_dyn_hi_res_W']:.4f}W) CLB={row['ooc_clb_hi_res_W']:.4f}W sig={row['ooc_sig_hi_res_W']:.4f}W | SAIF={row['ooc_saif_matched_pct']}%({row['ooc_saif_matched_nets']}) fb={row['ooc_fallback_12500_nets']}")
    return row


def main():
    selected = sys.argv[1:]
    targets = [p for p in PROJECTS if not selected or p[0] in selected]
    rows = []
    for proj, w in targets:
        rows.append(run_project(proj, w))
    # Write summary of all completed projects
    all_rows = []
    for proj, w in PROJECTS:
        if (BASE_OUT / proj / f'{proj}_ooc_power_fair_saif.rpt').exists():
            all_rows.append(parse_one(proj, w))
    if all_rows:
        out_csv = BASE_OUT / 'fair_ooc_baseline_summary.csv'
        with out_csv.open('w', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
            wr.writeheader()
            wr.writerows(all_rows)
        print(f'Wrote {out_csv} ({len(all_rows)} rows)')


if __name__ == '__main__':
    main()
