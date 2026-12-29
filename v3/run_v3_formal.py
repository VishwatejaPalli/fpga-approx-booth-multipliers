#!/usr/bin/env python3
"""Formal verification of V3A_16x16_OUT_GATE and V3B_16x16_B_GATE using OSS CAD Suite (SBY + Bitwuzla).
Proves for BOTH V3 variants:
  1) ZERO_A:       (a == 0) => (product == 0)   across all 2^16 b
  2) ZERO_B:       (b == 0) => (product == 0)   across all 2^16 a
  3) NZ_EQUIV_V2C: (a != 0) => (p_v3 == p_v2c)  across all 2^16 * (2^16 - 1) non-zero-a pairs
Zero physical FPGA required — mathematically exhaustive over all 2^32 input combinations!
"""
import csv, os, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / 'v3'
PROOFS = V3 / 'formal_proofs'
RES = V3 / 'RESULTS'
RES.mkdir(parents=True, exist_ok=True)
PROOFS.mkdir(parents=True, exist_ok=True)

OSS_ROOT = Path(r'C:\Users\palli\oss-cad-suite')
CELLS_SIM = OSS_ROOT / 'share' / 'yosys' / 'xilinx' / 'cells_sim.v'

V2C_RTL = ROOT / 'v2/combined_architecture/V2C_16x16_Fr8_18_Fp_20_C8/rtl'
VARIANTS = [
    ('V3A_16x16_OUT_GATE', V3 / 'V3A_16x16_OUT_GATE/rtl'),
    ('V3B_16x16_B_GATE',   V3 / 'V3B_16x16_B_GATE/rtl'),
]


def oss_env():
    env = os.environ.copy()
    env['PATH'] = f"{OSS_ROOT / 'bin'};{OSS_ROOT / 'lib'};{env.get('PATH', '')}"
    env['YOSYSHQ_ROOT'] = str(OSS_ROOT) + '\\'
    return env


def run_sby(sby_path: Path, timeout_s=180):
    t0 = time.time()
    p = subprocess.Popen(
        [str(OSS_ROOT / 'bin' / 'sby.exe'), '-f', sby_path.name],
        cwd=sby_path.parent, env=oss_env(),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        out, _ = p.communicate(timeout=timeout_s)
        rc = p.returncode
        timed_out = False
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
        out, _ = p.communicate()
        rc = -9
        timed_out = True
    dt = round(time.time() - t0, 2)
    (sby_path.parent / 'run.log').write_text(out or '', encoding='utf-8')
    if timed_out:
        return 'TIMEOUT', dt
    if rc == 0 and 'DONE (PASS' in (out or ''):
        return 'PASS', dt
    if 'DONE (FAIL' in (out or ''):
        return 'FAIL', dt
    return f'ERROR(rc={rc})', dt


def write_zero_proof(name: str, rtl_dir: Path, prop: str):
    d = PROOFS / f'{name}_{prop}'
    d.mkdir(parents=True, exist_ok=True)
    vfiles = sorted(rtl_dir.glob('*.v'))
    cond = 'a == 16\'d0' if prop == 'ZERO_A' else 'b == 16\'d0'
    (d / 'miter.sv').write_text(
        f"module miter(input wire [15:0] a, input wire [15:0] b);\n"
        f"  wire [31:0] product;\n"
        f"  top dut(.a(a), .b(b), .product(product));\n"
        f"  always @(*) begin\n"
        f"    if ({cond}) assert(product == 32'd0);\n"
        f"  end\n"
        f"endmodule\n", encoding='utf-8'
    )
    f_list = ' '.join(f'"{vf.as_posix()}"' for vf in vfiles)
    sby = d / f'{name}_{prop}.sby'
    sby.write_text(
        f"[options]\nmode bmc\ndepth 1\n\n"
        f"[engines]\nsmtbmc bitwuzla\n\n"
        f"[script]\n"
        f'read_verilog -sv {f_list} "{CELLS_SIM.as_posix()}"\n'
        f"hierarchy -check -top top\n"
        f"flatten\nproc; opt_expr; opt_clean\n"
        f"read_verilog -formal miter.sv\n"
        f"prep -top miter\n\n"
        f"[files]\nmiter.sv\n", encoding='utf-8'
    )
    return sby


def write_nz_equiv_proof(name: str, rtl_dir: Path):
    d = PROOFS / f'{name}_NZ_EQUIV_V2C'
    d.mkdir(parents=True, exist_ok=True)
    # Rename V3 top -> v3_top and V2C top -> v2c_top cleanly (share submodules once, same names!)
    v3_top = (rtl_dir / 'top.v').read_text(encoding='utf-8').replace('module top(', 'module v3_top(')
    v2_top = (V2C_RTL / 'top.v').read_text(encoding='utf-8').replace('module top(', 'module v2c_top(')
    (d / 'v3_top.v').write_text(v3_top, encoding='utf-8')
    (d / 'v2c_top.v').write_text(v2_top, encoding='utf-8')
    submods = [vf for vf in sorted(rtl_dir.glob('*.v')) if vf.name != 'top.v']
    (d / 'miter.sv').write_text(
        "module miter(input wire [15:0] a, input wire [15:0] b);\n"
        "  wire [31:0] p_v3, p_v2c;\n"
        "  v3_top  u_v3 (.a(a), .b(b), .product(p_v3));\n"
        "  v2c_top u_v2c(.a(a), .b(b), .product(p_v2c));\n"
        "  always @(*) begin\n"
        "    if (a != 16'd0) assert(p_v3 == p_v2c);\n"
        "  end\n"
        "endmodule\n", encoding='utf-8'
    )
    sub_list = ' '.join(f'"{vf.as_posix()}"' for vf in submods)
    sby = d / f'{name}_NZ_EQUIV_V2C.sby'
    sby.write_text(
        f"[options]\nmode bmc\ndepth 1\n\n"
        f"[engines]\nsmtbmc bitwuzla\n\n"
        f"[script]\n"
        f'read_verilog -sv {sub_list} v3_top.v v2c_top.v "{CELLS_SIM.as_posix()}"\n'
        f"read_verilog -formal -sv miter.sv\n"
        f"hierarchy -check -top miter\n"
        f"flatten\nproc; opt_expr; opt_clean\n"
        f"prep -top miter\n\n"
        f"[files]\nv3_top.v\nv2c_top.v\nmiter.sv\n", encoding='utf-8'
    )
    return sby


def main():
    rows = []
    for name, rtl_dir in VARIANTS:
        for prop in ('ZERO_A', 'ZERO_B'):
            sby = write_zero_proof(name, rtl_dir, prop)
            status, dt = run_sby(sby)
            print(f'[{name:20s}] {prop:13s} -> {status} ({dt:.2f}s)', flush=True)
            rows.append({'design': name, 'property': prop, 'solver': 'bitwuzla', 'status': status, 'runtime_s': dt,
                         'scope': 'Exhaustive 2^16' if prop.startswith('ZERO') else 'Exhaustive 2^32'})
        sby = write_nz_equiv_proof(name, rtl_dir)
        status, dt = run_sby(sby)
        print(f'[{name:20s}] NZ_EQUIV_V2C  -> {status} ({dt:.2f}s)', flush=True)
        rows.append({'design': name, 'property': 'NZ_EQUIV_V2C', 'solver': 'bitwuzla', 'status': status, 'runtime_s': dt,
                     'scope': 'Exhaustive a!=0 (4,294,901,760 pairs)'})

    out_csv = RES / 'v3_formal_summary.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    print(f'\nWrote {out_csv} ({len(rows)} rows)')
    if not all(r['status'] == 'PASS' for r in rows):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
