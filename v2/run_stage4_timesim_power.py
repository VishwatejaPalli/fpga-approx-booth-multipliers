#!/usr/bin/env python3
"""Stage 4: SDF-annotated post-route timing-simulation (glitch-aware!) SAIF power analysis
on 5 key 16x16 designs using identical 5,000 independent uniform signed vectors at 100 MHz (#10 ns).
Reuses existing routed DCPs (no re-synthesis!).
"""
from pathlib import Path
import csv, re, shutil, subprocess

ROOT = Path(__file__).resolve().parents[1]
VIV_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
GLBL = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')
STIM_20K = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli' / 'fair_saif_16bit_20k.txt'
OUT = ROOT / 'v2' / 'RESULTS' / 'timesim_glitch_power'
OUT.mkdir(parents=True, exist_ok=True)

N_VEC = 5000  # 5,000 cycles * 10 ns = 50 us (plenty for convergence, fast SDF sim!)

TARGETS = [
    ('Exact_16x16',               ROOT / 'v1_baseline/RESULTS/fair_baseline/Exact_16x16/Exact_16x16_ooc_routed.dcp'),
    ('ABM_16x16_F18',             ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_16x16_F18/ABM_16x16_F18_ooc_routed.dcp'),
    ('ABM_16x16_F20',             ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_16x16_F20/ABM_16x16_F20_ooc_routed.dcp'),
    ('V2C_16x16_Fr8_16_Fp_18_C8', ROOT / 'v2/RESULTS/V2C_16x16_Fr8_16_Fp_18_C8/V2C_16x16_Fr8_16_Fp_18_C8_ooc_routed.dcp'),
    ('V2C_16x16_Fr8_18_Fp_20_C8', ROOT / 'v2/RESULTS/V2C_16x16_Fr8_18_Fp_20_C8/V2C_16x16_Fr8_18_Fp_20_C8_ooc_routed.dcp'),
]


def prepare_stim():
    dst = OUT / 'fair_saif_16bit_5k.txt'
    lines = [ln.strip() for ln in STIM_20K.read_text().splitlines() if ln.strip()][:N_VEC]
    dst.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return dst


def write_tb(dst: Path):
    dst.write_text(f"""`timescale 1ns / 1ps
module tb_ts;
    localparam integer N = {N_VEC};
    reg [15:0] mul_A = 0, mul_B = 0;
    reg [31:0] vecs [0:N-1];
    wire [31:0] result;
    integer i;
    top dut (.a(mul_A), .b(mul_B), .product(result));
    initial begin
        $readmemh("fair_saif_16bit_5k.txt", vecs);
        // Wait 110 ns for glbl GSR release before starting measured activity window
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


def parse_pwr(name: str, d: Path):
    p10 = (d / f'{name}_ts_power_10x.rpt').read_text(errors='ignore')
    p1 = (d / f'{name}_ts_power_100mhz.rpt').read_text(errors='ignore')
    sw = (d / f'{name}_ts_switching_activity.rpt').read_text(errors='ignore')
    m_mat = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', p1)
    dyn_mw = float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', p10).group(1)) * 100.0
    clb_mw = float(re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', p10).group(1)) * 100.0
    sig_mw = float(re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', p10).group(1)) * 100.0
    stat_w = float(re.search(r'Device Static \(W\)\s*\|\s*([0-9.]+)', p1).group(1))
    tot_w = float(re.search(r'Total On-Chip Power \(W\)\s*\|\s*([0-9.]+)', p1).group(1))
    fb = sw.count('signal rate = 12500 (D)')
    n_nets, tc_sum = sum_tc(d / f'{name}_ts_norm.saif')
    return {
        'design': name,
        'ts_nets_logged': n_nets, 'ts_total_TC_5k': tc_sum,
        'ts_dyn_mW': round(dyn_mw, 2), 'ts_clb_mW': round(clb_mw, 2), 'ts_sig_mW': round(sig_mw, 2),
        'ts_static_W': stat_w, 'ts_total_W': tot_w,
        'ts_saif_match_pct': float(m_mat.group(1)) if m_mat else -1.0,
        'ts_saif_nets': f'{m_mat.group(2)}/{m_mat.group(3)}' if m_mat else 'PARSE_ERROR',
        'ts_fb_12500': fb,
    }


def main():
    stim = prepare_stim()
    viv = str(VIV_BIN / 'vivado.bat')
    xvlog = str(VIV_BIN / 'xvlog.bat')
    xelab = str(VIV_BIN / 'xelab.bat')
    xsim = str(VIV_BIN / 'xsim.bat')
    rows = []
    for name, dcp in TARGETS:
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        # 1) Export timesim + slow SDF from existing routed DCP
        if not (d / f'{name}_slow.sdf').exists():
            print(f'[{name}] Exporting timesim.v + slow.sdf...')
            r = subprocess.run([viv, '-mode', 'batch', '-source', str(ROOT / 'v2/export_timesim_and_sdf.tcl'),
                                '-log', str(d / 'export.log'), '-nojournal', '-tclargs', name, str(dcp), str(d)],
                               capture_output=True, text=True, timeout=300)
            if r.returncode != 0:
                raise RuntimeError(f'{name} export failed:\n{r.stdout[-800:]}')

        # 2) Simulate SDF-annotated timesim netlist (log SAIF AFTER 110 ns GSR release!)
        raw_saif = d / f'{name}_ts.saif'
        norm_saif = d / f'{name}_ts_norm.saif'
        norm10_saif = d / f'{name}_ts_norm_10x.saif'
        if not raw_saif.exists():
            print(f'[{name}] Running SDF-annotated timesim xsim (5k pairs, 100 MHz)...')
            shutil.copy2(stim, d / stim.name)
            tb = d / 'tb_ts.v'
            write_tb(tb)
            tcl = d / 'run_ts_saif.tcl'
            tcl.write_text(
                'if {[catch {\n'
                '  run 110ns\n'
                f'  open_saif {raw_saif.as_posix()}\n'
                '  set objs [get_objects -r /tb_ts/dut/*]\n'
                '  puts "TS_OBJ_COUNT=[llength $objs]"\n'
                '  if {[llength $objs] == 0} { error "No DUT objects" }\n'
                '  log_saif $objs\n'
                '  run all\n'
                '  close_saif\n'
                '  puts "TS_SAIF_OK"\n'
                '} err]} {\n'
                '  puts "TS_TCL_ERR: $err"\n'
                '  exit 1\n'
                '}\n'
                'exit 0\n', encoding='utf-8'
            )
            for cmd, logn in [
                ([xvlog, '--relax', str(d / f'{name}_timesim.v'), str(tb), str(GLBL)], 'xvlog.log'),
                ([xelab, '--relax', '--debug', 'typical', '-L', 'simprims_ver', '-L', 'unisims_ver',
                  '-L', 'secureip', '--snapshot', 'tb_ts_sim', 'work.tb_ts', 'work.glbl'], 'xelab.log'),
                ([xsim, 'tb_ts_sim', '-onfinish', 'stop', '-tclbatch', 'run_ts_saif.tcl'], 'xsim.log'),
            ]:
                rs = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=600)
                (d / logn).write_text(rs.stdout + '\n' + rs.stderr, encoding='utf-8')
                if rs.returncode != 0 or any(ln.startswith(('ERROR:', 'TS_TCL_ERR:')) for ln in rs.stdout.splitlines()):
                    raise RuntimeError(f'{name} {logn} failed:\n{rs.stdout[-900:]}\n{rs.stderr[-400:]}')

        if not norm_saif.exists():
            nrep = normalize_saif(raw_saif, norm_saif, norm10_saif)
            print(f'[{name}] Normalized {nrep} escaped timesim SAIF net names.')

        if not (d / f'{name}_ts_power_10x.rpt').exists():
            print(f'[{name}] Annotating glitch-aware SAIF & reporting power...')
            r = subprocess.run([viv, '-mode', 'batch', '-source', str(ROOT / 'v2/annotate_timesim_saif.tcl'),
                                '-log', str(d / 'pwr.log'), '-nojournal',
                                '-tclargs', name, str(dcp), str(d), str(norm_saif)],
                               capture_output=True, text=True, timeout=300)
            if r.returncode != 0:
                raise RuntimeError(f'{name} pwr failed:\n{r.stdout[-800:]}')

        row = parse_pwr(name, d)
        rows.append(row)
        print(f"  [{name:26s}] dyn={row['ts_dyn_mW']:5.2f}mW (CLB={row['ts_clb_mW']:.2f}, sig={row['ts_sig_mW']:.2f}) | TC={row['ts_total_TC_5k']:8d} | SAIF={row['ts_saif_match_pct']}%({row['ts_saif_nets']}) fb={row['ts_fb_12500']}")

    out_csv = OUT / 'timesim_glitch_power_summary.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    print(f'Wrote {out_csv} ({len(rows)} rows)')


if __name__ == '__main__':
    main()
