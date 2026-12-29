#!/usr/bin/env python3
"""Stage 4B: Slow-corner SDF back-annotated post-route timing-simulation (glitch-aware)
SAIF power analysis on 32x32 multipliers using identical 5,000 independent uniform
signed vectors at 100 MHz (#10 ns, post-110 ns GSR release).
Mirrors Stage 4 (16x16) methodology strictly and reuses existing routed DCPs.
"""
import argparse, csv, re, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIV_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
GLBL = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')
STIM_20K = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli' / 'fair_saif_32bit_20k.txt'
OUT = ROOT / 'v2' / 'RESULTS' / 'timesim_glitch_power_32x32'
OUT.mkdir(parents=True, exist_ok=True)

N_VEC = 5000  # 5,000 cycles * 10 ns = 50 us (identical to Stage 4 16x16)

# (name, routed_dcp, fs_dyn_mW, delay_ns, LUT, CARRY8)
CORE_TARGETS = [
    ('Exact_32x32',               ROOT / 'v1_baseline/RESULTS/fair_baseline/Exact_32x32/Exact_32x32_ooc_routed.dcp',                         15.1, 5.123, 1032, 82),
    ('ABM_32x32_F50',             ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_32x32_F50/ABM_32x32_F50_ooc_routed.dcp',                     13.2, 4.635,  604, 31),
    ('V2C_32x32_Fr8_48_Fp_50_C8', ROOT / 'v2/RESULTS/scalability_32x32/V2C_32x32_Fr8_48_Fp_50_C8/V2C_32x32_Fr8_48_Fp_50_C8_ooc_routed.dcp',  12.7, 4.566,  615, 31),
]

EXTRA_TARGETS = [
    ('ABM_32x32_F40',             ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_32x32_F40/ABM_32x32_F40_ooc_routed.dcp',                     14.8, 4.822,  698, 31),
    ('V2C_32x32_Fr8_38_Fp_40_C8', ROOT / 'v2/RESULTS/scalability_32x32/V2C_32x32_Fr8_38_Fp_40_C8/V2C_32x32_Fr8_38_Fp_40_C8_ooc_routed.dcp',  14.0, 4.846,  714, 31),
    ('ABM_32x32_F30',             ROOT / 'v1_baseline/RESULTS/fair_baseline/ABM_32x32_F30/ABM_32x32_F30_ooc_routed.dcp',                     17.0, 5.860,  818, 31),
    ('V2C_32x32_Fr8_28_Fp_30_C8', ROOT / 'v2/RESULTS/scalability_32x32/V2C_32x32_Fr8_28_Fp_30_C8/V2C_32x32_Fr8_28_Fp_30_C8_ooc_routed.dcp',  15.8, 5.756,  833, 31),
]


def prepare_stim():
    dst = OUT / 'fair_saif_32bit_5k.txt'
    lines = [ln.strip() for ln in STIM_20K.read_text().splitlines() if ln.strip()][:N_VEC]
    assert len(lines) == N_VEC, f'Expected {N_VEC} stimulus lines, got {len(lines)}'
    dst.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return dst


def write_tb(dst: Path):
    dst.write_text(f"""`timescale 1ns / 1ps
module tb_ts;
    localparam integer N = {N_VEC};
    reg [31:0] mul_A = 0, mul_B = 0;
    reg [63:0] vecs [0:N-1];
    wire [63:0] result;
    integer i;
    top dut (.a(mul_A), .b(mul_B), .product(result));
    initial begin
        $readmemh("fair_saif_32bit_5k.txt", vecs);
        // Wait 110 ns for glbl GSR release before starting measured activity window
        #110;
        for (i = 0; i < N; i = i + 1) begin
            mul_A = vecs[i][63:32];
            mul_B = vecs[i][31:0];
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


def parse_pwr(name: str, d: Path, fs_dyn_mw: float, delay_ns: float, luts: int, c8: int):
    p10 = (d / f'{name}_ts_power_10x.rpt').read_text(errors='ignore')
    p1 = (d / f'{name}_ts_power_100mhz.rpt').read_text(errors='ignore')
    sw = (d / f'{name}_ts_switching_activity.rpt').read_text(errors='ignore')
    xl = (d / 'xelab.log').read_text(errors='ignore') if (d / 'xelab.log').exists() else ''
    m_mat = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', p1)
    m_dyn = re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', p10)
    m_clb = re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', p10)
    m_sig = re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', p10)
    m_stat = re.search(r'Device Static \(W\)\s*\|\s*([0-9.]+)', p1)
    m_tot1 = re.search(r'Total On-Chip Power \(W\)\s*\|\s*([0-9.]+)', p1)
    dyn_mw = float(m_dyn.group(1)) * 100.0
    clb_mw = float(m_clb.group(1)) * 100.0
    sig_mw = float(m_sig.group(1)) * 100.0
    stat_w = float(m_stat.group(1))
    tot_w = float(m_tot1.group(1))
    fb = sw.count('signal rate = 12500 (D)')
    n_nets, tc_sum = sum_tc(d / f'{name}_ts_norm.saif')
    sdf_ok = ('XSIM 43-3452' in xl) and ('SDF backannotation was successful' in xl)
    return {
        'design': name,
        'LUT': luts,
        'CARRY8': c8,
        'delay_ns': delay_ns,
        'fs_dyn_mW': fs_dyn_mw,
        'ts_dyn_mW': round(dyn_mw, 2),
        'glitch_mult': round(dyn_mw / fs_dyn_mw, 3),
        'glitch_delta_mW': round(dyn_mw - fs_dyn_mw, 2),
        'ts_clb_mW': round(clb_mw, 2),
        'ts_sig_mW': round(sig_mw, 2),
        'ts_static_W': stat_w,
        'ts_total_W_100mhz': tot_w,
        'fs_PDP_pJ': round(fs_dyn_mw * delay_ns, 2),
        'ts_PDP_pJ': round(dyn_mw * delay_ns, 2),
        'ts_nets_logged': n_nets,
        'ts_total_TC_5k': tc_sum,
        'ts_saif_match_pct': float(m_mat.group(1)) if m_mat else -1.0,
        'ts_saif_nets': f'{m_mat.group(2)}/{m_mat.group(3)}' if m_mat else 'PARSE_ERROR',
        'ts_fb_12500': fb,
        'sdf_ok': sdf_ok,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--all', action='store_true', help='Also run F40/38_40 and F30/28_30')
    args = ap.parse_args()
    targets = CORE_TARGETS + (EXTRA_TARGETS if args.all else [])

    stim = prepare_stim()
    viv = str(VIV_BIN / 'vivado.bat')
    xvlog = str(VIV_BIN / 'xvlog.bat')
    xelab = str(VIV_BIN / 'xelab.bat')
    xsim = str(VIV_BIN / 'xsim.bat')
    rows = []

    for name, dcp, fs_dyn, dly, luts, c8 in targets:
        assert dcp.exists(), f'Missing DCP: {dcp}'
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)

        # 1) Export timesim + slow SDF from existing routed DCP
        if not (d / f'{name}_slow.sdf').exists():
            print(f'[{name}] Exporting timesim.v + slow.sdf...', flush=True)
            r = subprocess.run(
                [viv, '-mode', 'batch', '-source', str(ROOT / 'v2/export_timesim_and_sdf.tcl'),
                 '-log', str(d / 'export.log'), '-nojournal', '-tclargs', name, str(dcp), str(d)],
                capture_output=True, text=True, timeout=600,
            )
            if r.returncode != 0:
                raise RuntimeError(f'{name} export failed:\n{r.stdout[-800:]}')

        # 2) Simulate SDF-annotated timesim netlist (log SAIF AFTER 110 ns GSR release!)
        raw_saif = d / f'{name}_ts.saif'
        norm_saif = d / f'{name}_ts_norm.saif'
        norm10_saif = d / f'{name}_ts_norm_10x.saif'
        if not raw_saif.exists():
            print(f'[{name}] Running SDF-annotated timesim xsim (5k pairs, 100 MHz)...', flush=True)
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
            for cmd, logn, tout in [
                ([xvlog, '--relax', str(d / f'{name}_timesim.v'), str(tb), str(GLBL)], 'xvlog.log', 300),
                ([xelab, '--relax', '--debug', 'typical', '-L', 'simprims_ver', '-L', 'unisims_ver',
                  '-L', 'secureip', '--snapshot', 'tb_ts_sim', 'work.tb_ts', 'work.glbl'], 'xelab.log', 600),
                ([xsim, 'tb_ts_sim', '-onfinish', 'stop', '-tclbatch', 'run_ts_saif.tcl'], 'xsim.log', 1200),
            ]:
                rs = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=tout)
                (d / logn).write_text(rs.stdout + '\n' + rs.stderr, encoding='utf-8')
                if rs.returncode != 0 or any(ln.startswith(('ERROR:', 'TS_TCL_ERR:')) for ln in rs.stdout.splitlines()):
                    raise RuntimeError(f'{name} {logn} failed:\n{rs.stdout[-900:]}\n{rs.stderr[-400:]}')

        if not norm_saif.exists():
            nrep = normalize_saif(raw_saif, norm_saif, norm10_saif)
            print(f'[{name}] Normalized {nrep} escaped timesim SAIF net names.', flush=True)

        if not (d / f'{name}_ts_power_10x.rpt').exists():
            print(f'[{name}] Annotating glitch-aware SAIF & reporting power...', flush=True)
            r = subprocess.run(
                [viv, '-mode', 'batch', '-source', str(ROOT / 'v2/annotate_timesim_saif.tcl'),
                 '-log', str(d / 'pwr.log'), '-nojournal',
                 '-tclargs', name, str(dcp), str(d), str(norm_saif)],
                capture_output=True, text=True, timeout=600,
            )
            if r.returncode != 0:
                raise RuntimeError(f'{name} pwr failed:\n{r.stdout[-800:]}')

        row = parse_pwr(name, d, fs_dyn, dly, luts, c8)
        rows.append(row)
        print(
            f"  [{name:26s}] fs={row['fs_dyn_mW']:5.2f} -> ts={row['ts_dyn_mW']:5.2f}mW "
            f"({row['glitch_mult']:.2f}x, +{row['glitch_delta_mW']:.2f}) "
            f"CLB={row['ts_clb_mW']:.2f} sig={row['ts_sig_mW']:.2f} | "
            f"tsPDP={row['ts_PDP_pJ']:6.2f}pJ | TC={row['ts_total_TC_5k']:9d} | "
            f"SAIF={row['ts_saif_match_pct']}%({row['ts_saif_nets']}) fb={row['ts_fb_12500']} SDF={row['sdf_ok']}",
            flush=True,
        )

    out_csv = OUT / ('timesim_glitch_power_32x32_all.csv' if args.all else 'timesim_glitch_power_32x32_summary.csv')
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    print(f'Wrote {out_csv} ({len(rows)} rows)', flush=True)


if __name__ == '__main__':
    main()
