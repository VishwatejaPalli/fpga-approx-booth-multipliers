#!/usr/bin/env python3
"""Stage 5: Build & Validate V2C 32x32 Scalability Variants.
Configurations:
  - V2C_32x32_Fr8_28_Fp_30_C8  (F_R8=28, F_PPA=30, native 31x CARRY8)
  - V2C_32x32_Fr8_38_Fp_40_C8  (F_R8=38, F_PPA=40, native 31x CARRY8)
  - V2C_32x32_Fr8_48_Fp_50_C8  (F_R8=48, F_PPA=50, native 31x CARRY8)
Also optionally builds V2C_32x32_Fr8_28_Fp_30_C8_REPL if --with-repl is passed.

Modes:
  --build-only  : generate RTL only (safe to run without Vivado)
  --run-all     : build RTL + run 1M XSim RTL + 34,225 corner cases + OOC P&R + 100%-SAIF power
"""
from pathlib import Path
import argparse, csv, math, re, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parents[1]
SRC_32 = ROOT / 'v1_raw_projects' / 'ABM_32x32_F30' / 'rtl'
VIV_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
GLBL = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')
STIM_1M = ROOT / 'v1_raw_projects' / 'ABM_32x32_F30' / 'sim' / 'random_signed_32bit_numbers.txt'
TB_1M = ROOT / 'v1_raw_projects' / 'ABM_32x32_F30' / 'sim' / 'tb_top.v'
CORNER_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'corner_cases'
FAIR_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'

OUT_BASE = ROOT / 'v2' / 'scalability_32x32'
RES_DIR = ROOT / 'v2' / 'RESULTS' / 'scalability_32x32'
OUT_BASE.mkdir(parents=True, exist_ok=True)
RES_DIR.mkdir(parents=True, exist_ok=True)

CONFIGS = [
    ('V2C_32x32_Fr8_28_Fp_30_C8', 28, 30, 'ABM_32x32_F30', False),
    ('V2C_32x32_Fr8_38_Fp_40_C8', 38, 40, 'ABM_32x32_F40', False),
    ('V2C_32x32_Fr8_48_Fp_50_C8', 48, 50, 'ABM_32x32_F50', False),
]


def carry8_chain_code(mod_name: str, lo: int, prop_hi: int, prod_hi: int) -> str:
    """Generate native UltraScale CARRY8 module matching exact port bounds of Carry_Chains_{1..5}.v."""
    width = prop_hi - lo + 1
    n_c8 = (width + 7) // 8
    top_hi = lo + n_c8 * 8 - 1
    lines = [
        f'module {mod_name} (',
        f'    input [{prop_hi}:{lo}] prop,',
        f'    input [{prop_hi}:{lo}] gen,',
        f'    input cin,',
        f'    output wire [{prod_hi}:{lo}] product',
        f');',
        f'wire [{top_hi}:{lo}] cout, sum;',
    ]
    for k in range(n_c8):
        b_lo = lo + k * 8
        b_hi = b_lo + 7
        ci_expr = 'cin' if k == 0 else f'cout[{b_lo - 1}]'
        if b_hi <= prop_hi:
            di_expr = f'gen[{b_hi}:{b_lo}]'
            s_expr = f'prop[{b_hi}:{b_lo}]'
        else:
            pad = b_hi - prop_hi
            di_expr = f"{{{pad}'b0, gen[{prop_hi}:{b_lo}]}}"
            s_expr = f"{{{pad}'b0, prop[{prop_hi}:{b_lo}]}}"
        lines += [
            f'CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst{k} (',
            f'    .CO(cout[{b_hi}:{b_lo}]), .O(sum[{b_hi}:{b_lo}]),',
            f'    .CI({ci_expr}), .CI_TOP(1\'b0),',
            f'    .DI({di_expr}), .S({s_expr})',
            f');',
        ]
    lines.append(f'assign product[{prod_hi}:{lo}] = sum[{prod_hi}:{lo}];')
    lines.append('endmodule')
    return '\n'.join(lines) + '\n'


def triple_a_32_carry8() -> str:
    return """module Triple_A_Generation (
    input [31:0] a,
    output wire [32:0] tri_a
);
parameter LUT_INIT = 64'h6666666688888888;
wire [32:1] gen, prop;
genvar i;
generate
for (i = 1; i < 32; i = i+1) begin
    LUT6_2 #(.INIT(LUT_INIT)) Tri_A_LUT (
        .I0(a[i-1]), .I1(a[i]), .I2(1'b1), .I3(1'b1), .I4(1'b1), .I5(1'b1),
        .O6(prop[i]), .O5(gen[i])
    );
end
endgenerate
assign gen[32] = 1'b0;
assign prop[32] = 1'b0;

wire [32:1] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[8:1]), .O(sum[8:1]), .CI(1'b0), .CI_TOP(1'b0), .DI(gen[8:1]), .S(prop[8:1])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[16:9]), .O(sum[16:9]), .CI(cout[8]), .CI_TOP(1'b0), .DI(gen[16:9]), .S(prop[16:9])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[24:17]), .O(sum[24:17]), .CI(cout[16]), .CI_TOP(1'b0), .DI(gen[24:17]), .S(prop[24:17])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst3 (
    .CO(cout[32:25]), .O(sum[32:25]), .CI(cout[24]), .CI_TOP(1'b0), .DI(gen[32:25]), .S(prop[32:25])
);
assign tri_a[32:0] = {sum[32:1], a[0]};
endmodule
"""


def build_variant(name: str, f_r8: int, f_ppa: int, repl_b: bool = False):
    rtl = OUT_BASE / name / 'rtl'
    rtl.mkdir(parents=True, exist_ok=True)
    # Copy Acc_Radix8.v verbatim
    shutil.copy2(SRC_32 / 'Acc_Radix8.v', rtl / 'Acc_Radix8.v')
    # Native CARRY8 Triple_A (4x CARRY8) + Carry_Chains_1..5 (5+5+5+5+7 = 27x CARRY8 -> 31x total!)
    (rtl / 'Triple_A_Generation.v').write_text(triple_a_32_carry8(), encoding='utf-8')
    (rtl / 'Carry_Chains_1.v').write_text(carry8_chain_code('Carry_Chains_1', 4, 40, 41), encoding='utf-8')
    (rtl / 'Carry_Chains_2.v').write_text(carry8_chain_code('Carry_Chains_2', 8, 46, 47), encoding='utf-8')
    (rtl / 'Carry_Chains_3.v').write_text(carry8_chain_code('Carry_Chains_3', 17, 55, 56), encoding='utf-8')
    (rtl / 'Carry_Chains_4.v').write_text(carry8_chain_code('Carry_Chains_4', 26, 63, 63), encoding='utf-8')
    (rtl / 'Carry_Chains_5.v').write_text(carry8_chain_code('Carry_Chains_5', 14, 63, 63), encoding='utf-8')

    # Decouple approximate_bit -> F_R8 (PPG PP2..PP9) and F_PPA (PPA Step 2 & Step 3)
    src = (SRC_32 / 'Approxi_Mult.v').read_text(encoding='utf-8')
    src = src.replace(
        "module Approxi_Multi #(parameter approximate_bit=5'd30)(",
        f"module Approxi_Multi #(parameter F_R8={f_r8}, parameter F_PPA={f_ppa})("
    )
    i_ppa = src.index('partial product accumulation')
    part_ppg = src[:i_ppa].replace('approximate_bit', 'F_R8')
    part_ppa = src[i_ppa:].replace('approximate_bit', 'F_PPA')
    am_txt = part_ppg + part_ppa

    if repl_b:
        # True slice-aware row-split LUT1 buffers (9 LUT1s total) for b[22], b[25], b[28]
        decls = [
            '// Controlled slice-aware row-split LUT1 buffers (9 LUT1s; b[22], b[25], b[28])',
            'wire b22_lo, b22_hi, b22_ctl, b25_lo, b25_hi, b25_ctl, b28_lo, b28_hi, b28_ctl;',
            '(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b22_lo  (.I0(b[22]), .O(b22_lo));',
            '(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b22_hi  (.I0(b[22]), .O(b22_hi));',
            '(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b22_ctl (.I0(b[22]), .O(b22_ctl));',
            '(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b25_lo  (.I0(b[25]), .O(b25_lo));',
            '(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b25_hi  (.I0(b[25]), .O(b25_hi));',
            '(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b25_ctl (.I0(b[25]), .O(b25_ctl));',
            '(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b28_lo  (.I0(b[28]), .O(b28_lo));',
            '(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b28_hi  (.I0(b[28]), .O(b28_hi));',
            '(* DONT_TOUCH = "true" *) LUT1 #(.INIT(2\'b10)) buf_b28_ctl (.I0(b[28]), .O(b28_ctl));',
        ]
        new_lines = []
        for ln in am_txt.splitlines():
            s = ln
            if 'wire [34:0] PP9;' in s:
                new_lines.append(s)
                new_lines.extend(decls)
                continue
            if re.search(r'\.I[03]\(b\[(22|25|28)\]\)', s):
                for bn in (22, 25, 28):
                    s = re.sub(rf'\bb\[{bn}\]', f'b{bn}_ctl', s)
            if '.I2(b[22])' in s:
                s = s.replace('b[22]', 'b22_lo')
            if '.I2(b[25])' in s:
                s = s.replace('b[25]', 'b25_lo')
            if '.I2(b[28])' in s:
                s = s.replace('b[28]', 'b28_lo')
            s = s.replace('.b(b[22:19])', '.b({b22_lo, b[21:19]})')
            s = s.replace('.b(b[25:22])', '.b({b25_lo, b[24:23], b22_hi})')
            s = s.replace('.b(b[28:25])', '.b({b28_lo, b[27:26], b25_hi})')
            s = s.replace('.b(b[31:28])', '.b({b[31:29], b28_hi})')
            new_lines.append(s)
        am_txt = '\n'.join(new_lines) + '\n'

    assert 'approximate_bit' not in am_txt, f'Leftover approximate_bit in {name}'
    (rtl / 'Approxi_Mult.v').write_text(am_txt, encoding='utf-8')

    top_v = (
        '`timescale 1ns / 1ps\n'
        'module top(\n'
        '    input wire [31:0] a,\n'
        '    input wire [31:0] b,\n'
        '    output wire [63:0] product\n'
        ');\n'
        f'    Approxi_Multi #(.F_R8({f_r8}), .F_PPA({f_ppa})) ABM (\n'
        '        .a(a), .b(b), .product(product)\n'
        '    );\n'
        'endmodule\n'
    )
    (rtl / 'top.v').write_text(top_v, encoding='utf-8')
    print(f'Built {name} (F_R8={f_r8}, F_PPA={f_ppa}, repl_b={repl_b}) -> {rtl}')
    return rtl


def run_xsim(work_dir: Path, rtl_dir: Path, tb_path: Path, tb_mod: str, snap: str, stims: list):
    work_dir.mkdir(parents=True, exist_ok=True)
    for sf in stims:
        shutil.copy2(sf, work_dir / sf.name)
    vfiles = [str(p) for p in sorted(rtl_dir.glob('*.v'))] + [str(tb_path), str(GLBL)]
    xvlog = str(VIV_BIN / 'xvlog.bat')
    xelab = str(VIV_BIN / 'xelab.bat')
    xsim = str(VIV_BIN / 'xsim.bat')
    for cmd, logn in [
        ([xvlog, '--relax'] + vfiles, 'xvlog.log'),
        ([xelab, '--relax', '-L', 'unisims_ver', '-L', 'unimacro_ver', '-L', 'secureip',
          '--snapshot', snap, f'work.{tb_mod}', 'work.glbl'], 'xelab.log'),
        ([xsim, snap, '-runall'], 'xsim.log'),
    ]:
        r = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True, timeout=2400)
        (work_dir / logn).write_text(r.stdout + '\n' + r.stderr, encoding='utf-8')
        if r.returncode != 0 or any(ln.startswith('ERROR:') for ln in r.stdout.splitlines()):
            raise RuntimeError(f'{work_dir.name} {logn} failed:\n{r.stdout[-900:]}')


def compute_stats_32(csv_path: Path, label: str):
    n = 0; n_err = 0; n_nz = 0; n_pred2 = 0; xz = 0
    sum_e = 0.0; sum_abs = 0.0; sum_sq = 0.0; sum_red = 0.0; max_abs = 0
    sb_in = 1 << 31; mod_in = 1 << 32
    sb_out = 1 << 63; mod_out = 1 << 64
    with csv_path.open('r') as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            ah, bh, ph = s.split(',')
            if 'x' in ph.lower() or 'z' in ph.lower():
                xz += 1; continue
            au = int(ah, 16); bu = int(bh, 16); pu = int(ph, 16)
            a_s = au - mod_in if au & sb_in else au
            b_s = bu - mod_in if bu & sb_in else bu
            p_s = pu - mod_out if pu & sb_out else pu
            ex = a_s * b_s
            e = p_s - ex
            ae = abs(e)
            n += 1
            if ae != 0:
                n_err += 1
            sum_e += e; sum_abs += ae; sum_sq += float(e) * float(e)
            if ae > max_abs:
                max_abs = ae
            if ex != 0:
                n_nz += 1
                red = ae / abs(ex)
                sum_red += red
                if red <= 0.02:
                    n_pred2 += 1
    med = sum_abs / n
    bias = sum_e / n
    mse = sum_sq / n
    var = max(mse - bias * bias, 0.0)
    return {
        'config': label, 'N': n, 'xz': xz,
        'MED': med, 'NMED_2_63': med / float(1 << 63),
        'sigma_e': math.sqrt(var), 'RMSE': math.sqrt(mse),
        'mean_bias': bias, 'MRED_pct': (sum_red / n_nz) * 100.0,
        'PRED_le_2pct': (n_pred2 / n_nz) * 100.0,
        'exact_pct': (1.0 - n_err / n) * 100.0,
        'error_rate_pct': (n_err / n) * 100.0,
        'max_abs': max_abs,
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


def run_ooc_and_saif(name: str, rtl_dir: Path, d: Path):
    viv = str(VIV_BIN / 'vivado.bat')
    xvlog = str(VIV_BIN / 'xvlog.bat')
    xelab = str(VIV_BIN / 'xelab.bat')
    xsim = str(VIV_BIN / 'xsim.bat')
    if not (d / f'{name}_funcsim.v').exists():
        print(f'[{name}] OOC synth + place + route...')
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(ROOT / 'v2/run_v2_step1.tcl'),
                            '-log', str(d / 'step1.log'), '-nojournal',
                            '-tclargs', name, str(rtl_dir), str(d)],
                           capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            raise RuntimeError(f'{name} step1 failed:\n{r.stdout[-900:]}')

    raw_saif = d / f'{name}_fair.saif'
    norm_saif = d / f'{name}_fair_norm.saif'
    norm10_saif = d / f'{name}_fair_norm_10x.saif'
    if not raw_saif.exists():
        print(f'[{name}] Funcsim 20k SAIF simulation (100 MHz)...')
        shutil.copy2(FAIR_DIR / 'fair_saif_32bit_20k.txt', d / 'fair_saif_32bit_20k.txt')
        shutil.copy2(FAIR_DIR / 'tb_fair_32bit.v', d / 'tb_fair_32bit.v')
        tcl = d / 'run_saif.tcl'
        tcl.write_text(
            'if {[catch {\n'
            f'  open_saif {raw_saif.as_posix()}\n'
            '  set objs [get_objects -r /tb_fair/dut/*]\n'
            '  if {[llength $objs] == 0} { error "No DUT objects" }\n'
            '  log_saif $objs\n'
            '  run all\n'
            '  close_saif\n'
            '  puts "V2_32_SAIF_OK"\n'
            '} err]} {\n'
            '  puts "V2_32_TCL_ERR: $err"\n'
            '  exit 1\n'
            '}\n'
            'exit 0\n', encoding='utf-8'
        )
        for cmd, logn in [
            ([xvlog, '--relax', str(d / f'{name}_funcsim.v'), str(d / 'tb_fair_32bit.v'), str(GLBL)], 'xvlog_saif.log'),
            ([xelab, '--relax', '--debug', 'typical', '-L', 'unisims_ver', '-L', 'unimacro_ver',
              '-L', 'secureip', '--snapshot', 'tb_fair_sim', 'work.tb_fair', 'work.glbl'], 'xelab_saif.log'),
            ([xsim, 'tb_fair_sim', '-onfinish', 'stop', '-tclbatch', 'run_saif.tcl'], 'xsim_saif.log'),
        ]:
            rs = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=600)
            (d / logn).write_text(rs.stdout + '\n' + rs.stderr, encoding='utf-8')
            if rs.returncode != 0 or any(ln.startswith(('ERROR:', 'V2_32_TCL_ERR:')) for ln in rs.stdout.splitlines()):
                raise RuntimeError(f'{name} {logn} failed:\n{rs.stdout[-900:]}')

    if not norm_saif.exists():
        nrep = normalize_saif(raw_saif, norm_saif, norm10_saif)
        print(f'[{name}] Normalized {nrep} escaped SAIF net names.')

    if not (d / f'{name}_ooc_power_fair_saif_10x.rpt').exists():
        print(f'[{name}] Annotating SAIF & reporting power...')
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(ROOT / 'v2/run_v2_step2.tcl'),
                            '-log', str(d / 'step2.log'), '-nojournal',
                            '-tclargs', name, str(d), str(norm_saif)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(f'{name} step2 failed:\n{r.stdout[-900:]}')

    util = (d / f'{name}_ooc_utilization.rpt').read_text(errors='ignore')
    tim = (d / f'{name}_ooc_timing.rpt').read_text(errors='ignore')
    p1 = (d / f'{name}_ooc_power_fair_saif.rpt').read_text(errors='ignore')
    p10 = (d / f'{name}_ooc_power_fair_saif_10x.rpt').read_text(errors='ignore')
    sw = (d / f'{name}_ooc_switching_activity.rpt').read_text(errors='ignore')
    lut = int(re.search(r'\|\s*CLB LUTs\*?\s*\|\s*(\d+)', util).group(1))
    m_c8 = re.search(r'\|\s*CARRY8\s*\|\s*(\d+)', util)
    c8 = int(m_c8.group(1)) if m_c8 else 0
    m_dp = re.search(r'Data Path Delay:\s*([0-9.]+)ns\s*\(logic\s*([0-9.]+)ns.*route\s*([0-9.]+)ns', tim)
    m_ll = re.search(r'Logic Levels:\s*(\d+)', tim)
    m_mat = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', p1)
    dyn_mw = float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', p10).group(1)) * 100.0
    clb_mw = float(re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', p10).group(1)) * 100.0
    sig_mw = float(re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', p10).group(1)) * 100.0
    stat_w = float(re.search(r'Device Static \(W\)\s*\|\s*([0-9.]+)', p10).group(1))
    tot_ns = float(m_dp.group(1))
    return {
        'design': name, 'LUT': lut, 'CARRY8': c8,
        'delay_ns': tot_ns, 'logic_ns': float(m_dp.group(2)), 'route_ns': float(m_dp.group(3)),
        'LL': int(m_ll.group(1)) if m_ll else -1,
        'dyn_mW': round(dyn_mw, 2), 'clb_mW': round(clb_mw, 2), 'sig_mW': round(sig_mw, 2),
        'static_W': stat_w, 'PDP_pJ': round(dyn_mw * tot_ns, 2),
        'saif_match_pct': float(m_mat.group(1)) if m_mat else -1.0,
        'fb_12500': sw.count('signal rate = 12500 (D)'),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build-only', action='store_true')
    ap.add_argument('--run-all', action='store_true')
    ap.add_argument('--with-repl', action='store_true')
    args = ap.parse_args()

    cfgs = list(CONFIGS)
    if args.with_repl:
        cfgs.append(('V2C_32x32_Fr8_28_Fp_30_C8_REPL', 28, 30, 'ABM_32x32_F30', True))

    built = []
    for name, fr8, fppa, v1_ref, repl in cfgs:
        rtl = build_variant(name, fr8, fppa, repl)
        built.append((name, fr8, fppa, v1_ref, rtl))

    if not args.run_all:
        return

    hw_rows, acc_rows, crn_rows = [], [], []
    for name, fr8, fppa, v1_ref, rtl in built:
        d_hw = RES_DIR / name
        d_hw.mkdir(parents=True, exist_ok=True)
        hw = run_ooc_and_saif(name, rtl, d_hw)
        hw['F_R8'] = fr8; hw['F_PPA'] = fppa; hw['v1_ref'] = v1_ref
        hw_rows.append(hw)
        print(f"  [HW {name}] LUT={hw['LUT']} C8={hw['CARRY8']} {hw['delay_ns']:.3f}ns {hw['dyn_mW']:.2f}mW PDP={hw['PDP_pJ']:.2f}pJ SAIF={hw['saif_match_pct']}% fb={hw['fb_12500']}")

        # 1M XSim RTL
        d_1m = RES_DIR / f'{name}_1M'
        csv_1m = d_1m / 'sim_results.csv'
        if not (csv_1m.exists() and csv_1m.stat().st_size == 36_000_000):
            print(f'[{name}] Running full 1,000,000-pair XSim RTL simulation...')
            run_xsim(d_1m, rtl, TB_1M, 'tb_top', 'tb_1m_sim', [STIM_1M])
        st_1m = compute_stats_32(csv_1m, name)
        assert st_1m['N'] == 1_000_000, f"{name}: expected 1,000,000 rows, got {st_1m['N']}"
        st_1m['v1_ref'] = v1_ref
        acc_rows.append(st_1m)
        print(f"  [1M {name}] N={st_1m['N']} xz={st_1m['xz']} MED={st_1m['MED']:.2e} MRED={st_1m['MRED_pct']:.4f}% PRED={st_1m['PRED_le_2pct']:.4f}% bias={st_1m['mean_bias']:+.2e} max={st_1m['max_abs']:.2e}")

        # 34,225 corner cases
        d_c = RES_DIR / f'{name}_corners'
        if not (d_c / 'corner_results.csv').exists():
            print(f'[{name}] Running 34,225 directed corner-case XSim RTL simulation...')
            run_xsim(d_c, rtl, CORNER_DIR / 'tb_corner_32bit.v', 'tb_corner', 'tb_crn_sim', [CORNER_DIR / 'corner_32bit_pairs.txt'])
        st_c = compute_stats_32(d_c / 'corner_results.csv', name)
        crn_rows.append(st_c)
        print(f"  [CRN {name}] N={st_c['N']} xz={st_c['xz']} exact={st_c['exact_pct']:.2f}% max={st_c['max_abs']:.2e}")

    for fn, rows in [
        ('v2c_32x32_hw_summary.csv', hw_rows),
        ('v2c_32x32_1M_accuracy.csv', acc_rows),
        ('v2c_32x32_corners.csv', crn_rows),
    ]:
        p = RES_DIR / fn
        with p.open('w', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            wr.writeheader(); wr.writerows(rows)
        print(f'Wrote {p}')


if __name__ == '__main__':
    main()
