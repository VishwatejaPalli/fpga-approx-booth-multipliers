#!/usr/bin/env python3
"""Run OOC synth/route + routed funcsim accuracy & 100%-SAIF-matched power for V2 16x16 variants."""
from pathlib import Path
import csv
import re
import shutil
import subprocess
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
VIV_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
GLBL = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')
STIM_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'
V2_DIR = ROOT / 'v2'
OUT_DIR = V2_DIR / 'RESULTS'
OUT_DIR.mkdir(parents=True, exist_ok=True)


def normalize_saif(src: Path, dst: Path) -> int:
    """Strip xsim's escaped-identifier wrapper (\\\\name\\ -> name) so Vivado read_saif matches internal funcsim nets."""
    s = src.read_text(encoding='utf-8', errors='ignore')
    pat = re.compile(r'\(\\\\([^ \t\r\n]+?)\\\s+\(')
    matches = len(pat.findall(s))
    norm = pat.sub(r'(\1 (', s)
    # Also unescape literal \[ and \] inside normal net identifiers ONLY if needed? No, Vivado keeps \[ \] for bus syntax.
    # Handle nested escaped slashes or leading single backslash produced by some xsim hierarchy nets:
    dst.write_text(norm, encoding='utf-8')
    return matches


def signed16(x):
    return x - 0x10000 if x >= 0x8000 else x


def signed32(x):
    return x - 0x100000000 if x >= 0x80000000 else x


def calc_sim_accuracy(csv_path: Path):
    rows_a, rows_b, rows_p = [], [], []
    xz = 0
    with csv_path.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(',')
            if len(parts) != 3:
                continue
            try:
                rows_a.append(signed16(int(parts[0], 16)))
                rows_b.append(signed16(int(parts[1], 16)))
                rows_p.append(signed32(int(parts[2], 16)))
            except ValueError:
                xz += 1
    a = np.array(rows_a, dtype=np.int64)
    b = np.array(rows_b, dtype=np.int64)
    p = np.array(rows_p, dtype=np.int64)
    ex = a * b
    err = p - ex
    nz = ex != 0
    return {
        'samples': len(a), 'xz': xz,
        'MED': float(np.mean(np.abs(err))),
        'NMED_2_31': float(np.mean(np.abs(err)) / (2 ** 31)),
        'bias': float(np.mean(err)),
        'MRED_pct': float(np.mean(np.abs(err[nz]) / np.abs(ex[nz])) * 100.0),
        'PRED_le_2pct': float(np.mean(np.abs(err[nz]) / np.abs(ex[nz]) <= 0.02) * 100.0),
        'max_abs': int(np.max(np.abs(err))),
        'exact_pct': float(np.mean(err == 0) * 100.0),
    }


def write_tb_comb(dst: Path, vec_name: str, out_csv: str, n: int):
    dst.write_text(f"""`timescale 1ns / 1ps
module tb_fair;
    localparam integer N = {n};
    reg [15:0] mul_A, mul_B;
    reg [31:0] vecs [0:N-1];
    wire [31:0] result;
    integer i, fd;
    top dut (.a(mul_A), .b(mul_B), .product(result));
    initial begin
        mul_A = 0; mul_B = 0;
        $readmemh("{vec_name}", vecs);
        fd = $fopen("{out_csv}", "w");
        for (i = 0; i < N; i = i + 1) begin
            mul_A = vecs[i][31:16];
            mul_B = vecs[i][15:0];
            #10;
            $fwrite(fd, "%04h,%04h,%08h\\n", mul_A, mul_B, result);
        end
        $fclose(fd);
        $display("FAIR_SIM_DONE: %0d independent pairs", N);
        $finish;
    end
endmodule
""", encoding='utf-8')


def write_tb_pipe2(dst: Path, vec_name: str, out_csv: str, n: int, clk_ns: float):
    half = clk_ns / 2.0
    dst.write_text(f"""`timescale 1ns / 1ps
module tb_fair;
    localparam integer N = {n};
    reg clk = 0;
    reg [15:0] mul_A = 0, mul_B = 0;
    reg [31:0] vecs [0:N-1];
    wire [31:0] result;
    integer i, fd;
    always #{half:.3f} clk = ~clk;
    top dut (.clk(clk), .a(mul_A), .b(mul_B), .product(result));
    initial begin
        $readmemh("{vec_name}", vecs);
        fd = $fopen("{out_csv}", "w");
        for (i = 0; i < N + 2; i = i + 1) begin
            @(negedge clk);
            if (i < N) begin
                mul_A = vecs[i][31:16];
                mul_B = vecs[i][15:0];
            end else begin
                mul_A = 0; mul_B = 0;
            end
            @(posedge clk);
            #0.1;
            // Latency: a_r/b_r (cycle 0->1) -> S_r (1->2) -> product (2->3 posedge => i=2)
            if (i >= 2) begin
                $fwrite(fd, "%04h,%04h,%08h\\n", vecs[i-2][31:16], vecs[i-2][15:0], result);
            end
        end
        $fclose(fd);
        $display("FAIR_SIM_DONE: %0d pipelined pairs", N);
        $finish;
    end
endmodule
""", encoding='utf-8')


def parse_reports(name: str, d: Path, is_pipe: bool, clk_ns: float):
    util = (d / f'{name}_ooc_utilization.rpt').read_text(errors='ignore')
    tim = (d / f'{name}_ooc_timing.rpt').read_text(errors='ignore')
    pwr = (d / f'{name}_ooc_power_fair_saif.rpt').read_text(errors='ignore')
    lut = int(re.search(r'CLB LUTs\*?\s*\|\s*([0-9,]+)', util).group(1).replace(',', ''))
    ff_m = re.search(r'CLB Registers\s*\|\s*([0-9,]+)', util)
    ff = int(ff_m.group(1).replace(',', '')) if ff_m else 0
    c8 = int(re.search(r'CARRY8\s*\|\s*([0-9,]+)', util).group(1).replace(',', ''))
    fp = tim.split('Slack')[1] if 'Slack' in tim else tim
    dm = re.search(r'Data Path Delay:\s+([0-9.]+)ns\s+\(logic\s+([0-9.]+)ns.*route\s+([0-9.]+)ns', fp)
    src = re.search(r'Source:\s+(\S+)', fp).group(1)
    dst = re.search(r'Destination:\s+(\S+)', fp).group(1)
    wns = 'NA'
    if is_pipe:
        wm = re.search(r'Slack\s*\([^)]*\)\s*:\s*([+-]?[0-9.]+)ns', tim)
        wns = float(wm.group(1)) if wm else 'PARSE_ERROR'
    m_mat = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', pwr)
    sw_p = d / f'{name}_ooc_switching_activity.rpt'
    fb12500 = sw_p.read_text(errors='ignore').count('signal rate = 12500 (D)') if sw_p.exists() else -1
    p10_p = d / f'{name}_ooc_power_fair_saif_10x.rpt'
    dyn_hi, clb_hi, sig_hi = -1.0, -1.0, -1.0
    if p10_p.exists():
        p10 = p10_p.read_text(errors='ignore')
        dyn_hi = round(float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', p10).group(1)) / 10.0, 5)
        clb_hi = round(float(re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', p10).group(1)) / 10.0, 5)
        sig_hi = round(float(re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', p10).group(1)) / 10.0, 5)
    tot = float(re.search(r'Total On-Chip Power \(W\)\s*\|\s*([0-9.]+)', pwr).group(1))
    dyn = float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', pwr).group(1))
    stat = float(re.search(r'Device Static \(W\)\s*\|\s*([0-9.]+)', pwr).group(1))
    clb = float(re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', pwr).group(1))
    sig = float(re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', pwr).group(1))
    clk_p_m = re.search(r'\|\s*Clocks\s*\|\s*<?([0-9.]+)', pwr)
    clk_p = float(clk_p_m.group(1)) if clk_p_m else 0.0
    delay_ns = float(dm.group(1))
    return {
        'name': name, 'arch_type': 'pipelined_2stage' if is_pipe else 'combinational',
        'LUT': lut, 'FF': ff, 'CARRY8': c8,
        'delay_ns': delay_ns,
        'logic_delay_ns': float(dm.group(2)),
        'route_delay_ns': float(dm.group(3)),
        'WNS_ns': wns, 'clk_period_ns': clk_ns if is_pipe else 'NA',
        'Fmax_MHz_est': round(1000.0 / (clk_ns - wns), 2) if (is_pipe and isinstance(wns, float)) else 'NA',
        'startpoint': src, 'endpoint': dst,
        'total_power_W': tot, 'dynamic_power_W': dyn, 'static_power_W': stat,
        'clb_logic_power_W': clb, 'signals_power_W': sig, 'clock_power_W': clk_p,
        'dyn_hi_res_W': dyn_hi, 'clb_hi_res_W': clb_hi, 'sig_hi_res_W': sig_hi,
        'PDP_dyn_pJ': round((dyn_hi if dyn_hi >= 0 else dyn) * delay_ns * 1000.0, 2),
        'ADP_LUT_ns': round(lut * delay_ns, 2),
        'saif_matched_pct': float(m_mat.group(1)) if m_mat else -1.0,
        'saif_matched_nets': f'{m_mat.group(2)}/{m_mat.group(3)}' if m_mat else 'PARSE_ERROR',
        'fallback_12500_nets': fb12500,
    }


VARIANTS = [
    # (name, relative_rtl_dir, is_pipe, clk_ns)
    ('A1_16x16_F18_CARRY4',        'speed_optimization/A1_16x16_F18_CARRY4/rtl',        False, 0.0),
    ('A2_16x16_F18_CARRY8',        'speed_optimization/A2_16x16_F18_CARRY8/rtl',        False, 0.0),
    ('A3_16x16_F18_INFERRED',      'speed_optimization/A3_16x16_F18_INFERRED/rtl',      False, 0.0),
    ('A4_16x16_F18_PIPE2',         'speed_optimization/A4_16x16_F18_PIPE2/rtl',         True,  3.0),
    ('D1_16x16_F18_ISO_FREE',      'power_optimization/D1_16x16_F18_ISO_FREE/rtl',      False, 0.0),
    ('D2_16x16_F18_ISO_KEEP',      'power_optimization/D2_16x16_F18_ISO_KEEP/rtl',      False, 0.0),
    ('V2_16x16_Fr8_18_Fp_20',      'accuracy_optimization/V2_16x16_Fr8_18_Fp_20/rtl',   False, 0.0),
    ('V2_16x16_Fr8_16_Fp_18',      'accuracy_optimization/V2_16x16_Fr8_16_Fp_18/rtl',   False, 0.0),
    ('V2_16x16_Fr8_15_Fp_17',      'accuracy_optimization/V2_16x16_Fr8_15_Fp_17/rtl',   False, 0.0),
    ('V2_16x16_Fr8_14_Fp_16',      'accuracy_optimization/V2_16x16_Fr8_14_Fp_16/rtl',   False, 0.0),
    ('V2C_16x16_Fr8_18_Fp_20_C8',  'combined_architecture/V2C_16x16_Fr8_18_Fp_20_C8/rtl', False, 0.0),
    ('V2C_16x16_Fr8_16_Fp_18_C8',  'combined_architecture/V2C_16x16_Fr8_16_Fp_18_C8/rtl', False, 0.0),
    ('V2C_16x16_Fr8_18_Fp_20_INF', 'combined_architecture/V2C_16x16_Fr8_18_Fp_20_INF/rtl', False, 0.0),
    ('V2C_16x16_Fr8_16_Fp_18_INF', 'combined_architecture/V2C_16x16_Fr8_16_Fp_18_INF/rtl', False, 0.0),
]


def run_one(name, rel_rtl, is_pipe, clk_ns):
    rtl = V2_DIR / rel_rtl
    d = OUT_DIR / name
    d.mkdir(parents=True, exist_ok=True)
    viv = str(VIV_BIN / 'vivado.bat')
    xvlog = str(VIV_BIN / 'xvlog.bat')
    xelab = str(VIV_BIN / 'xelab.bat')
    xsim = str(VIV_BIN / 'xsim.bat')

    if not (d / f'{name}_funcsim.v').exists():
        print(f'[{name}] Step 1: OOC synth + route + funcsim...')
        tcl = V2_DIR / ('run_v2_pipe_step1.tcl' if is_pipe else 'run_v2_step1.tcl')
        args = [name, str(rtl), str(d)] + ([str(clk_ns)] if is_pipe else [])
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(tcl), '-log', str(d / 'step1.log'), '-nojournal', '-tclargs'] + args,
                           capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError(f'{name} Step 1 failed:\n{r.stdout[-1000:]}\n{r.stderr[-400:]}')

    saif_raw = d / f'{name}_fair.saif'
    saif_norm = d / f'{name}_fair_norm.saif'
    csv_out = d / f'{name}_sim_20k.csv'
    if not saif_raw.exists() or not csv_out.exists():
        print(f'[{name}] Funcsim + SAIF + accuracy check (20k independent pairs)...')
        vec_name = 'fair_saif_16bit_20k.txt'
        shutil.copy2(STIM_DIR / vec_name, d / vec_name)
        tb_file = d / 'tb_fair.v'
        if is_pipe:
            write_tb_pipe2(tb_file, vec_name, csv_out.name, 20000, clk_ns)
        else:
            write_tb_comb(tb_file, vec_name, csv_out.name, 20000)
        sim_tcl = d / 'run_saif.tcl'
        sim_tcl.write_text(
            'if {[catch {\n'
            f'  open_saif {saif_raw.as_posix()}\n'
            '  set objs [get_objects -r /tb_fair/dut/*]\n'
            '  puts "SAIF_OBJ_COUNT=[llength $objs]"\n'
            '  if {[llength $objs] == 0} { error "No DUT objects" }\n'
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
            ([xvlog, '--relax', str(d / f'{name}_funcsim.v'), str(tb_file), str(GLBL)], 'xvlog.log'),
            ([xelab, '--relax', '--debug', 'typical', '-L', 'unisims_ver', '-L', 'unimacro_ver', '-L', 'secureip', '--snapshot', 'tb_fair_sim', 'work.tb_fair', 'work.glbl'], 'xelab.log'),
            ([xsim, 'tb_fair_sim', '-onfinish', 'stop', '-tclbatch', 'run_saif.tcl'], 'xsim.log'),
        ]:
            rs = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=600)
            (d / logname).write_text(rs.stdout + '\n' + rs.stderr, encoding='utf-8')
            if rs.returncode != 0 or any(ln.startswith(('ERROR:', 'SAIF_TCL_ERROR:')) for ln in rs.stdout.splitlines()):
                raise RuntimeError(f'{name} {logname} failed:\n{rs.stdout[-1000:]}\n{rs.stderr[-400:]}')

    saif_10x = d / f'{name}_fair_norm_10x.saif'
    if not saif_norm.exists():
        nrep = normalize_saif(saif_raw, saif_norm)
        print(f'[{name}] Normalized {nrep} escaped SAIF net names.')
    if not saif_10x.exists():
        txt = saif_norm.read_text(encoding='utf-8', errors='ignore')
        txt10 = re.sub(r'\(DURATION\s+(\d+)\)', lambda m: f'(DURATION {int(m.group(1))//10})', txt)
        txt10 = re.sub(r'\((T[01XZB])\s+(\d+)\)', lambda m: f'({m.group(1)} {int(m.group(2))//10})', txt10)
        saif_10x.write_text(txt10, encoding='utf-8')

    if not (d / f'{name}_ooc_power_fair_saif.rpt').exists() or not (d / f'{name}_ooc_power_fair_saif_10x.rpt').exists():
        print(f'[{name}] Step 2: Normalized SAIF annotation + report_power...')
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(V2_DIR / 'run_v2_step2.tcl'),
                            '-log', str(d / 'step2.log'), '-nojournal',
                            '-tclargs', name, str(d), str(saif_norm)],
                           capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError(f'{name} Step 2 failed:\n{r.stdout[-1000:]}\n{r.stderr[-400:]}')

    row = parse_reports(name, d, is_pipe, clk_ns)
    acc = calc_sim_accuracy(csv_out)
    row.update(acc)
    print(f"[{name:26s}] LUT={row['LUT']:3d} FF={row['FF']:2d} C8={row['CARRY8']:2d} delay={row['delay_ns']:.3f}ns | dyn={row['dyn_hi_res_W']:.4f}W CLB={row['clb_hi_res_W']:.4f}W sig={row['sig_hi_res_W']:.4f}W | SAIF={row['saif_matched_pct']}% fb={row['fallback_12500_nets']} | MED={row['MED']:.0f} MRED={row['MRED_pct']:.3f}% xz={row['xz']}")
    return row


def main():
    sel = sys.argv[1:]
    targets = [v for v in VARIANTS if not sel or v[0] in sel]
    for v in targets:
        run_one(*v)
    all_rows = []
    for name, rel, is_pipe, clk_ns in VARIANTS:
        d = OUT_DIR / name
        if (d / f'{name}_ooc_power_fair_saif.rpt').exists() and (d / f'{name}_sim_20k.csv').exists():
            r = parse_reports(name, d, is_pipe, clk_ns)
            r.update(calc_sim_accuracy(d / f'{name}_sim_20k.csv'))
            all_rows.append(r)
    if all_rows:
        out_csv = OUT_DIR / 'v2_experiments_summary.csv'
        with out_csv.open('w', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
            wr.writeheader()
            wr.writerows(all_rows)
        print(f'Wrote {out_csv} ({len(all_rows)} rows)')


if __name__ == '__main__':
    main()
