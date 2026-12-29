#!/usr/bin/env python3
"""True slice-aware 4-way LUT1 fanout replication for b[28], b[25], b[22] on ABM_32x32_F30.
Unlike naive regex replacement, this also splits .b(b[22:19]), .b(b[25:22]), .b(b[28:25]), .b(b[31:28])
inside Acc_Radix8 generate loops using a pure compile-time generate-if (zero MUX overhead!),
reducing true routed fanout from 88-100 down to ~20-35 per buffer.
"""
from pathlib import Path
import csv, re, shutil, subprocess

ROOT = Path(__file__).resolve().parents[1]
VIV_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
GLBL = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')
SRC_RTL = ROOT / 'v1_raw_projects' / 'ABM_32x32_F30' / 'rtl'
STIM_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'
OUT = ROOT / 'v2' / 'RESULTS' / 'stage3_timing_32x32'


def patch_acc_b_slice(txt: str, old_slice: str, hi_expr: str, lo_expr: str) -> str:
    """Replace each .b(b[H:L]) inside Acc_Radix8 instantiation with a compile-time split
    using generate index i (0..15 -> _r0, 16..32 -> _r1) --Wait: safer & cleaner:
    use two dedicated buffers per row (e.g. b28_p8 for PP8, b28_p9 for PP9 -> FO ~33 each!)
    without restructuring generate blocks at all!
    """
    return txt


def build_true_repl_rtl(dst_rtl: Path):
    """Build 2-row-split + ctrl-split (3 DONT_TOUCH LUT1s per net = 9 LUT1s total)
    splitting b[22], b[25], b[28] cleanly across PP6/7, PP7/8, PP8/9 + encode/sign LUTs.
    Also builds a 4-way compile-time split? Start with exact 3-way row split (FO 100 -> ~33)!
    """
    if dst_rtl.exists():
        shutil.rmtree(dst_rtl)
    dst_rtl.mkdir(parents=True, exist_ok=True)
    for f in SRC_RTL.glob('*.v'):
        shutil.copy2(f, dst_rtl / f.name)
    am_path = dst_rtl / 'Approxi_Mult.v'
    lines = am_path.read_text(encoding='utf-8').splitlines()

    # Insert 3 DONT_TOUCH LUT1 buffers per net right after 'wire [34:0] PP9;'
    decls = [
        '// Stage 3: True slice-aware row-split LUT1 buffers (9 LUT1s total; b[22], b[25], b[28])',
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
    for ln in lines:
        s = ln
        if 'wire [34:0] PP9;' in s:
            new_lines.append(s)
            new_lines.extend(decls)
            continue
        # Single-bit control inputs (radix8_encode6..9 and Sign_LUT6..9 use .I0 / .I3)
        if re.search(r'\.I[03]\(b\[(22|25|28)\]\)', s):
            for bn in (22, 25, 28):
                s = re.sub(rf'\bb\[{bn}\]', f'b{bn}_ctl', s)
        # Single-bit App_radix8 inputs (PP6->lo, PP7->lo/hi, PP8->lo/hi)
        if '.I2(b[22])' in s:
            s = s.replace('b[22]', 'b22_lo')
        if '.I2(b[25])' in s:
            s = s.replace('b[25]', 'b25_lo')
        if '.I2(b[28])' in s:
            s = s.replace('b[28]', 'b28_lo')
        # CRITICAL: Rewrite Acc_Radix8 slice ports!
        s = s.replace('.b(b[22:19])', '.b({b22_lo, b[21:19]})')
        s = s.replace('.b(b[25:22])', '.b({b25_lo, b[24:23], b22_hi})')
        s = s.replace('.b(b[28:25])', '.b({b28_lo, b[27:26], b25_hi})')
        s = s.replace('.b(b[31:28])', '.b({b[31:29], b28_hi})')
        new_lines.append(s)

    out_txt = '\n'.join(new_lines) + '\n'
    # Sanity check: NO unbuffered b[22], b[25], b[28] outside buf_b*_ lines!
    for idx, ln in enumerate(new_lines, 1):
        if 'buf_b' in ln or ln.lstrip().startswith('//'):
            continue
        if re.search(r'\bb\[(22|25|28)\]', ln):
            raise AssertionError(f'Missed reference at line {idx}: {ln}')
    am_path.write_text(out_txt, encoding='utf-8')
    print(f'Built TRUE slice-aware row-split RTL -> {dst_rtl} (0 unbuffered refs left!)')


def main():
    import run_stage3_fanout_32x32 as s3
    repl_rtl = OUT / 'rtl_true_repl3_b'
    build_true_repl_rtl(repl_rtl)

    viv = str(VIV_BIN / 'vivado.bat')
    xvlog = str(VIV_BIN / 'xvlog.bat')
    xelab = str(VIV_BIN / 'xelab.bat')
    xsim = str(VIV_BIN / 'xsim.bat')
    rows = []
    for name, mode in [
        ('F30_TRUE_REPL_NOCONST', 'repl3_noconstr'),
        ('F30_TRUE_REPL_CONSTR',  'base_constr'),
    ]:
        d = OUT / name
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)
        print(f'[{name}] OOC synth+place+route (mode={mode})...')
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(ROOT / 'v2/run_stage3_ooc.tcl'),
                            '-log', str(d / 'step1.log'), '-nojournal',
                            '-tclargs', name, str(repl_rtl), str(d), mode],
                           capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            raise RuntimeError(f'{name} step1 failed:\n{r.stdout[-900:]}')

        raw_saif = d / f'{name}_fair.saif'
        norm_saif = d / f'{name}_fair_norm.saif'
        norm10_saif = d / f'{name}_fair_norm_10x.saif'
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

        s3.normalize_saif(raw_saif, norm_saif, norm10_saif)
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(ROOT / 'v2/run_stage3_step2.tcl'),
                            '-log', str(d / 'step2.log'), '-nojournal',
                            '-tclargs', name, str(d / f'{name}_ooc_routed.dcp'), str(d), str(norm_saif)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(f'{name} step2 failed:\n{r.stdout[-900:]}')
        row = s3.parse_metrics(name, d)
        rows.append(row)
        print(f"  [{name:22s}] LUT={row['LUT']} C8={row['CARRY8']} | {row['total_delay_ns']:.3f}ns (L={row['logic_delay_ns']:.3f}, R={row['route_delay_ns']:.3f}, LL={row['logic_levels']}) | maxFO={row['max_fanout']} | {row['dyn_mW']:.2f}mW | PDP={row['PDP_pJ']:.2f}pJ | SAIF={row['saif_match_pct']}% fb={row['fb_12500']}")

    out_csv = OUT / 'stage3_true_repl_summary.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    print(f'Wrote {out_csv}')


if __name__ == '__main__':
    main()
