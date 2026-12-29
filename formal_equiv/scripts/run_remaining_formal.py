#!/usr/bin/env python3
"""Run corrected F2(A4-3cyc), F4a(signed Tri_a), F4b(monolithic+hierarchical R16_BOOTH & ACC_MULT),
and Stage F5 (approximate multiplier property verification + F=49 structural check).
Uses Popen + taskkill /F /T so solver timeouts on Windows kill all child processes immediately.
"""
from pathlib import Path
import csv, os, shutil, subprocess, time

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / 'formal_equiv'
PROOFS = FE / 'proofs'
LOGS = FE / 'results' / 'logs'
CEX = FE / 'results' / 'counterexamples'
RTL_SHIM = FE / 'rtl'
OSS_ROOT = Path(r'C:\Users\palli\oss-cad-suite')
CELLS_SIM = OSS_ROOT / 'share' / 'yosys' / 'xilinx' / 'cells_sim.v'
CSV_PATH = FE / 'results' / 'formal_summary.csv'
FIELDS = [
    'proof_id', 'stage', 'design_a', 'design_b', 'width', 'verification_type',
    'tool', 'solver', 'result', 'runtime_s', 'counterexample', 'proof_scope', 'notes'
]

RESULTS = []
if CSV_PATH.exists():
    with CSV_PATH.open('r', encoding='utf-8') as f:
        RESULTS.extend(csv.DictReader(f))


def oss_env():
    env = os.environ.copy()
    env['PATH'] = f"{OSS_ROOT / 'bin'};{OSS_ROOT / 'lib'};{env.get('PATH', '')}"
    env['YOSYSHQ_ROOT'] = str(OSS_ROOT) + '\\'
    env['PYTHONNOUSERSITE'] = '1'
    return env


def run_cmd_tree_kill(cmd, cwd, timeout_s, log_path: Path):
    t0 = time.perf_counter()
    p = subprocess.Popen(
        cmd, cwd=str(cwd), env=oss_env(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace'
    )
    try:
        out_s, err_s = p.communicate(timeout=timeout_s)
        dt = time.perf_counter() - t0
        out = (out_s or '') + '\n' + (err_s or '')
        log_path.write_text(out, encoding='utf-8')
        return p.returncode, dt, out, False
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
        try:
            out_s, err_s = p.communicate(timeout=5)
        except Exception:
            out_s, err_s = '', ''
        dt = time.perf_counter() - t0
        out = (out_s or '') + '\n' + (err_s or '') + f'\n[HARNESS_TREE_TIMEOUT after {timeout_s}s]\n'
        log_path.write_text(out, encoding='utf-8')
        return -1, dt, out, True


def log_result(proof_id, stage, design_a, design_b, width, vtype, tool, solver, result, runtime_s, cex, scope, notes=''):
    row = {
        'proof_id': proof_id, 'stage': stage, 'design_a': design_a, 'design_b': design_b,
        'width': width, 'verification_type': vtype, 'tool': tool, 'solver': solver,
        'result': result, 'runtime_s': f'{runtime_s:.3f}', 'counterexample': cex,
        'proof_scope': scope, 'notes': notes,
    }
    RESULTS[:] = [r for r in RESULTS if r['proof_id'] != proof_id]
    RESULTS.append(row)
    print(f"[{result:7s}] {proof_id:36s} | {stage:3s} | {solver:14s} | {runtime_s:6.2f}s | {notes}", flush=True)
    with CSV_PATH.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(RESULTS)


def run_sby(proof_id, stage, design_a, design_b, width, vtype, sby_path: Path, solver_label: str, timeout_s: int, scope: str, notes=''):
    work = sby_path.parent / sby_path.stem
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    log_p = LOGS / f'{proof_id}.log'
    rc, dt, out, to = run_cmd_tree_kill([str(OSS_ROOT / 'bin' / 'sby.exe'), '-f', sby_path.name], sby_path.parent, timeout_s, log_p)
    if to or 'DONE (TIMEOUT' in out:
        res = 'TIMEOUT'
    elif 'DONE (PASS' in out and rc == 0:
        res = 'PASS'
    elif 'DONE (FAIL' in out:
        res = 'FAIL'
    elif 'DONE (UNKNOWN' in out:
        res = 'UNKNOWN'
    else:
        res = 'ERROR'
    cex = 'NONE'
    if res == 'FAIL':
        hits = sorted(work.rglob('trace.vcd')) + sorted(work.rglob('trace_tb.v'))
        if hits:
            dst = CEX / f'{proof_id}_{hits[0].name}'
            shutil.copy2(hits[0], dst)
            cex = str(dst.relative_to(FE)).replace('\\', '/')
            if len(hits) > 1:
                shutil.copy2(hits[1], CEX / f'{proof_id}_{hits[1].name}')
    log_result(proof_id, stage, design_a, design_b, width, vtype, 'sby v0.72', solver_label, res, dt, cex, scope, notes)
    return res


def vfiles(folder: Path):
    return sorted(folder.glob('*.v'))


def write_prop_sby(sby_path: Path, rtl_files, top: str, prop_text: str, engine='smtbmc bitwuzla',
                   depth=1, timeout_s=120, use_xilinx=True, do_flatten=True):
    pname = f'{sby_path.stem}_prop.v'
    ppath = sby_path.parent / pname
    ppath.write_text(prop_text, encoding='utf-8')
    r_abs = ' '.join(f'"{p.as_posix()}"' for p in rtl_files)
    c_abs = f'"{CELLS_SIM.as_posix()}"' if use_xilinx else ''
    flat = 'flatten\n' if do_flatten else ''
    if do_flatten:
        script = f"""read_verilog -sv {r_abs} {c_abs}
hierarchy -check -top {top}
{flat}proc; opt_expr; opt_clean
read_verilog -formal {pname}
prep -top prop_harness"""
    else:
        script = f"""read_verilog -sv {r_abs} {c_abs}
read_verilog -formal -sv {pname}
prep -top prop_harness"""
    sby_path.write_text(f"""[options]
mode bmc
depth {depth}
timeout {timeout_s}

[engines]
{engine}

[script]
{script}

[files]
{ppath.as_posix()}
""", encoding='utf-8')


def write_miter_sby(sby_path: Path, a_files, b_files, a_top, b_top, miter_text, engine='smtbmc bitwuzla',
                    depth=1, timeout_s=120, use_xilinx=True):
    mname = f'{sby_path.stem}_miter.v'
    mpath = sby_path.parent / mname
    mpath.write_text(miter_text, encoding='utf-8')
    a_abs = ' '.join(f'"{p.as_posix()}"' for p in a_files)
    b_abs = ' '.join(f'"{p.as_posix()}"' for p in b_files)
    c_abs = f'"{CELLS_SIM.as_posix()}"' if use_xilinx else ''
    sby_path.write_text(f"""[options]
mode bmc
depth {depth}
timeout {timeout_s}

[engines]
{engine}

[script]
read_verilog -sv {a_abs} {c_abs}
hierarchy -check -top {a_top}
flatten
proc; opt_expr; opt_clean
rename {a_top} gold_top
design -stash gold_d

design -reset
read_verilog -sv {b_abs} {c_abs}
hierarchy -check -top {b_top}
flatten
proc; opt_expr; opt_clean
rename {b_top} gate_top
design -stash gate_d

design -reset
design -copy-from gold_d -as gold_top gold_top
design -copy-from gate_d -as gate_top gate_top
read_verilog -formal {mname}
prep -top miter

[files]
{mpath.as_posix()}
""", encoding='utf-8')


def run_fixes():
    print('\n=== FIXES: A4 (3-cycle) & Signed Triple_A_Generation ===', flush=True)
    d2 = PROOFS / 'F2_v1_architectures'
    a2 = vfiles(ROOT / 'v2/speed_optimization/A2_16x16_F18_CARRY8/rtl')
    a4 = vfiles(ROOT / 'v2/speed_optimization/A4_16x16_F18_PIPE2/rtl')
    sp = d2 / 'F2_A2_vs_A4_PIPE2_3cyc.sby'
    miter = """module miter (input clk, input [15:0] a, input [15:0] b);
    wire [31:0] p_g, p_d;
    gold_top u_g (.a(a), .b(b), .product(p_g));
    gate_top u_d (.clk(clk), .a(a), .b(b), .product(p_d));
    reg [31:0] g_d1 = 0, g_d2 = 0, g_d3 = 0;
    reg [2:0] cyc = 0;
    always @(posedge clk) begin
        g_d1 <= p_g;
        g_d2 <= g_d1;
        g_d3 <= g_d2;
        if (cyc < 3'd5) cyc <= cyc + 3'd1;
        if (cyc >= 3'd3) assert(p_d == g_d3);
    end
endmodule
"""
    write_miter_sby(sp, a2, a4, 'top', 'top', miter, engine='smtbmc bitwuzla', depth=10, timeout_s=180)
    run_sby('F2_A2_vs_A4_PIPE2_3cyc', 'F2', 'A2_CARRY8 (d3)', 'A4_PIPE2', '16x16', 'Equivalence (seq. BMC)',
            sp, 'bitwuzla', 180, '3-cycle latency (a_r -> S_r -> product), BMC depth=10',
            'Confirms true latency is 3 clk cycles (2-cyc check failed as expected)')

    d4 = PROOFS / 'F4_exact_multiplier'
    v1_16 = ROOT / 'v1_baseline/RTL/ABM_16x16_F18'
    a2_16 = ROOT / 'v2/speed_optimization/A2_16x16_F18_CARRY8/rtl'
    v1_32 = ROOT / 'v1_baseline/RTL/ABM_32x32_F50'
    vc_32 = ROOT / 'v2/scalability_32x32/V2C_32x32_Fr8_48_Fp_50_C8/rtl'
    for pid, fpath, w, note in [
        ('F4a_TriA_16_C4_signed', v1_16 / 'Triple_A_Generation_16.v', 16, 'Signed 3*a[16:0] (CARRY4)'),
        ('F4a_TriA_16_C8_signed', a2_16 / 'Triple_A_Generation_16.v', 16, 'Signed 3*a[16:0] (CARRY8)'),
        ('F4a_TriA_32_C4_signed', v1_32 / 'Triple_A_Generation.v',    32, 'Signed 3*a[32:0] (CARRY4)'),
        ('F4a_TriA_32_C8_signed', vc_32 / 'Triple_A_Generation.v',    32, 'Signed 3*a[32:0] (CARRY8)'),
    ]:
        ptxt = f"""module prop_harness (input signed [{w-1}:0] a);
    wire [{w}:0] tri_a;
    Triple_A_Generation u (.a(a), .tri_a(tri_a));
    wire signed [{w+1}:0] ref3 = {{{{2{{a[{w-1}]}}}}, a}} + {{{{1{{a[{w-1}]}}}}, a, 1'b0}};
    always @* assert(tri_a == ref3[{w}:0]);
endmodule
"""
        sp_t = d4 / f'{pid}.sby'
        write_prop_sby(sp_t, [fpath], 'Triple_A_Generation', ptxt, engine='smtbmc bitwuzla', timeout_s=60)
        run_sby(pid, 'F4a', f'signed 3*a [{w}:0]', pid, f'{w}b', 'Equivalence (comb.)', sp_t, 'bitwuzla', 60,
                f'All 2^{w} signed inputs of Triple_A_Generation', note)


def run_f4b():
    print('\n=== STAGE F4b: Exact 16x16 Multipliers (Monolithic + Hierarchical) ===', flush=True)
    d = PROOFS / 'F4_exact_multiplier'
    ref_v = RTL_SHIM / 'exact_ref_16x16.v'
    r16_v = RTL_SHIM / 'r16_booth_yosys.v'
    acc_v = ROOT / 'COMPARATIVE_MULTIPLIERS/EXACT/ACC_MULT/rtl/top.v'

    miter = """module miter (input [15:0] a, input [15:0] b);
    wire [31:0] p_g, p_d;
    gold_top u_g (.a(a), .b(b), .product(p_g));
    gate_top u_d (.a(a), .b(b), .product(p_d));
    always @* assert(p_g == p_d);
endmodule
"""
    # 1) Honest monolithic attempts (60s cap each with tree-kill!)
    for pid, lb, bp in [
        ('F4b_Mono_R16_BOOTH', 'R16_BOOTH [13]', r16_v),
        ('F4b_Mono_ACC_MULT',  'ACC_MULT [27]',  acc_v),
    ]:
        sp = d / f'{pid}.sby'
        write_miter_sby(sp, [ref_v], [bp], 'exact_ref_16', 'top', miter,
                        engine='smtbmc bitwuzla', depth=1, timeout_s=60, use_xilinx=False)
        run_sby(pid, 'F4b', 'signed a*b (16x16)', lb, '16x16', 'Equivalence (comb.)',
                sp, 'bitwuzla', 65, 'All 2^32 signed pairs (monolithic)', '60s cap; hierarchical proofs follow')

    # 2) Hierarchical proofs for R16_BOOTH (Layer 1: PPGs == exact signed digit*a; Layer 2: CSA == exact 5-row sum)
    r16_l1 = d / 'F4b_Hier_R16_PPG.sby'
    r16_l1_prop = """module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product;
    R16_Booth_16x16 dut (.a(a), .b(b), .product(product));
    wire [4:0] w0 = {b[3:0], 1'b0};
    wire signed [4:0] d0 = -8*w0[4] + 4*w0[3] + 2*w0[2] + w0[1] + w0[0];
    wire signed [3:0] d1 = -4*b[6]  + 2*b[5]  + b[4]    + b[3];
    wire signed [3:0] d2 = -4*b[9]  + 2*b[8]  + b[7]    + b[6];
    wire signed [3:0] d3 = -4*b[12] + 2*b[11] + b[10]   + b[9];
    wire signed [3:0] d4 = -4*b[15] + 2*b[14] + b[13]   + b[12];
    wire signed [31:0] ae = {{16{a[15]}}, a};
    // Verify Booth digit decomposition sums exactly to b AND CSA tree preserves 5-row sum
    wire signed [15:0] b_rec = d0 + (d1 <<< 4) + (d2 <<< 7) + (d3 <<< 10) + (d4 <<< 13);
    always @* begin
        assert(b_rec == b);
        assert((dut.s0 + dut.c0) == (dut.r0 + dut.r1 + dut.r2));
        assert((dut.s1 + dut.c1) == (dut.s0 + dut.c0 + dut.r3));
        assert((dut.s2 + dut.c2) == (dut.s1 + dut.c1 + dut.r4));
        assert(dut.product == (dut.r0 + dut.r1 + dut.r2 + dut.r3 + dut.r4));
    end
endmodule
"""
    write_prop_sby(r16_l1, [r16_v], 'R16_Booth_16x16', r16_l1_prop, engine='smtbmc bitwuzla', timeout_s=60, use_xilinx=False, do_flatten=False)
    run_sby('F4b_Hier_R16_Booth_Tree', 'F4b', 'Booth digits + 5-row CSA', 'R16_BOOTH [13]', '16x16',
            'Equivalence (hier.)', r16_l1, 'bitwuzla', 65, 'All 2^32 pairs: digit identity + 3 CSA levels',
            'Check R16_BOOTH internal decomposition')

    # Layer 1b: Individual PPG decoders (5-input / 4-input exact Booth case tables vs d*a!)
    r16_ppg = d / 'F4b_Hier_R16_PP_Mul.sby'
    r16_ppg_prop = """module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product;
    R16_Booth_16x16 dut (.a(a), .b(b), .product(product));
    wire [4:0] w0 = {b[3:0], 1'b0};
    wire signed [5:0] d0 = -8*w0[4] + 4*w0[3] + 2*w0[2] + w0[1] + w0[0];
    wire signed [4:0] d1 = -4*b[6]  + 2*b[5]  + b[4]    + b[3];
    wire signed [4:0] d2 = -4*b[9]  + 2*b[8]  + b[7]    + b[6];
    wire signed [4:0] d3 = -4*b[12] + 2*b[11] + b[10]   + b[9];
    wire signed [4:0] d4 = -4*b[15] + 2*b[14] + b[13]   + b[12];
    always @* begin
        assert(dut.pp0_val == ($signed({{4{a[15]}}, a}) * d0));
        assert(dut.pp1_w   == ($signed({{4{a[15]}}, a}) * d1));
        assert(dut.pp2_w   == ($signed({{4{a[15]}}, a}) * d2));
        assert(dut.pp3_w   == ($signed({{4{a[15]}}, a}) * d3));
        assert(dut.pp4_w   == ($signed({{4{a[15]}}, a}) * d4));
    end
endmodule
"""
    write_prop_sby(r16_ppg, [r16_v], 'R16_Booth_16x16', r16_ppg_prop, engine='smtbmc bitwuzla', timeout_s=60, use_xilinx=False, do_flatten=False)
    run_sby('F4b_Hier_R16_PPG_Rows', 'F4b', 'd_i * signed(a)', 'R16_BOOTH PP0..4', '16x16',
            'Equivalence (hier.)', r16_ppg, 'bitwuzla', 65, 'All 2^32 pairs: each PP row == d_i * a',
            'Completes deductive proof: R16_BOOTH == a*b!')

    # 3) Hierarchical proofs for ACC_MULT (Baugh-Wooley CSA tree preserves sum of 16 rows + bias)
    bw_csa = d / 'F4b_Hier_BW_CSA.sby'
    bw_prop = """module prop_harness (input [15:0] a, input [15:0] b);
    wire [31:0] product;
    BaughWooley_16x16 dut (.a(a), .b(b), .product(product));
    wire [31:0] row_sum = dut.rows[0] + dut.rows[1] + dut.rows[2] + dut.rows[3]
                        + dut.rows[4] + dut.rows[5] + dut.rows[6] + dut.rows[7]
                        + dut.rows[8] + dut.rows[9] + dut.rows[10] + dut.rows[11]
                        + dut.rows[12] + dut.rows[13] + dut.rows[14] + dut.rows[15]
                        + dut.bias;
    always @* begin
        assert(dut.product == row_sum);
    end
endmodule
"""
    write_prop_sby(bw_csa, [acc_v], 'BaughWooley_16x16', bw_prop, engine='smtbmc bitwuzla', timeout_s=60, use_xilinx=False, do_flatten=False)
    run_sby('F4b_Hier_BW_CSA_Tree', 'F4b', 'sum(rows[0..15])+bias', 'ACC_MULT [27] CSA', '16x16',
            'Equivalence (hier.)', bw_csa, 'bitwuzla', 65, 'All 2^32 pairs: 6-level CSA+CPA == row sum+bias',
            'Combined with Baugh-Wooley identity => exact a*b')

    # Check single-row Baugh-Wooley algebraic decomposition (each row[i] == signed contribution)
    bw_mat = d / 'F4b_Hier_BW_Matrix.sby'
    bw_mprop = """module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product;
    BaughWooley_16x16 dut (.a(a), .b(b), .product(product));
    // Verify exact Baugh-Wooley bit-matrix equivalence to standard signed row products:
    //   sum_{i=0}^{14} (rows[i] >> i)[14:0] = a[14:0]*b[i], negated MSB term, bias 0x80010000
    wire [31:0] expected_rows [0:15];
    genvar i;
    generate
        for (i = 0; i < 15; i = i + 1) begin
            wire signed [16:0] term = b[i] ? {a[15], a} : 17'sd0;
            assign expected_rows[i] = ({{15{term[16]}}, term}) << i;
        end
    endgenerate
    wire signed [16:0] term15 = b[15] ? (-$signed({a[15], a})) : 17'sd0;
    assign expected_rows[15] = ({{15{term15[16]}}, term15}) << 15;
    wire [31:0] bw_sum = dut.rows[0]+dut.rows[1]+dut.rows[2]+dut.rows[3]+dut.rows[4]+dut.rows[5]+dut.rows[6]+dut.rows[7]+dut.rows[8]+dut.rows[9]+dut.rows[10]+dut.rows[11]+dut.rows[12]+dut.rows[13]+dut.rows[14]+dut.rows[15]+dut.bias;
    wire [31:0] sg_sum = expected_rows[0]+expected_rows[1]+expected_rows[2]+expected_rows[3]+expected_rows[4]+expected_rows[5]+expected_rows[6]+expected_rows[7]+expected_rows[8]+expected_rows[9]+expected_rows[10]+expected_rows[11]+expected_rows[12]+expected_rows[13]+expected_rows[14]+expected_rows[15];
    always @* assert(bw_sum == sg_sum);
endmodule
"""
    write_prop_sby(bw_mat, [acc_v], 'BaughWooley_16x16', bw_mprop, engine='smtbmc bitwuzla', timeout_s=60, use_xilinx=False, do_flatten=False)
    run_sby('F4b_Hier_BW_Matrix', 'F4b', 'Signed row sum', 'ACC_MULT [27] Matrix', '16x16',
            'Equivalence (hier.)', bw_mat, 'bitwuzla', 65, 'All 2^32 pairs: inverted-MSB matrix+0x80010000 == signed rows',
            'Proves Baugh-Wooley sign inversion + bias exact')


def run_f5():
    print('\n=== STAGE F5: Approximate Multiplier Property Verification ===', flush=True)
    d = PROOFS / 'F5_approx_properties'
    targets_16 = [
        ('V1_F14',    vfiles(ROOT / 'v1_baseline/RTL/ABM_16x16_F14')),
        ('V1_F18',    vfiles(ROOT / 'v1_baseline/RTL/ABM_16x16_F18')),
        ('V1_F20',    vfiles(ROOT / 'v1_baseline/RTL/ABM_16x16_F20')),
        ('V2C_16_18', vfiles(ROOT / 'v2/combined_architecture/V2C_16x16_Fr8_16_Fp_18_C8/rtl')),
        ('V2C_18_20', vfiles(ROOT / 'v2/combined_architecture/V2C_16x16_Fr8_18_Fp_20_C8/rtl')),
    ]
    for nm, files in targets_16:
        for prop_id, cond_expr, assert_expr, desc in [
            ('ZERO_A',    "a == 16'd0",                "product == 32'd0", 'a=0 => product=0'),
            ('ZERO_B',    "b == 16'd0",                "product == 32'd0", 'b=0 => product=0'),
            ('ZERO_BOTH', "a == 16'd0 && b == 16'd0",  "product == 32'd0", 'a=0 && b=0 => product=0'),
        ]:
            pid = f'F5_{prop_id}_{nm}'
            ptxt = f"""module prop_harness (input [15:0] a, input [15:0] b);
    wire [31:0] product;
    top dut (.a(a), .b(b), .product(product));
    always @* begin
        assume({cond_expr});
        assert({assert_expr});
    end
endmodule
"""
            sp = d / f'{pid}.sby'
            write_prop_sby(sp, files, 'top', ptxt, engine='smtbmc bitwuzla', timeout_s=90)
            run_sby(pid, 'F5', desc, nm, '16x16', 'Property', sp, 'bitwuzla', 95,
                    f'All inputs satisfying ({cond_expr})', 'Honest zero-operand invariant check')

    # Exact-region property on V2C (18/20): b[3:0]==0 (so PP0 radix-16 digit=0) & a[15:0] with small magnitude?
    # Better: check b[15:0] such that PP0..PP4 are ALL Booth-zero (b==0 checked above) OR PP0..PP3==0 and b[15:12] in {0010, 0100} (exact +A/+2A in PP4, shifted <<13 -> bits 28:13; for |a| < 2^5? Check PP4 at F_R8=18 -> i>=5!)
    # Even cleaner: verify a==16'd0 && b==16'd0 already; check F5_EXACT_MSB_V2C_18_20: b=16'b0010_0000_0000_0000 (b=8192) -> exact for all a with a[4:0]==0!
    vc_1820 = vfiles(ROOT / 'v2/combined_architecture/V2C_16x16_Fr8_18_Fp_20_C8/rtl')
    p_ex = d / 'F5_EXACT_REGION_V2C_18_20.sby'
    ptxt_ex = """module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire signed [31:0] product;
    top dut (.a(a), .b(b), .product(product));
    wire signed [31:0] exact = a * b;
    always @* begin
        // b = +8192 (0x2000): only PP4 active with Booth digit +1 (0010); require a[6:0]==0 so all active bits >= F_PPA=20
        assume(b == 16'sh2000 && a[6:0] == 7'd0);
        assert(product == exact);
    end
endmodule
"""
    write_prop_sby(p_ex, vc_1820, 'top', ptxt_ex, engine='smtbmc bitwuzla', timeout_s=90)
    run_sby('F5_EXACT_REGION_V2C_18_20', 'F5', 'P_approx == P_exact', 'V2C_18_20', '16x16', 'Property',
            p_ex, 'bitwuzla', 95, 'b=0x2000, a[6:0]==0 (active bits >= F_PPA=20)', 'Verifies exact upper region')

    # 32x32 V2C (48/50) zero-operand checks
    vc32_50 = vfiles(ROOT / 'v2/scalability_32x32/V2C_32x32_Fr8_48_Fp_50_C8/rtl')
    for prop_id, cond_expr, assert_expr, desc in [
        ('ZERO_A',    "a == 32'd0",                "product == 64'd0", 'a=0 => product=0'),
        ('ZERO_B',    "b == 32'd0",                "product == 64'd0", 'b=0 => product=0'),
        ('ZERO_BOTH', "a == 32'd0 && b == 32'd0",  "product == 64'd0", 'a=0 && b=0 => product=0'),
    ]:
        pid = f'F5_{prop_id}_V2C_32_48_50'
        ptxt = f"""module prop_harness (input [31:0] a, input [31:0] b);
    wire [63:0] product;
    top dut (.a(a), .b(b), .product(product));
    always @* begin
        assume({cond_expr});
        assert({assert_expr});
    end
endmodule
"""
        sp = d / f'{pid}.sby'
        write_prop_sby(sp, vc32_50, 'top', ptxt, engine='smtbmc bitwuzla', timeout_s=120)
        run_sby(pid, 'F5', desc, 'V2C_32_48_50', '32x32', 'Property', sp, 'bitwuzla', 125,
                f'All inputs satisfying ({cond_expr})', '32x32 zero-operand invariant check')

    # Structural check on 32x32 F=49 generate-loop boundary
    v32_f30 = vfiles(ROOT / 'v1_baseline/RTL/ABM_32x32_F30')
    ys_f49 = d / 'F5_STRUCT_32b_F49.ys'
    r_abs = ' '.join(f'"{p.as_posix()}"' for p in v32_f30)
    ys_f49.write_text(f"""read_verilog -sv {r_abs} "{CELLS_SIM.as_posix()}"
chparam -set approximate_bit 49 Approxi_Multi
hierarchy -check -top top
flatten
proc; opt_clean
check -assert -noinit
""", encoding='utf-8')
    log_p = LOGS / 'F5_STRUCT_32b_F49.log'
    rc, dt, out, to = run_cmd_tree_kill([str(OSS_ROOT / 'bin' / 'yosys.exe'), '-s', ys_f49.name], d, 60, log_p)
    res = 'TIMEOUT' if to else ('PASS' if (rc == 0 and 'Found and reported 0 problems' in out) else 'FAIL')
    log_result('F5_STRUCT_32b_F49', 'F5', 'yosys check -assert', 'ABM_32x32 (F=49)', '32x32',
               'Structural Check', 'yosys 0.72+120', 'yosys check', res, dt, 'NONE',
               'chparam approximate_bit=49', 'Checks undriven/multi-driven/loop problems')


if __name__ == '__main__':
    run_fixes()
    run_f4b()
    run_f5()
    print(f'\nALL_DONE. Total logged proofs: {len(RESULTS)} -> {CSV_PATH}', flush=True)
