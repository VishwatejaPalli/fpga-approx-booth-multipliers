#!/usr/bin/env python3
"""Complete hierarchical formal proofs for F4b (R16_BOOTH & ACC_MULT via explicit observability
wrappers inside formal_equiv/rtl/), fix F5_STRUCT_32b_F49 (-defer before chparam), and evaluate
exact nonzero product values for all 6 F5_ZERO_A counterexamples directly from RTL using Yosys eval.
"""
from pathlib import Path
import csv, os, re, shutil, subprocess, time

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / 'formal_equiv'
RTL = FE / 'rtl'
PROOFS = FE / 'proofs'
LOGS = FE / 'results' / 'logs'
CEX = FE / 'results' / 'counterexamples'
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
    p = subprocess.Popen(cmd, cwd=str(cwd), env=oss_env(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace')
    try:
        out_s, err_s = p.communicate(timeout=timeout_s)
        dt = time.perf_counter() - t0
        out = (out_s or '') + '\n' + (err_s or '')
        log_path.write_text(out, encoding='utf-8')
        return p.returncode, dt, out, False
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
        out_s, err_s = p.communicate(timeout=5)
        dt = time.perf_counter() - t0
        out = (out_s or '') + '\n' + (err_s or '') + f'\n[TIMEOUT after {timeout_s}s]\n'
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
    if to or 'DONE (TIMEOUT' in out: res = 'TIMEOUT'
    elif 'DONE (PASS' in out and rc == 0: res = 'PASS'
    elif 'DONE (FAIL' in out: res = 'FAIL'
    elif 'DONE (UNKNOWN' in out: res = 'UNKNOWN'
    else: res = 'ERROR'
    cex = 'NONE'
    if res == 'FAIL':
        hits = sorted(work.rglob('trace.vcd'))
        if hits:
            dst = CEX / f'{proof_id}_trace.vcd'
            shutil.copy2(hits[0], dst)
            cex = str(dst.relative_to(FE)).replace('\\', '/')
    log_result(proof_id, stage, design_a, design_b, width, vtype, 'sby v0.72', solver_label, res, dt, cex, scope, notes)
    return res


def build_r16_obs_wrapper():
    src = (RTL / 'r16_booth_yosys.v').read_text(encoding='utf-8')
    # Expose internal signals on a dedicated observability module inside formal_equiv/rtl/
    obs = src.replace(
        'output wire signed [31:0] product\n);',
        """output wire signed [31:0] product,
    output wire signed [19:0] obs_pp0, obs_pp1, obs_pp2, obs_pp3, obs_pp4,
    output wire [31:0] obs_r0, obs_r1, obs_r2, obs_r3, obs_r4,
    output wire [31:0] obs_s0, obs_c0, obs_s1, obs_c1, obs_s2, obs_c2
);"""
    ).replace(
        'assign product = s2 + c2;',
        """assign product = s2 + c2;
    assign obs_pp0 = pp0_val; assign obs_pp1 = pp1_w; assign obs_pp2 = pp2_w;
    assign obs_pp3 = pp3_w;   assign obs_pp4 = pp4_w;
    assign obs_r0 = r0; assign obs_r1 = r1; assign obs_r2 = r2; assign obs_r3 = r3; assign obs_r4 = r4;
    assign obs_s0 = s0; assign obs_c0 = c0; assign obs_s1 = s1; assign obs_c1 = c1;
    assign obs_s2 = s2; assign obs_c2 = c2;"""
    ).replace(
        'R16_Booth_16x16 u_dut (.a(a), .b(b), .product(product));',
        'assign product = 32\'d0;'
    )
    out = RTL / 'r16_booth_obs.v'
    out.write_text(obs, encoding='utf-8')
    return out


def build_bw_obs_wrapper():
    src = (ROOT / 'COMPARATIVE_MULTIPLIERS/EXACT/ACC_MULT/rtl/top.v').read_text(encoding='utf-8')
    obs = src.replace(
        'output wire [31:0] product\n);',
        """output wire [31:0] product,
    output wire [511:0] obs_rows_flat,
    output wire [31:0] obs_bias
);"""
    ).replace(
        'assign product = l6_s0 + l6_c0;',
        """assign product = l6_s0 + l6_c0;
    assign obs_bias = bias;
    genvar k;
    generate
        for (k = 0; k < 16; k = k + 1) begin : g_obs
            assign obs_rows_flat[32*k +: 32] = rows[k];
        end
    endgenerate"""
    ).replace(
        'BaughWooley_16x16 u_dut (.a(a), .b(b), .product(product));',
        'assign product = 32\'d0;'
    )
    out = RTL / 'bw_obs.v'
    out.write_text(obs, encoding='utf-8')
    return out


def run_hier_f4b():
    print('\n=== F4b HIERARCHICAL DEDUCTIVE PROOFS (Observability Wrappers) ===', flush=True)
    d = PROOFS / 'F4_exact_multiplier'
    r16_obs = build_r16_obs_wrapper()
    bw_obs = build_bw_obs_wrapper()

    # 1) R16_BOOTH digit identity + 3-level CSA + CPA sum
    p1 = d / 'F4b_Hier_R16_Booth_Tree_obs.sby'
    p1_v = d / 'F4b_Hier_R16_Booth_Tree_obs_prop.v'
    p1_v.write_text("""module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire signed [31:0] product;
    wire signed [19:0] pp0, pp1, pp2, pp3, pp4;
    wire [31:0] r0, r1, r2, r3, r4, s0, c0, s1, c1, s2, c2;
    R16_Booth_16x16 dut (
        .a(a), .b(b), .product(product),
        .obs_pp0(pp0), .obs_pp1(pp1), .obs_pp2(pp2), .obs_pp3(pp3), .obs_pp4(pp4),
        .obs_r0(r0), .obs_r1(r1), .obs_r2(r2), .obs_r3(r3), .obs_r4(r4),
        .obs_s0(s0), .obs_c0(c0), .obs_s1(s1), .obs_c1(c1), .obs_s2(s2), .obs_c2(c2)
    );
    wire [4:0] w0 = {b[3:0], 1'b0};
    wire signed [4:0] d0 = -8*w0[4] + 4*w0[3] + 2*w0[2] + w0[1] + w0[0];
    wire signed [3:0] d1 = -4*b[6]  + 2*b[5]  + b[4]    + b[3];
    wire signed [3:0] d2 = -4*b[9]  + 2*b[8]  + b[7]    + b[6];
    wire signed [3:0] d3 = -4*b[12] + 2*b[11] + b[10]   + b[9];
    wire signed [3:0] d4 = -4*b[15] + 2*b[14] + b[13]   + b[12];
    wire signed [15:0] b_rec = d0 + (d1 <<< 4) + (d2 <<< 7) + (d3 <<< 10) + (d4 <<< 13);
    always @* begin
        assert(b_rec == b);
        assert((s0 + c0) == (r0 + r1 + r2));
        assert((s1 + c1) == (s0 + c0 + r3));
        assert((s2 + c2) == (s1 + c1 + r4));
        assert(product   == (r0 + r1 + r2 + r3 + r4));
    end
endmodule
""", encoding='utf-8')
    p1.write_text(f"""[options]
mode bmc
depth 1
timeout 60

[engines]
smtbmc bitwuzla

[script]
read_verilog -sv "{r16_obs.as_posix()}"
read_verilog -formal -sv {p1_v.name}
prep -top prop_harness

[files]
{p1_v.as_posix()}
""", encoding='utf-8')
    run_sby('F4b_Hier_R16_Booth_Tree_obs', 'F4b', 'Booth digits + 3-lvl CSA', 'R16_BOOTH [13]', '16x16',
            'Equivalence (hier.)', p1, 'bitwuzla', 65, 'All 2^32 pairs: digit rec. == b & CSA+CPA == sum(r0..r4)',
            'Explicit observability wrapper (no dot refs)')

    # 2) R16_BOOTH PPG rows == d_i * signed(a)
    p2 = d / 'F4b_Hier_R16_PPG_Rows_obs.sby'
    p2_v = d / 'F4b_Hier_R16_PPG_Rows_obs_prop.v'
    p2_v.write_text("""module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire signed [31:0] product;
    wire signed [19:0] pp0, pp1, pp2, pp3, pp4;
    wire [31:0] r0, r1, r2, r3, r4, s0, c0, s1, c1, s2, c2;
    R16_Booth_16x16 dut (
        .a(a), .b(b), .product(product),
        .obs_pp0(pp0), .obs_pp1(pp1), .obs_pp2(pp2), .obs_pp3(pp3), .obs_pp4(pp4),
        .obs_r0(r0), .obs_r1(r1), .obs_r2(r2), .obs_r3(r3), .obs_r4(r4),
        .obs_s0(s0), .obs_c0(c0), .obs_s1(s1), .obs_c1(c1), .obs_s2(s2), .obs_c2(c2)
    );
    wire [4:0] w0 = {b[3:0], 1'b0};
    wire signed [5:0] d0 = -8*w0[4] + 4*w0[3] + 2*w0[2] + w0[1] + w0[0];
    wire signed [4:0] d1 = -4*b[6]  + 2*b[5]  + b[4]    + b[3];
    wire signed [4:0] d2 = -4*b[9]  + 2*b[8]  + b[7]    + b[6];
    wire signed [4:0] d3 = -4*b[12] + 2*b[11] + b[10]   + b[9];
    wire signed [4:0] d4 = -4*b[15] + 2*b[14] + b[13]   + b[12];
    wire signed [19:0] ae = {{4{a[15]}}, a};
    always @* begin
        assert(pp0 == (ae * d0));
        assert(pp1 == (ae * d1));
        assert(pp2 == (ae * d2));
        assert(pp3 == (ae * d3));
        assert(pp4 == (ae * d4));
    end
endmodule
""", encoding='utf-8')
    p2.write_text(f"""[options]
mode bmc
depth 1
timeout 60

[engines]
smtbmc bitwuzla

[script]
read_verilog -sv "{r16_obs.as_posix()}"
read_verilog -formal -sv {p2_v.name}
prep -top prop_harness

[files]
{p2_v.as_posix()}
""", encoding='utf-8')
    run_sby('F4b_Hier_R16_PPG_Rows_obs', 'F4b', 'd_i * signed(a)', 'R16_BOOTH PP0..4', '16x16',
            'Equivalence (hier.)', p2, 'bitwuzla', 65, 'All 2^32 pairs: each PP row == d_i * a',
            'With Booth_Tree => deductive proof R16_BOOTH == a*b')

    # 3) Baugh-Wooley CSA tree preserves sum of 16 rows + bias
    p3 = d / 'F4b_Hier_BW_CSA_Tree_obs.sby'
    p3_v = d / 'F4b_Hier_BW_CSA_Tree_obs_prop.v'
    p3_v.write_text("""module prop_harness (input [15:0] a, input [15:0] b);
    wire [31:0] product, bias;
    wire [511:0] rf;
    BaughWooley_16x16 dut (.a(a), .b(b), .product(product), .obs_rows_flat(rf), .obs_bias(bias));
    wire [31:0] rsum = rf[31:0]+rf[63:32]+rf[95:64]+rf[127:96]+rf[159:128]+rf[191:160]+rf[223:192]+rf[255:224]
                     + rf[287:256]+rf[319:288]+rf[351:320]+rf[383:352]+rf[415:384]+rf[447:416]+rf[479:448]+rf[511:480]+bias;
    always @* assert(product == rsum);
endmodule
""", encoding='utf-8')
    p3.write_text(f"""[options]
mode bmc
depth 1
timeout 60

[engines]
smtbmc bitwuzla

[script]
read_verilog -sv "{bw_obs.as_posix()}"
read_verilog -formal -sv {p3_v.name}
prep -top prop_harness

[files]
{p3_v.as_posix()}
""", encoding='utf-8')
    run_sby('F4b_Hier_BW_CSA_Tree_obs', 'F4b', 'sum(rows[0..15])+bias', 'ACC_MULT [27] CSA', '16x16',
            'Equivalence (hier.)', p3, 'bitwuzla', 65, 'All 2^32 pairs: 6-level CSA+CPA == row sum+bias',
            'Explicit observability wrapper (no dot refs)')

    # 4) Baugh-Wooley inverted-MSB matrix + 0x80010000 == signed row products
    p4 = d / 'F4b_Hier_BW_Matrix_obs.sby'
    p4_v = d / 'F4b_Hier_BW_Matrix_obs_prop.v'
    p4_v.write_text("""module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product, bias;
    wire [511:0] rf;
    BaughWooley_16x16 dut (.a(a), .b(b), .product(product), .obs_rows_flat(rf), .obs_bias(bias));
    wire [31:0] bw_sum = rf[31:0]+rf[63:32]+rf[95:64]+rf[127:96]+rf[159:128]+rf[191:160]+rf[223:192]+rf[255:224]
                       + rf[287:256]+rf[319:288]+rf[351:320]+rf[383:352]+rf[415:384]+rf[447:416]+rf[479:448]+rf[511:480]+bias;
    wire [31:0] er [0:15];
    genvar i;
    generate
        for (i = 0; i < 15; i = i + 1) begin : ge
            wire signed [16:0] t = b[i] ? {a[15], a} : 17'sd0;
            assign er[i] = ({{15{t[16]}}, t}) << i;
        end
    endgenerate
    wire signed [16:0] t15 = b[15] ? (-$signed({a[15], a})) : 17'sd0;
    assign er[15] = ({{15{t15[16]}}, t15}) << 15;
    wire [31:0] sg_sum = er[0]+er[1]+er[2]+er[3]+er[4]+er[5]+er[6]+er[7]+er[8]+er[9]+er[10]+er[11]+er[12]+er[13]+er[14]+er[15];
    always @* assert(bw_sum == sg_sum);
endmodule
""", encoding='utf-8')
    p4.write_text(f"""[options]
mode bmc
depth 1
timeout 60

[engines]
smtbmc bitwuzla

[script]
read_verilog -sv "{bw_obs.as_posix()}"
read_verilog -formal -sv {p4_v.name}
prep -top prop_harness

[files]
{p4_v.as_posix()}
""", encoding='utf-8')
    run_sby('F4b_Hier_BW_Matrix_obs', 'F4b', 'Signed row sum', 'ACC_MULT [27] Matrix', '16x16',
            'Equivalence (hier.)', p4, 'bitwuzla', 65, 'All 2^32 pairs: BW matrix+0x80010000 == signed rows',
            'With CSA_Tree => deductive proof ACC_MULT == a*b')


def run_f49_defer():
    print('\n=== F5 STRUCTURAL CHECK: 32x32 F=49 with read_verilog -defer ===', flush=True)
    d = PROOFS / 'F5_approx_properties'
    v32_f30 = sorted((ROOT / 'v1_baseline/RTL/ABM_32x32_F30').glob('*.v'))
    ys = d / 'F5_STRUCT_32b_F49_defer.ys'
    r_abs = ' '.join(f'"{p.as_posix()}"' for p in v32_f30)
    ys.write_text(f"""read_verilog -sv -defer {r_abs} "{CELLS_SIM.as_posix()}"
chparam -set approximate_bit 49 Approxi_Multi
hierarchy -check -top top
flatten
proc; opt_clean
check -assert -noinit
""", encoding='utf-8')
    log_p = LOGS / 'F5_STRUCT_32b_F49_defer.log'
    rc, dt, out, to = run_cmd_tree_kill([str(OSS_ROOT / 'bin' / 'yosys.exe'), '-s', ys.name], d, 60, log_p)
    res = 'TIMEOUT' if to else ('PASS' if (rc == 0 and 'Found and reported 0 problems' in out) else 'FAIL')
    log_result('F5_STRUCT_32b_F49_defer', 'F5', 'yosys check -assert (-defer)', 'ABM_32x32 (F=49)', '32x32',
               'Structural Check', 'yosys 0.72+120', 'yosys check', res, dt, 'NONE',
               'read_verilog -defer; chparam approximate_bit=49', 'Checks undriven/multi-driven/loop problems cleanly')


def eval_zero_a_witnesses():
    print('\n=== EVALUATING EXACT NONZERO OUTPUTS FOR ALL 6 F5_ZERO_A COUNTEREXAMPLES (Yosys eval) ===', flush=True)
    cases = [
        ('V1_F14',      sorted((ROOT / 'v1_baseline/RTL/ABM_16x16_F14').glob('*.v')),                             16),
        ('V1_F18',      sorted((ROOT / 'v1_baseline/RTL/ABM_16x16_F18').glob('*.v')),                             16),
        ('V1_F20',      sorted((ROOT / 'v1_baseline/RTL/ABM_16x16_F20').glob('*.v')),                             16),
        ('V2C_16_18',   sorted((ROOT / 'v2/combined_architecture/V2C_16x16_Fr8_16_Fp_18_C8/rtl').glob('*.v')),    16),
        ('V2C_18_20',   sorted((ROOT / 'v2/combined_architecture/V2C_16x16_Fr8_18_Fp_20_C8/rtl').glob('*.v')),    16),
        ('V2C_32_48_50',sorted((ROOT / 'v2/scalability_32x32/V2C_32x32_Fr8_48_Fp_50_C8/rtl').glob('*.v')),        32),
    ]
    rows = []
    for nm, files, w in cases:
        tb = CEX / f'F5_ZERO_A_{nm}_trace_tb.v'
        t = tb.read_text(encoding='utf-8')
        ma = re.search(rf"PI_a = {w}'b([01]+);", t)
        mb = re.search(rf"PI_b = {w}'b([01]+);", t)
        if not ma or not mb:
            print(f'  [{nm}] missing PI_a/PI_b in {tb.name}'); continue
        b_bin = mb.group(1)
        b_int = int(b_bin, 2)
        b_signed = b_int - (1 << w) if b_int >= (1 << (w - 1)) else b_int
        ys = LOGS / f'eval_zero_a_{nm}.ys'
        r_abs = ' '.join(f'"{p.as_posix()}"' for p in files)
        ys.write_text(f"""read_verilog -sv {r_abs} "{CELLS_SIM.as_posix()}"
hierarchy -check -top top
flatten
proc; opt_expr; opt_clean
eval -set a {w}'b{'0'*w} -set b {w}'b{b_bin} -show product
""", encoding='utf-8')
        rc, dt, out, _ = run_cmd_tree_kill([str(OSS_ROOT / 'bin' / 'yosys.exe'), '-s', str(ys)], LOGS, 60, LOGS / f'eval_zero_a_{nm}.log')
        mp = re.search(rf"\\product\s*=\s*{2*w}'([01]+)", out)
        p_bin = mp.group(1) if mp else None
        if p_bin:
            pv = int(p_bin, 2)
            ps = pv - (1 << (2 * w)) if pv >= (1 << (2 * w - 1)) else pv
            print(f'  [{nm:14s}] a=0, b={b_signed:12d} (0x{b_int:0{w//4}x}) -> product={ps:+d} (0x{pv:0{w//2}x})', flush=True)
            rows.append({'design': nm, 'width': f'{w}x{w}', 'a': 0, 'b_signed': b_signed, 'b_hex': f'0x{b_int:0{w//4}x}', 'product_signed': ps, 'product_hex': f'0x{pv:0{w//2}x}'})
        else:
            print(f'  [{nm:14s}] eval parse miss; check {LOGS}/eval_zero_a_{nm}.log', flush=True)
    if rows:
        out_csv = FE / 'results' / 'zero_a_counterexamples.csv'
        with out_csv.open('w', newline='', encoding='utf-8') as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            wr.writeheader(); wr.writerows(rows)
        print(f'Wrote {out_csv}', flush=True)


if __name__ == '__main__':
    run_hier_f4b()
    run_f49_defer()
    eval_zero_a_witnesses()
    print(f'\nCOMPLETE. Total rows in {CSV_PATH}: {len(RESULTS)}', flush=True)
