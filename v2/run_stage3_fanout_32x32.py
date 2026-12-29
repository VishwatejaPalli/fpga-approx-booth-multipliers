#!/usr/bin/env python3
"""Stage 3: Controlled High-Fanout Replication & Timing Optimization on 32x32 F30.
Compares against V1 baseline ABM_32x32_F30 (818 LUT, 31 C8, 5.860 ns [L=2.444, R=3.416], 17.0 mW, maxFO=100 b[28]):
  1) F30_BASE_CONSTR     : unmodified RTL + set_max_delay 4.5 (isolates timing-driven P&R from fanout replication)
  2) F30_PHYSOPT_EXPLORE : unmodified RTL + set_max_delay 4.5 + phys_opt_design -directive Explore
  3) F30_FO24_PHYSOPT    : unmodified RTL + -fanout_limit 24 + set_max_delay 4.5 + phys_opt_design -fanout_opt
  4) F30_REPL3_B_NOCONST : explicit DONT_TOUCH LUT1 4-way split on b[28], b[25], b[22] (NO max_delay, pure RTL isolation)
  5) F30_REPL3_B_CONSTR  : explicit DONT_TOUCH LUT1 4-way split on b[28], b[25], b[22] + set_max_delay 4.5
Uses identical 20,000-pair 32-bit uniform random stimulus & 100%-matched funcsim SAIF (fb=0).
"""
from pathlib import Path
import csv, re, shutil, subprocess

ROOT = Path(__file__).resolve().parents[1]
VIV_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
GLBL = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')
SRC_RTL = ROOT / 'v1_raw_projects' / 'ABM_32x32_F30' / 'rtl'
STIM_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'
OUT = ROOT / 'v2' / 'RESULTS' / 'stage3_timing_32x32'
OUT.mkdir(parents=True, exist_ok=True)


def build_repl3_rtl(dst_rtl: Path):
    """Copy ABM_32x32_F30/rtl and split b[28], b[25], b[22] into 4 DONT_TOUCH LUT1 buffers each,
    evenly distributing PP loads across the 4 replicas (~25 FO each instead of 88-100).
    """
    dst_rtl.mkdir(parents=True, exist_ok=True)
    for f in SRC_RTL.glob('*.v'):
        shutil.copy2(f, dst_rtl / f.name)
    am_path = dst_rtl / 'Approxi_Mult.v'
    txt = am_path.read_text(encoding='utf-8')
    # Add buffer declarations & LUT1 replicas right after 'wire [34:0] PP9;'
    decl_lines = ['\n// Stage 3: Explicit 4-way LUT1 fanout replication on b[28], b[25], b[22]']
    for bn in (28, 25, 22):
        decl_lines.append(f'wire b{bn}_r0, b{bn}_r1, b{bn}_r2, b{bn}_r3;')
        for k in range(4):
            decl_lines.append(
                f'(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b{bn}_r{k} (.I0(b[{bn}]), .O(b{bn}_r{k}));'
            )
    marker = 'wire [34:0] PP9;'
    assert marker in txt, 'Missing PP9 marker'
    txt = txt.replace(marker, marker + '\n' + '\n'.join(decl_lines), 1)
    # Round-robin replace occurrences of b[28], b[25], b[22] ONLY inside module body (after buffer declarations)
    split_idx = txt.index('Triple_A_Generation Tri_a')
    head, body = txt[:split_idx], txt[split_idx:]
    for bn in (28, 25, 22):
        ctr = [0]
        def repl(_m):
            r = f'b{bn}_r{ctr[0] % 4}'
            ctr[0] += 1
            return r
        body = re.sub(rf'\bb\[{bn}\]', repl, body)
        print(f'  b[{bn}] split across 4 LUT1 buffers: {ctr[0]} sink references (~{(ctr[0]+3)//4} per buffer)')
    am_path.write_text(head + body, encoding='utf-8')


def normalize_saif(raw: Path, norm: Path, norm10: Path):
    s = raw.read_text(encoding='utf-8', errors='ignore')
    pat = re.compile(r'\(\\\\([^ \t\r\n]+?)\\\s+\(')
    n_rep = len(pat.findall(s))
    n = pat.sub(r'(\1 (', s)
    norm.write_text(n, encoding='utf-8')
    n10 = re.sub(r'\(DURATION\s+(\d+)\)', lambda m: f'(DURATION {int(m.group(1))//10})', n)
    n10 = re.sub(r'\((T[01XZB])\s+(\d+)\)', lambda m: f'({m.group(1)} {int(m.group(2))//10})', n10)
    norm10.write_text(n10, encoding='utf-8')
    return n_rep


def parse_metrics(name: str, d: Path):
    util = (d / f'{name}_ooc_utilization.rpt').read_text(errors='ignore')
    tim = (d / f'{name}_ooc_timing.rpt').read_text(errors='ignore')
    da = (d / f'{name}_design_analysis.rpt').read_text(errors='ignore')
    hf = (d / f'{name}_high_fanout.rpt').read_text(errors='ignore')
    p1 = (d / f'{name}_ooc_power_100mhz.rpt').read_text(errors='ignore')
    p10 = (d / f'{name}_ooc_power_10x.rpt').read_text(errors='ignore')
    sw = (d / f'{name}_switching_activity.rpt').read_text(errors='ignore')

    lut = int(re.search(r'\|\s*CLB LUTs\*?\s*\|\s*(\d+)', util).group(1))
    m_c8 = re.search(r'\|\s*CARRY8\s*\|\s*(\d+)', util)
    c8 = int(m_c8.group(1)) if m_c8 else 0
    m_dp = re.search(r'Data Path Delay:\s*([0-9.]+)ns\s*\(logic\s*([0-9.]+)ns.*route\s*([0-9.]+)ns', tim)
    m_ll = re.search(r'Logic Levels:\s*(\d+)', tim)
    m_sp = re.search(r'Source:\s*(\S+)', tim)
    m_ep = re.search(r'Destination:\s*(\S+)', tim)
    m_rt = re.search(r'^\|\s*[^\n]*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', da, re.M)
    # Parse top 3 fanout nets from report_high_fanout_nets
    fo_matches = re.findall(r'\|\s*([^\s|]+)\s*\|\s*(\d+)\s*\|', hf)
    top3_fo = ', '.join(f'{n}({c})' for n, c in fo_matches[:3]) if fo_matches else 'N/A'
    max_fo = int(fo_matches[0][1]) if fo_matches else -1

    m_mat = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', p1)
    dyn_mw = float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', p10).group(1)) * 100.0
    clb_mw = float(re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', p10).group(1)) * 100.0
    sig_mw = float(re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', p10).group(1)) * 100.0
    stat_w = float(re.search(r'Device Static \(W\)\s*\|\s*([0-9.]+)', p10).group(1))
    fb = sw.count('signal rate = 12500 (D)')

    tot_ns = float(m_dp.group(1))
    return {
        'variant': name,
        'LUT': lut, 'CARRY8': c8,
        'total_delay_ns': tot_ns,
        'logic_delay_ns': float(m_dp.group(2)),
        'route_delay_ns': float(m_dp.group(3)),
        'logic_levels': int(m_ll.group(1)) if m_ll else -1,
        'startpoint': m_sp.group(1) if m_sp else 'N/A',
        'endpoint': m_ep.group(1) if m_ep else 'N/A',
        'max_fanout': max_fo,
        'top3_fanout': top3_fo,
        'dyn_mW': round(dyn_mw, 2), 'clb_mW': round(clb_mw, 2), 'sig_mW': round(sig_mw, 2),
        'static_W': stat_w, 'PDP_pJ': round(dyn_mw * tot_ns, 2),
        'saif_match_pct': float(m_mat.group(1)) if m_mat else -1.0,
        'fb_12500': fb,
    }


def main():
    repl_rtl = OUT / 'rtl_repl3_b'
    if not (repl_rtl / 'Approxi_Mult.v').exists():
        print('Building explicit LUT1 4-way replicated RTL for b[28], b[25], b[22]...')
        build_repl3_rtl(repl_rtl)

    runs = [
        ('F30_BASE_CONSTR',     SRC_RTL,  'base_constr'),
        ('F30_PHYSOPT_EXPLORE', SRC_RTL,  'physopt_explore'),
        ('F30_FO24_PHYSOPT',    SRC_RTL,  'fo24'),
        ('F30_REPL3_B_NOCONST', repl_rtl, 'repl3_noconstr'),
        ('F30_REPL3_B_CONSTR',  repl_rtl, 'base_constr'),
    ]

    viv = str(VIV_BIN / 'vivado.bat')
    xvlog = str(VIV_BIN / 'xvlog.bat')
    xelab = str(VIV_BIN / 'xelab.bat')
    xsim = str(VIV_BIN / 'xsim.bat')
    rows = []
    for name, rtl_dir, mode in runs:
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        if not (d / f'{name}_funcsim.v').exists():
            print(f'[{name}] Running OOC synth+place+route (mode={mode})...')
            r = subprocess.run([viv, '-mode', 'batch', '-source', str(ROOT / 'v2/run_stage3_ooc.tcl'),
                                '-log', str(d / 'step1.log'), '-nojournal',
                                '-tclargs', name, str(rtl_dir), str(d), mode],
                               capture_output=True, text=True, timeout=900)
            if r.returncode != 0:
                raise RuntimeError(f'{name} step1 failed:\n{r.stdout[-900:]}')

        raw_saif = d / f'{name}_fair.saif'
        norm_saif = d / f'{name}_fair_norm.saif'
        norm10_saif = d / f'{name}_fair_norm_10x.saif'
        if not raw_saif.exists():
            print(f'[{name}] Simulating funcsim (20k pairs, 100 MHz) for SAIF...')
            shutil.copy2(STIM_DIR / 'fair_saif_32bit_20k.txt', d / 'fair_saif_32bit_20k.txt')
            shutil.copy2(STIM_DIR / 'tb_fair_32bit.v', d / 'tb_fair_32bit.v')
            tcl = d / 'run_saif.tcl'
            tcl.write_text(
                'if {[catch {\n'
                f'  open_saif {raw_saif.as_posix()}\n'
                '  set objs [get_objects -r /tb_fair/dut/*]\n'
                '  if {[llength $objs] == 0} { error "No DUT objects" }\n'
                '  log_saif $objs\n'
                '  run all\n'
                '  close_saif\n'
                '  puts "S3_SAIF_OK"\n'
                '} err]} {\n'
                '  puts "S3_TCL_ERR: $err"\n'
                '  exit 1\n'
                '}\n'
                'exit 0\n', encoding='utf-8'
            )
            for cmd, logn in [
                ([xvlog, '--relax', str(d / f'{name}_funcsim.v'), str(d / 'tb_fair_32bit.v'), str(GLBL)], 'xvlog.log'),
                ([xelab, '--relax', '--debug', 'typical', '-L', 'unisims_ver', '-L', 'unimacro_ver',
                  '-L', 'secureip', '--snapshot', 'tb_fair_sim', 'work.tb_fair', 'work.glbl'], 'xelab.log'),
                ([xsim, 'tb_fair_sim', '-onfinish', 'stop', '-tclbatch', 'run_saif.tcl'], 'xsim.log'),
            ]:
                rs = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=600)
                (d / logn).write_text(rs.stdout + '\n' + rs.stderr, encoding='utf-8')
                if rs.returncode != 0 or any(ln.startswith(('ERROR:', 'S3_TCL_ERR:')) for ln in rs.stdout.splitlines()):
                    raise RuntimeError(f'{name} {logn} failed:\n{rs.stdout[-900:]}')

        if not norm_saif.exists():
            nrep = normalize_saif(raw_saif, norm_saif, norm10_saif)
            print(f'[{name}] Normalized {nrep} escaped SAIF net names.')

        if not (d / f'{name}_ooc_power_10x.rpt').exists():
            print(f'[{name}] Annotating SAIF & reporting power...')
            r = subprocess.run([viv, '-mode', 'batch', '-source', str(ROOT / 'v2/run_stage3_step2.tcl'),
                                '-log', str(d / 'step2.log'), '-nojournal',
                                '-tclargs', name, str(d / f'{name}_ooc_routed.dcp'), str(d), str(norm_saif)],
                               capture_output=True, text=True, timeout=300)
            if r.returncode != 0:
                raise RuntimeError(f'{name} step2 failed:\n{r.stdout[-900:]}')

        row = parse_metrics(name, d)
        rows.append(row)
        print(f"  [{name:20s}] LUT={row['LUT']} C8={row['CARRY8']} | {row['total_delay_ns']:.3f}ns (L={row['logic_delay_ns']:.3f}, R={row['route_delay_ns']:.3f}, LL={row['logic_levels']}) | maxFO={row['max_fanout']} | {row['dyn_mW']:.2f}mW | PDP={row['PDP_pJ']:.2f}pJ | SAIF={row['saif_match_pct']}% fb={row['fb_12500']}")

    out_csv = OUT / 'stage3_32x32_f30_fanout_summary.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    print(f'Wrote {out_csv} ({len(rows)} rows)')


if __name__ == '__main__':
    main()
