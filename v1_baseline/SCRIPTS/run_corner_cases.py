#!/usr/bin/env python3
"""Run expanded corner-case XSim verification across all 9 V1 configs + 32x32 F=49."""
from pathlib import Path
import csv
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
VIVADO_BIN = Path(r'C:\AMDDesignTools\2026.1\Vivado\bin')
TB_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'corner_cases'
OUT = ROOT / 'v1_baseline' / 'RESULTS' / 'corner_cases'
OUT.mkdir(parents=True, exist_ok=True)

TARGETS = [
    ('Exact_16x16', 16, True, None),
    ('ABM_16x16_F14', 16, False, None),
    ('ABM_16x16_F16', 16, False, None),
    ('ABM_16x16_F18', 16, False, None),
    ('ABM_16x16_F20', 16, False, None),
    ('Exact_32x32', 32, True, None),
    ('ABM_32x32_F30', 32, False, None),
    ('ABM_32x32_F40', 32, False, None),
    ('ABM_32x32_F50', 32, False, None),
    ('ABM_32x32_F49', 32, False, ('ABM_32x32_F30', TB_DIR / 'top_32x32_F49.v')),
]


def signed(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def check_csv(csv_path: Path, bits: int, is_exact: bool, expected_n: int):
    w = 2 * bits
    count = exact = xz_errors = 0
    max_abs = 0
    sum_abs = 0.0
    zero_ref = 0
    sum_rel = 0.0
    rel_cnt = 0
    key_samples = {}
    hi = (1 << (bits - 1)) - 1
    lo = -(1 << (bits - 1))
    watched = {
        (0, 0), (0, hi), (0, lo), (1, -1), (-1, -1),
        (hi, -1), (lo, 1), (lo, -1), (hi, hi), (lo, lo), (hi, lo),
    }
    with csv_path.open() as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            parts = s.split(',')
            if len(parts) != 3:
                xz_errors += 1
                continue
            try:
                a_u = int(parts[0], 16)
                b_u = int(parts[1], 16)
                p_u = int(parts[2], 16)
            except ValueError:
                xz_errors += 1
                continue
            a_s = signed(a_u, bits)
            b_s = signed(b_u, bits)
            p_s = signed(p_u, w)
            ref = a_s * b_s
            err = abs(p_s - ref)
            count += 1
            sum_abs += err
            if err > max_abs:
                max_abs = err
            if err == 0:
                exact += 1
            if ref == 0:
                zero_ref += 1
            else:
                sum_rel += err / abs(ref)
                rel_cnt += 1
            if (a_s, b_s) in watched:
                key_samples[f'{a_s}x{b_s}'] = {'ref': ref, 'dut': p_s, 'err': p_s - ref}

    status = 'PASS'
    if xz_errors > 0 or count != expected_n:
        status = 'FAIL_INCOMPLETE_OR_XZ'
    elif is_exact and exact != count:
        status = f'FAIL_EXACT_MISMATCH ({count - exact})'
    return {
        'samples': count, 'expected': expected_n, 'xz_errors': xz_errors,
        'exact_matches': exact, 'exact_pct': round(100.0 * exact / count, 4) if count else 0.0,
        'MED': sum_abs / count if count else 0.0,
        'NMED_2_2n_minus_1': (sum_abs / count) / (2**(2*bits - 1)) if count else 0.0,
        'MRED_pct': (100.0 * sum_rel / rel_cnt) if rel_cnt else 0.0,
        'zero_ref_samples': zero_ref,
        'max_abs': max_abs,
        'status': status,
    }, key_samples


def main():
    xvlog = str(VIVADO_BIN / 'xvlog.bat')
    xelab = str(VIVADO_BIN / 'xelab.bat')
    xsim = str(VIVADO_BIN / 'xsim.bat')
    glbl = Path(r'C:\AMDDesignTools\2026.1\Vivado\data\verilog\src\glbl.v')
    summary = []
    key_rows = []

    for name, bits, is_exact, override in TARGETS:
        src_proj = override[0] if override else name
        rtl_dir = ROOT / src_proj / 'rtl'
        rtl_files = sorted(f for f in rtl_dir.glob('*.v'))
        if override:
            rtl_files = [f for f in rtl_files if f.name != 'top.v'] + [override[1]]
        vec_file = TB_DIR / f'corner_{bits}bit_pairs.txt'
        tb_file = TB_DIR / f'tb_corner_{bits}bit.v'
        expected_n = sum(1 for l in vec_file.read_text().splitlines() if l.strip())

        with tempfile.TemporaryDirectory(prefix=f'corner_{name}_') as td:
            td = Path(td)
            shutil.copy2(vec_file, td / vec_file.name)
            cmd_v = [xvlog, '--relax'] + [str(f) for f in rtl_files] + [str(tb_file), str(glbl)]
            r1 = subprocess.run(cmd_v, cwd=td, capture_output=True, text=True)
            if r1.returncode != 0:
                print(f'[{name}] xvlog FAILED:\n{r1.stdout[-800:]}\n{r1.stderr[-400:]}')
                summary.append({'project': name, 'width': bits, 'status': 'FAIL_XVLOG'})
                continue
            cmd_e = [xelab, '--relax', '-L', 'unisims_ver', '-L', 'unimacro_ver', '-L', 'secureip', '--snapshot', 'tb_corner_sim', 'work.tb_corner', 'work.glbl']
            r2 = subprocess.run(cmd_e, cwd=td, capture_output=True, text=True)
            if r2.returncode != 0:
                print(f'[{name}] xelab FAILED:\n{r2.stdout[-800:]}\n{r2.stderr[-400:]}')
                summary.append({'project': name, 'width': bits, 'status': 'FAIL_XELAB'})
                continue
            cmd_s = [xsim, 'tb_corner_sim', '-R']
            r3 = subprocess.run(cmd_s, cwd=td, capture_output=True, text=True)
            if r3.returncode != 0 or not (td / 'corner_results.csv').exists():
                print(f'[{name}] xsim FAILED:\n{r3.stdout[-800:]}\n{r3.stderr[-400:]}')
                summary.append({'project': name, 'width': bits, 'status': 'FAIL_XSIM'})
                continue
            res, ks = check_csv(td / 'corner_results.csv', bits, is_exact, expected_n)
            res['project'] = name
            res['width'] = bits
            summary.append(res)
            for pair_name, d in ks.items():
                key_rows.append({'project': name, 'pair': pair_name, **d})
            print(f"[{name:14s}] {res['status']}  n={res['samples']}  exact={res['exact_pct']}%  MRED={res['MRED_pct']:.4f}%  max_abs={res['max_abs']}  xz={res['xz_errors']}")

    with (OUT / 'corner_case_summary.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)
    if key_rows:
        with (OUT / 'corner_case_key_pairs.csv').open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(key_rows[0].keys()))
            w.writeheader()
            w.writerows(key_rows)
    print(f'Saved corner-case results to {OUT}')


if __name__ == '__main__':
    main()
