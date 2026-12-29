#!/usr/bin/env python3
"""Unified Comparative Multiplier Verification, OOC P&R, and 100%-SAIF Benchmark Harness.
Runs EVERY design under strictly IDENTICAL conditions:
  - FPGA:       xcvu065-ffvc1517-3-e (Virtex UltraScale, speed -3, extended temp E)
  - Vivado:     2026.1 (win64), -mode out_of_context, -max_dsp 0
  - Accuracy:   Exact V1 1,000 x 1,000 = 1,000,000 outer-product signed pairs + 7,921 corners
  - Power SAIF: Identical 20,000 independent uniform signed pairs @ 100 MHz (100.0% matched, fb=0)
  - Metrics:    MRED%, NMED(2^31), PRED<=2%, MED, bias, max|e|, RMSE, error_rate%, sigma_e,
                LUT, FF, CARRY8, DSP, logic/route/total delay, logic levels,
                CLB/Signals/Dynamic/Static/Total power, PDP, ADP
"""
from pathlib import Path
import argparse, csv, math, re, shutil, subprocess

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / 'COMPARATIVE_MULTIPLIERS'
VIV_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
GLBL = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')

STIM_1M = ROOT / 'v1_raw_projects' / 'ABM_16x16_F14' / 'sim' / 'random_signed_16bit_numbers.txt'
TB_1M = ROOT / 'v1_raw_projects' / 'ABM_16x16_F14' / 'sim' / 'tb_top.v'
CORNER_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'corner_cases'
FAIR_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'

# Design registry: (name, group, rtl_dir, origin_note)
DESIGNS = [
    ('R4_BOOTH',     'EXACT',        COMP / 'EXACT/R4_BOOTH/rtl',            'Textbook exact modified Radix-4 Booth (CSA)'),
    ('R16_BOOTH',    'EXACT',        COMP / 'EXACT/R16_BOOTH/rtl',           'Reimplemented exact hybrid R8/R16 [13]'),
    ('ACC_MULT',     'EXACT',        COMP / 'EXACT/ACC_MULT/rtl',            'Reimplemented exact Baugh-Wooley [27]'),
    ('ABM1',         'APPROX_BOOTH', COMP / 'APPROX_BOOTH/ABM1/rtl',         'Jiang et al. TC 2016 [18]'),
    ('ABM2_C9',      'APPROX_BOOTH', COMP / 'APPROX_BOOTH/ABM2_C9/rtl',      'Jiang et al. TC 2016 [18]'),
    ('RAD64',        'APPROX_BOOTH', COMP / 'APPROX_BOOTH/RAD64/rtl',        'Leon et al. TVLSI 2018 [19]'),
    ('BOOTH_APPROX', 'APPROX_BOOTH', COMP / 'APPROX_BOOTH/BOOTH_APPROX/rtl', 'Ullah et al. TC 2021 [33]'),
    ('AxBM1',        'APPROX_BOOTH', COMP / 'APPROX_BOOTH/AxBM1/rtl',        'Waris et al. TCAS-II 2021 [34]'),
    ('AxBM2',        'APPROX_BOOTH', COMP / 'APPROX_BOOTH/AxBM2/rtl',        'Waris et al. TCAS-II 2021 [34]'),
    ('TRUNC_14',     'TRUNCATION',   COMP / 'TRUNCATION/TRUNC_14/rtl',       'Frustaci et al. TCAS-II 2020 [22]'),
    ('TRUNC_16',     'TRUNCATION',   COMP / 'TRUNCATION/TRUNC_16/rtl',       'Frustaci et al. TCAS-II 2020 [22]'),
]


def run_xsim(work_dir: Path, rtl_dir: Path, tb_path: Path, tb_mod: str, snap: str, stims: list, timeout=900):
    work_dir.mkdir(parents=True, exist_ok=True)
    for sf in stims:
        shutil.copy2(sf, work_dir / sf.name)
    vfiles = [str(p) for p in sorted(rtl_dir.glob('*.v'))] + [str(tb_path), str(GLBL)]
    for cmd, logn in [
        ([str(VIV_BIN / 'xvlog.bat'), '--relax'] + vfiles, 'xvlog.log'),
        ([str(VIV_BIN / 'xelab.bat'), '--relax', '-L', 'unisims_ver', '-L', 'unimacro_ver',
          '-L', 'secureip', '--snapshot', snap, f'work.{tb_mod}', 'work.glbl'], 'xelab.log'),
        ([str(VIV_BIN / 'xsim.bat'), snap, '-runall'], 'xsim.log'),
    ]:
        r = subprocess.run(cmd, cwd=work_dir, capture_output=True, text=True, timeout=timeout)
        (work_dir / logn).write_text(r.stdout + '\n' + r.stderr, encoding='utf-8')
        if r.returncode != 0 or any(ln.startswith('ERROR:') for ln in r.stdout.splitlines()):
            raise RuntimeError(f'{work_dir.name} {logn} failed:\n{r.stdout[-900:]}')


def compute_stats_16(csv_path: Path, label: str):
    n = 0; n_err = 0; n_nz = 0; n_pred2 = 0; xz = 0
    sum_e = 0.0; sum_abs = 0.0; sum_sq = 0.0; sum_red = 0.0; max_abs = 0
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
        'design': label, 'N': n, 'zero_ref': n - n_nz, 'xz': xz,
        'MED': round(med, 2), 'NMED_2_31': med / float(1 << 31),
        'NMED_e4': round((med / float(1 << 31)) * 1e4, 4),
        'MRED_pct': round((sum_red / n_nz) * 100.0, 4),
        'PRED_le_2pct': round((n_pred2 / n_nz) * 100.0, 4),
        'mean_bias': round(bias, 2), 'max_abs': max_abs,
        'RMSE': round(math.sqrt(mse), 2), 'sigma_e': round(math.sqrt(var), 2),
        'error_rate_pct': round((n_err / n) * 100.0, 4),
        'exact_pct': round((1.0 - n_err / n) * 100.0, 4),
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


def run_hw(name: str, rtl_dir: Path, d: Path):
    d.mkdir(parents=True, exist_ok=True)
    viv = str(VIV_BIN / 'vivado.bat')
    if not (d / f'{name}_funcsim.v').exists():
        print(f'[{name}] OOC synth + opt + place + route (-max_dsp 0)...', flush=True)
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(COMP / 'run_comp_ooc.tcl'),
                            '-log', str(d / 'step1.log'), '-nojournal',
                            '-tclargs', name, str(rtl_dir), str(d)],
                           capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError(f'{name} step1 failed:\n{r.stdout[-900:]}')

    raw_saif = d / f'{name}_fair.saif'
    norm_saif = d / f'{name}_fair_norm.saif'
    norm10_saif = d / f'{name}_fair_norm_10x.saif'
    if not raw_saif.exists():
        print(f'[{name}] Funcsim 20k SAIF simulation (100 MHz)...', flush=True)
        shutil.copy2(FAIR_DIR / 'fair_saif_16bit_20k.txt', d / 'fair_saif_16bit_20k.txt')
        shutil.copy2(FAIR_DIR / 'tb_fair_16bit.v', d / 'tb_fair_16bit.v')
        tcl = d / 'run_saif.tcl'
        tcl.write_text(
            'if {[catch {\n'
            f'  open_saif {raw_saif.as_posix()}\n'
            '  set objs [get_objects -r /tb_fair/dut/*]\n'
            '  if {[llength $objs] == 0} { error "No DUT objects" }\n'
            '  log_saif $objs\n'
            '  run all\n'
            '  close_saif\n'
            '  puts "COMP_SAIF_OK"\n'
            '} err]} {\n'
            '  puts "COMP_TCL_ERR: $err"\n'
            '  exit 1\n'
            '}\n'
            'exit 0\n', encoding='utf-8'
        )
        for cmd, logn in [
            ([str(VIV_BIN / 'xvlog.bat'), '--relax', str(d / f'{name}_funcsim.v'), str(d / 'tb_fair_16bit.v'), str(GLBL)], 'xvlog_saif.log'),
            ([str(VIV_BIN / 'xelab.bat'), '--relax', '--debug', 'typical', '-L', 'unisims_ver', '-L', 'unimacro_ver',
              '-L', 'secureip', '--snapshot', 'tb_fair_sim', 'work.tb_fair', 'work.glbl'], 'xelab_saif.log'),
            ([str(VIV_BIN / 'xsim.bat'), 'tb_fair_sim', '-onfinish', 'stop', '-tclbatch', 'run_saif.tcl'], 'xsim_saif.log'),
        ]:
            rs = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=600)
            (d / logn).write_text(rs.stdout + '\n' + rs.stderr, encoding='utf-8')
            if rs.returncode != 0 or any(ln.startswith(('ERROR:', 'COMP_TCL_ERR:')) for ln in rs.stdout.splitlines()):
                raise RuntimeError(f'{name} {logn} failed:\n{rs.stdout[-900:]}')

    if not norm_saif.exists():
        nrep = normalize_saif(raw_saif, norm_saif, norm10_saif)
        print(f'[{name}] Normalized {nrep} escaped SAIF net names.', flush=True)

    if not (d / f'{name}_ooc_power_10x.rpt').exists():
        print(f'[{name}] Annotating SAIF & reporting power...', flush=True)
        r = subprocess.run([viv, '-mode', 'batch', '-source', str(COMP / 'run_comp_step2.tcl'),
                            '-log', str(d / 'step2.log'), '-nojournal',
                            '-tclargs', name, str(d / f'{name}_ooc_routed.dcp'), str(d), str(norm_saif)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(f'{name} step2 failed:\n{r.stdout[-900:]}')

    util = (d / f'{name}_ooc_utilization.rpt').read_text(errors='ignore')
    tim = (d / f'{name}_ooc_timing.rpt').read_text(errors='ignore')
    p1 = (d / f'{name}_ooc_power_100mhz.rpt').read_text(errors='ignore')
    p10 = (d / f'{name}_ooc_power_10x.rpt').read_text(errors='ignore')
    sw = (d / f'{name}_switching_activity.rpt').read_text(errors='ignore')

    lut = int(re.search(r'\|\s*CLB LUTs\*?\s*\|\s*(\d+)', util).group(1))
    m_ff = re.search(r'\|\s*CLB Registers\s*\|\s*(\d+)', util)
    m_c8 = re.search(r'\|\s*CARRY8\s*\|\s*(\d+)', util)
    m_dsp = re.search(r'\|\s*DSPs\s*\|\s*(\d+)', util)
    m_dp = re.search(r'Data Path Delay:\s*([0-9.]+)ns\s*\(logic\s*([0-9.]+)ns.*route\s*([0-9.]+)ns', tim)
    m_ll = re.search(r'Logic Levels:\s*(\d+)', tim)
    m_mat = re.search(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%\s*\(([0-9,]+)\s*/\s*([0-9,]+)\)', p1)
    dyn_mw = float(re.search(r'Dynamic \(W\)\s*\|\s*([0-9.]+)', p10).group(1)) * 100.0
    clb_mw = float(re.search(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)', p10).group(1)) * 100.0
    sig_mw = float(re.search(r'\|\s*Signals\s*\|\s*<?([0-9.]+)', p10).group(1)) * 100.0
    stat_w = float(re.search(r'Device Static \(W\)\s*\|\s*([0-9.]+)', p10).group(1))
    tot_w = float(re.search(r'Total On-Chip Power \(W\)\s*\|\s*([0-9.]+)', p1).group(1))
    dly = float(m_dp.group(1))
    return {
        'design': name, 'LUT': lut, 'FF': int(m_ff.group(1)) if m_ff else 0,
        'CARRY8': int(m_c8.group(1)) if m_c8 else 0,
        'DSP': int(m_dsp.group(1)) if m_dsp else 0,
        'delay_ns': dly, 'logic_ns': float(m_dp.group(2)), 'route_ns': float(m_dp.group(3)),
        'LL': int(m_ll.group(1)) if m_ll else -1,
        'dyn_mW': round(dyn_mw, 2), 'clb_mW': round(clb_mw, 2), 'sig_mW': round(sig_mw, 2),
        'static_W': stat_w, 'total_W': tot_w,
        'PDP_pJ': round(dyn_mw * dly, 2), 'ADP_LUT_ns': round(lut * dly, 2),
        'saif_match_pct': float(m_mat.group(1)) if m_mat else -1.0,
        'saif_nets': f'{m_mat.group(2)}/{m_mat.group(3)}' if m_mat else 'PARSE_ERROR',
        'fb_12500': sw.count('signal rate = 12500 (D)'),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*', help='Run subset of design names')
    args = ap.parse_args()

    acc_dir = COMP / 'ACCURACY_RESULTS'
    hw_dir = COMP / 'FINAL_COMPARISON'
    acc_dir.mkdir(parents=True, exist_ok=True)
    hw_dir.mkdir(parents=True, exist_ok=True)

    targets = [d for d in DESIGNS if (not args.only or d[0] in args.only) and any(d[2].glob('*.v'))]
    if not targets:
        print('No matching RTL directories found!'); return

    hw_rows, acc_rows, crn_rows = [], [], []
    for name, grp, rtl, origin in targets:
        print(f'\n========== {name} ({grp}) — {origin} ==========', flush=True)
        # 1) 1M XSim RTL
        d_1m = acc_dir / f'{name}_1M'
        csv_1m = d_1m / 'sim_results.csv'
        if not (csv_1m.exists() and csv_1m.stat().st_size == 20_000_000):
            print(f'[{name}] Running 1,000,000-pair XSim RTL...', flush=True)
            run_xsim(d_1m, rtl, TB_1M, 'tb_top', 'tb_1m_sim', [STIM_1M])
        st_1m = compute_stats_16(csv_1m, name)
        assert st_1m['N'] == 1_000_000 and st_1m['xz'] == 0, f'{name} failed 1M check: {st_1m}'
        st_1m['group'] = grp; st_1m['origin'] = origin
        acc_rows.append(st_1m)
        print(f"  [1M] MRED={st_1m['MRED_pct']:.4f}% | NMEDe-4={st_1m['NMED_e4']:.4f} | PRED={st_1m['PRED_le_2pct']:.2f}% | MED={st_1m['MED']:.1f} | bias={st_1m['mean_bias']:+.1f} | xz={st_1m['xz']}", flush=True)

        # 2) 7,921 corner cases
        d_c = acc_dir / f'{name}_corners'
        csv_c = d_c / 'corner_results.csv'
        if not csv_c.exists():
            print(f'[{name}] Running 7,921 directed corners...', flush=True)
            run_xsim(d_c, rtl, CORNER_DIR / 'tb_corner_16bit.v', 'tb_corner', 'tb_crn_sim', [CORNER_DIR / 'corner_16bit_pairs.txt'])
        st_c = compute_stats_16(csv_c, name)
        crn_rows.append(st_c)
        print(f"  [CRN] N={st_c['N']} xz={st_c['xz']} exact={st_c['exact_pct']:.2f}% max={st_c['max_abs']}", flush=True)

        # 3) OOC + 100%-SAIF
        hw = run_hw(name, rtl, COMP / grp / name / 'ooc')
        hw['group'] = grp; hw['origin'] = origin
        hw_rows.append(hw)
        print(f"  [HW] LUT={hw['LUT']} FF={hw['FF']} C8={hw['CARRY8']} DSP={hw['DSP']} | {hw['delay_ns']:.3f}ns (L={hw['logic_ns']:.3f}, R={hw['route_ns']:.3f}, LL={hw['LL']}) | {hw['dyn_mW']:.2f}mW (CLB={hw['clb_mW']:.2f}) | PDP={hw['PDP_pJ']:.2f}pJ | SAIF={hw['saif_match_pct']}% fb={hw['fb_12500']}", flush=True)

    # Merge with existing rows if running a subset
    for fn, rows, key in [
        ('comparative_1M_accuracy.csv', acc_rows, 'design'),
        ('comparative_corners_7921.csv', crn_rows, 'design'),
        ('comparative_hw_ooc_100saif.csv', hw_rows, 'design'),
    ]:
        p = hw_dir / fn
        merged = {}
        if p.exists():
            for r in csv.DictReader(p.open()):
                merged[r[key]] = r
        for r in rows:
            merged[r[key]] = r
        all_r = list(merged.values())
        with p.open('w', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            wr.writeheader(); wr.writerows(all_r)
        print(f'Updated {p} ({len(all_r)} rows)', flush=True)


if __name__ == '__main__':
    main()
