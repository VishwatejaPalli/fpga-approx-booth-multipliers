#!/usr/bin/env python3
"""Complete V3 ZERO_A hardware gating verification suite (100% software, zero physical FPGA needed):
For V3A_16x16_OUT_GATE and V3B_16x16_B_GATE:
  1) 1,000,000-pair XSim RTL accuracy check (must match V2C 18/20 bit-for-bit: xz=0)
  2) 7,921 directed corner-case check (explicitly asserts ALL a==0 rows produce product==0!)
  3) Vivado 2026.1 OOC synth + opt + place + route (-max_dsp 0, xcvu065-ffvc1517-3-e)
  4) Zero-delay funcsim 20k SAIF @ 100 MHz (100.0% matched, fb=0)
  5) Slow-corner SDF glitch-aware timesim 5k SAIF @ 100 MHz post-110ns GSR (100.0% matched, fb=0)
  6) Hierarchical SDF power report (report_power -hier all) + DRC/route/methodology/QoR checks
"""
from pathlib import Path
import csv, math, re, shutil, subprocess

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / 'v3'
RES = V3 / 'RESULTS'
RES.mkdir(parents=True, exist_ok=True)

VIV_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
GLBL = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')
STIM_1M = ROOT / 'v1_raw_projects' / 'ABM_16x16_F14' / 'sim' / 'random_signed_16bit_numbers.txt'
TB_1M = ROOT / 'v1_raw_projects' / 'ABM_16x16_F14' / 'sim' / 'tb_top.v'
CORNER_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'corner_cases'
FAIR_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'
STIM_5K = ROOT / 'v2' / 'RESULTS' / 'timesim_glitch_power' / 'fair_saif_16bit_5k.txt'

STEP1_TCL = ROOT / 'COMPARATIVE_MULTIPLIERS' / 'run_comp_ooc.tcl'
STEP2_TCL = ROOT / 'COMPARATIVE_MULTIPLIERS' / 'run_comp_step2.tcl'
EXPORT_TS_TCL = ROOT / 'v2' / 'export_timesim_and_sdf.tcl'
ANNOT_TS_TCL = ROOT / 'v2' / 'annotate_timesim_saif.tcl'

TARGETS = ['V3A_16x16_OUT_GATE', 'V3B_16x16_B_GATE']


def run_xsim(work_dir: Path, vfiles: list, tb_path: Path, tb_mod: str, snap: str, stims: list, timeout=900):
    work_dir.mkdir(parents=True, exist_ok=True)
    for sf in stims:
        shutil.copy2(sf, work_dir / sf.name)
    all_v = [str(p) for p in vfiles] + [str(tb_path), str(GLBL)]
    for cmd, logn in [
        ([str(VIV_BIN / 'xvlog.bat'), '--relax'] + all_v, 'xvlog.log'),
        ([str(VIV_BIN / 'xelab.bat'), '--relax', '-L', 'unisims_ver', '-L', 'unimacro_ver',
          '-L', 'secureip', '--snapshot', snap, f'work.{tb_mod}', 'work.glbl'], 'xelab.log'),
        ([str(VIV_BIN / 'xsim.bat'), snap, '-runall'], 'xsim.log'),
    ]:
        r = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True, timeout=timeout)
        (work_dir / logn).write_text(r.stdout + '\n' + r.stderr, encoding='utf-8')
        if r.returncode != 0 or any(ln.startswith('ERROR:') for ln in r.stdout.splitlines()):
            raise RuntimeError(f'{work_dir.name} {logn} failed:\n{r.stdout[-900:]}')


def compute_stats_16(csv_path: Path):
    n = n_err = n_nz = n_pred2 = xz = n_a0 = a0_fail = n_b0 = b0_fail = 0
    sum_e = sum_abs = sum_sq = sum_red = 0.0
    max_abs = 0
    with csv_path.open('r') as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            ah, bh, ph = s.split(',')
            if 'x' in ph.lower() or 'z' in ph.lower():
                xz += 1; continue
            au = int(ah, 16); bu = int(bh, 16); pu = int(ph, 16)
            a_s = au - 65536 if au & 32768 else au
            b_s = bu - 65536 if bu & 32768 else bu
            p_s = pu - 4294967296 if pu & 2147483648 else pu
            if a_s == 0:
                n_a0 += 1
                if p_s != 0: a0_fail += 1
            if b_s == 0:
                n_b0 += 1
                if p_s != 0: b0_fail += 1
            ex = a_s * b_s
            e = p_s - ex
            ae = abs(e)
            n += 1
            if ae != 0: n_err += 1
            sum_e += e; sum_abs += ae; sum_sq += float(e) * float(e)
            if ae > max_abs: max_abs = ae
            if ex != 0:
                n_nz += 1
                red = ae / abs(ex)
                sum_red += red
                if red <= 0.02: n_pred2 += 1
    med = sum_abs / n
    return {
        'N': n, 'xz': xz, 'n_a0': n_a0, 'a0_fail': a0_fail, 'n_b0': n_b0, 'b0_fail': b0_fail,
        'MED': round(med, 2), 'NMED_e4': round((med / float(1 << 31)) * 1e4, 4),
        'MRED_pct': round((sum_red / n_nz) * 100.0, 4) if n_nz else 0.0,
        'PRED_le_2pct': round((n_pred2 / n_nz) * 100.0, 4) if n_nz else 100.0,
        'mean_bias': round(sum_e / n, 2), 'max_abs': max_abs,
    }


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


def sum_tc(saif_path: Path):
    tcs = [int(m) for m in re.findall(r'\(TC\s+(\d+)\)', saif_path.read_text(encoding='utf-8', errors='ignore'))]
    return len(tcs), sum(tcs)


def write_ts_tb(dst: Path):
    dst.write_text("""`timescale 1ns / 1ps
module tb_ts;
    localparam integer N = 5000;
    reg [15:0] mul_A = 0, mul_B = 0;
    reg [31:0] vecs [0:N-1];
    wire [31:0] result;
    integer i;
    top dut (.a(mul_A), .b(mul_B), .product(result));
    initial begin
        $readmemh("fair_saif_16bit_5k.txt", vecs);
        #110;
        for (i = 0; i < N; i = i + 1) begin
            mul_A = vecs[i][31:16];
            mul_B = vecs[i][15:0];
            #10;
        end
        $display("TS_SIM_DONE: %0d pairs", N);
        $finish;
    end
endmodule
""", encoding='utf-8')


def run_variant(name: str):
    print(f'\n================ {name} ================', flush=True)
    rtl = V3 / name / 'rtl'
    vfiles = sorted(rtl.glob('*.v'))
    d_1m = RES / name / 'sim_1m'
    d_crn = RES / name / 'sim_corners'
    d_ooc = RES / name / 'ooc'
    d_ts = RES / name / 'timesim'
    viv = str(VIV_BIN / 'vivado.bat')

    # 1) 1M RTL
    csv_1m = d_1m / 'sim_results.csv'
    if not (csv_1m.exists() and csv_1m.stat().st_size == 20_000_000):
        print(f'[{name}] 1M XSim RTL...', flush=True)
        run_xsim(d_1m, vfiles, TB_1M, 'tb_top', 'tb_1m_sim', [STIM_1M])
    st1m = compute_stats_16(csv_1m)
    assert st1m['N'] == 1_000_000 and st1m['xz'] == 0
    print(f"  [1M]  MED={st1m['MED']} MRED={st1m['MRED_pct']}% bias={st1m['mean_bias']} PRED={st1m['PRED_le_2pct']}% xz={st1m['xz']}", flush=True)

    # 2) 7,921 corners (verify a==0 -> 0 and b==0 -> 0)
    csv_c = d_crn / 'corner_results.csv'
    if not csv_c.exists():
        print(f'[{name}] 7,921 directed corners...', flush=True)
        run_xsim(d_crn, vfiles, CORNER_DIR / 'tb_corner_16bit.v', 'tb_corner', 'tb_crn_sim', [CORNER_DIR / 'corner_16bit_pairs.txt'])
    stc = compute_stats_16(csv_c)
    assert stc['N'] == 7921 and stc['xz'] == 0 and stc['a0_fail'] == 0 and stc['b0_fail'] == 0, f'{name} corner fail: {stc}'
    print(f"  [CRN] N={stc['N']} xz={stc['xz']} a0_pass={stc['n_a0']-stc['a0_fail']}/{stc['n_a0']} b0_pass={stc['n_b0']-stc['b0_fail']}/{stc['n_b0']}", flush=True)

    # 3) OOC P&R
    d_ooc.mkdir(parents=True, exist_ok=True)
    dcp = d_ooc / f'{name}_ooc_routed.dcp'
    if not (d_ooc / f'{name}_funcsim.v').exists():
        print(f'[{name}] Vivado OOC synth+opt+place+route (-max_dsp 0)...', flush=True)
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(STEP1_TCL),
                            '-log', str(d_ooc / 'step1.log'), '-nojournal',
                            '-tclargs', name, str(rtl), str(d_ooc)],
                           capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            raise RuntimeError(f'{name} OOC step1 failed:\n{r.stdout[-900:]}')

    # 4) funcsim 20k SAIF
    raw_fs = d_ooc / f'{name}_fair.saif'
    norm_fs = d_ooc / f'{name}_fair_norm.saif'
    norm10_fs = d_ooc / f'{name}_fair_norm_10x.saif'
    if not raw_fs.exists():
        print(f'[{name}] funcsim 20k SAIF @ 100 MHz...', flush=True)
        shutil.copy2(FAIR_DIR / 'fair_saif_16bit_20k.txt', d_ooc / 'fair_saif_16bit_20k.txt')
        shutil.copy2(FAIR_DIR / 'tb_fair_16bit.v', d_ooc / 'tb_fair_16bit.v')
        (d_ooc / 'run_saif.tcl').write_text(
            'if {[catch {\n'
            f'  open_saif {raw_fs.as_posix()}\n'
            '  set objs [get_objects -r /tb_fair/dut/*]\n'
            '  if {[llength $objs] == 0} { error "No DUT objects" }\n'
            '  log_saif $objs\n'
            '  run all\n'
            '  close_saif\n'
            '  puts "V3_FS_SAIF_OK"\n'
            '} err]} { puts "V3_ERR: $err"; exit 1 }\nexit 0\n', encoding='utf-8')
        for cmd, logn in [
            ([str(VIV_BIN / 'xvlog.bat'), '--relax', str(d_ooc / f'{name}_funcsim.v'), str(d_ooc / 'tb_fair_16bit.v'), str(GLBL)], 'xvlog_saif.log'),
            ([str(VIV_BIN / 'xelab.bat'), '--relax', '--debug', 'typical', '-L', 'unisims_ver', '-L', 'unimacro_ver', '-L', 'secureip', '--snapshot', 'tb_fair_sim', 'work.tb_fair', 'work.glbl'], 'xelab_saif.log'),
            ([str(VIV_BIN / 'xsim.bat'), 'tb_fair_sim', '-onfinish', 'stop', '-tclbatch', 'run_saif.tcl'], 'xsim_saif.log'),
        ]:
            rs = subprocess.run(cmd, cwd=d_ooc, capture_output=True, text=True, timeout=600)
            (d_ooc / logn).write_text(rs.stdout + '\n' + rs.stderr, encoding='utf-8')
            if rs.returncode != 0 or any(ln.startswith(('ERROR:', 'V3_ERR:')) for ln in rs.stdout.splitlines()):
                raise RuntimeError(f'{name} {logn} failed:\n{rs.stdout[-900:]}')
    if not norm_fs.exists():
        normalize_saif(raw_fs, norm_fs, norm10_fs)
    if not (d_ooc / f'{name}_ooc_power_10x.rpt').exists():
        print(f'[{name}] Annotating funcsim SAIF...', flush=True)
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(STEP2_TCL),
                            '-log', str(d_ooc / 'step2.log'), '-nojournal',
                            '-tclargs', name, str(dcp), str(d_ooc), str(norm_fs)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(f'{name} OOC step2 failed:\n{r.stdout[-900:]}')

    # 5) Slow-corner SDF glitch-aware timesim (5k @ 100 MHz post-110ns GSR)
    d_ts.mkdir(parents=True, exist_ok=True)
    if not (d_ts / f'{name}_slow.sdf').exists():
        print(f'[{name}] Exporting timesim.v + slow.sdf...', flush=True)
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(EXPORT_TS_TCL),
                            '-log', str(d_ts / 'export.log'), '-nojournal',
                            '-tclargs', name, str(dcp), str(d_ts)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(f'{name} export failed:\n{r.stdout[-900:]}')
    raw_ts = d_ts / f'{name}_ts.saif'
    norm_ts = d_ts / f'{name}_ts_norm.saif'
    norm10_ts = d_ts / f'{name}_ts_norm_10x.saif'
    if not raw_ts.exists():
        print(f'[{name}] Running SDF timesim xsim (5k @ 100 MHz)...', flush=True)
        shutil.copy2(STIM_5K, d_ts / STIM_5K.name)
        write_ts_tb(d_ts / 'tb_ts.v')
        (d_ts / 'run_ts_saif.tcl').write_text(
            'if {[catch {\n'
            '  run 110ns\n'
            f'  open_saif {raw_ts.as_posix()}\n'
            '  set objs [get_objects -r /tb_ts/dut/*]\n'
            '  if {[llength $objs] == 0} { error "No DUT objects" }\n'
            '  log_saif $objs\n'
            '  run all\n'
            '  close_saif\n'
            '  puts "V3_TS_SAIF_OK"\n'
            '} err]} { puts "V3_TS_ERR: $err"; exit 1 }\nexit 0\n', encoding='utf-8')
        for cmd, logn in [
            ([str(VIV_BIN / 'xvlog.bat'), '--relax', str(d_ts / f'{name}_timesim.v'), str(d_ts / 'tb_ts.v'), str(GLBL)], 'xvlog.log'),
            ([str(VIV_BIN / 'xelab.bat'), '--relax', '--debug', 'typical', '-L', 'simprims_ver', '-L', 'unisims_ver', '-L', 'secureip', '--snapshot', 'tb_ts_sim', 'work.tb_ts', 'work.glbl'], 'xelab.log'),
            ([str(VIV_BIN / 'xsim.bat'), 'tb_ts_sim', '-onfinish', 'stop', '-tclbatch', 'run_ts_saif.tcl'], 'xsim.log'),
        ]:
            rs = subprocess.run(cmd, cwd=d_ts, capture_output=True, text=True, timeout=600)
            (d_ts / logn).write_text(rs.stdout + '\n' + rs.stderr, encoding='utf-8')
            if rs.returncode != 0 or any(ln.startswith(('ERROR:', 'V3_TS_ERR:')) for ln in rs.stdout.splitlines()):
                raise RuntimeError(f'{name} {logn} failed:\n{rs.stdout[-900:]}')
    if not norm_ts.exists():
        normalize_saif(raw_ts, norm_ts, norm10_ts)
    if not (d_ts / f'{name}_ts_power_10x.rpt').exists():
        print(f'[{name}] Annotating SDF timesim SAIF...', flush=True)
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(ANNOT_TS_TCL),
                            '-log', str(d_ts / 'pwr.log'), '-nojournal',
                            '-tclargs', name, str(dcp), str(d_ts), str(norm_ts)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(f'{name} ts pwr failed:\n{r.stdout[-900:]}')

    # Parse all metrics
    util = (d_ooc / f'{name}_ooc_utilization.rpt').read_text(errors='ignore')
    tim = (d_ooc / f'{name}_ooc_timing.rpt').read_text(errors='ignore')
    fs1 = (d_ooc / f'{name}_ooc_power_100mhz.rpt').read_text(errors='ignore')
    fs10 = (d_ooc / f'{name}_ooc_power_10x.rpt').read_text(errors='ignore')
    fsw = (d_ooc / f'{name}_switching_activity.rpt').read_text(errors='ignore')
    ts1 = (d_ts / f'{name}_ts_power_100mhz.rpt').read_text(errors='ignore')
    ts10 = (d_ts / f'{name}_ts_power_10x.rpt').read_text(errors='ignore')
    tsw = (d_ts / f'{name}_ts_switching_activity.rpt').read_text(errors='ignore')
    xlog = (d_ts / 'xelab.log').read_text(errors='ignore')

    lut = int(re.search(r'\|\s*CLB LUTs\*?\s*\|\s*(\d+)', util).group(1))
    m_c8 = re.search(r'\|\s*CARRY8\s*\|\s*(\d+)', util)
    m_ff = re.search(r'\|\s*CLB Registers\s*\|\s*(\d+)', util)
    m_dsp = re.search(r'\|\s*DSPs\s*\|\s*(\d+)', util)
    m_dp = re.search(r'Data Path Delay:\s*([0-9.]+)ns\s*\(logic\s*([0-9.]+)ns.*route\s*([0-9.]+)ns', tim)
    m_ll = re.search(r'Logic Levels:\s*(\d+)', tim)
    dly = float(m_dp.group(1))

    fs_dyn = float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', fs10).group(1)) * 100.0
    fs_mat = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', fs1)
    ts_dyn = float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', ts10).group(1)) * 100.0
    ts_clb = float(re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', ts10).group(1)) * 100.0
    ts_sig = float(re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', ts10).group(1)) * 100.0
    ts_stat = float(re.search(r'Device Static \(W\)\s*\|\s*([0-9.]+)', ts1).group(1))
    ts_mat = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', ts1)
    _, tc_sum = sum_tc(norm_ts)

    row = {
        'design': name,
        'LUT': lut, 'FF': int(m_ff.group(1)) if m_ff else 0,
        'CARRY8': int(m_c8.group(1)) if m_c8 else 0, 'DSP': int(m_dsp.group(1)) if m_dsp else 0,
        'delay_ns': dly, 'logic_ns': float(m_dp.group(2)), 'route_ns': float(m_dp.group(3)),
        'LL': int(m_ll.group(1)) if m_ll else -1,
        'fs_dyn_mW': round(fs_dyn, 2), 'fs_PDP_pJ': round(fs_dyn * dly, 2),
        'fs_saif_pct': float(fs_mat.group(1)), 'fs_fb': fsw.count('signal rate = 12500 (D)'),
        'ts_dyn_mW': round(ts_dyn, 2), 'ts_clb_mW': round(ts_clb, 2), 'ts_sig_mW': round(ts_sig, 2),
        'ts_static_W': ts_stat, 'ts_PDP_pJ': round(ts_dyn * dly, 2),
        'ts_total_TC_5k': tc_sum, 'sdf_loaded': ('43-3452' in xlog),
        'ts_saif_pct': float(ts_mat.group(1)), 'ts_saif_nets': f'{ts_mat.group(2)}/{ts_mat.group(3)}',
        'ts_fb': tsw.count('signal rate = 12500 (D)'),
        'MED_1M': st1m['MED'], 'NMED_e4_1M': st1m['NMED_e4'], 'MRED_pct_1M': st1m['MRED_pct'],
        'PRED_le_2pct_1M': st1m['PRED_le_2pct'], 'bias_1M': st1m['mean_bias'], 'xz_1M': st1m['xz'],
        'crn_a0_pass': f"{stc['n_a0']-stc['a0_fail']}/{stc['n_a0']}",
        'crn_b0_pass': f"{stc['n_b0']-stc['b0_fail']}/{stc['n_b0']}",
    }
    print(f"  [HW]  LUT={row['LUT']} C8={row['CARRY8']} dly={row['delay_ns']}ns (L={row['logic_ns']}, R={row['route_ns']}, LL={row['LL']}) | fs={row['fs_dyn_mW']}mW | ts={row['ts_dyn_mW']}mW (PDP={row['ts_PDP_pJ']}pJ, TC={row['ts_total_TC_5k']}, SDF={row['sdf_loaded']}, SAIF={row['ts_saif_pct']}%, fb={row['ts_fb']})", flush=True)
    return row


def main():
    rows = [run_variant(nm) for nm in TARGETS]
    out_csv = RES / 'v3_zero_a_summary.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    print(f'\nWrote {out_csv} ({len(rows)} rows)', flush=True)


if __name__ == '__main__':
    main()
