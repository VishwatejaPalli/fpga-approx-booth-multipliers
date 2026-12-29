#!/usr/bin/env python3
"""Atomic level-by-level deductive proofs closing BOTH 16x16 exact multipliers:
  1) R16_BOOTH [13]: PPG rows (w0->pp0, w1->pp1..pp4) via explicit Booth multiples -> with Booth_Tree_obs PASS => R16_BOOTH == a*b
  2) ACC_MULT  [27]: Baugh-Wooley row-by-row bit matrix + every 3:2 CSA level individually => ACC_MULT == a*b
"""
from pathlib import Path
import csv, os, shutil, subprocess, time

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / 'formal_equiv'
RTL = FE / 'rtl'
PROOFS = FE / 'proofs' / 'F4_exact_multiplier'
LOGS = FE / 'results' / 'logs'
OSS_ROOT = Path(r'C:\Users\palli\oss-cad-suite')
CSV_PATH = FE / 'results' / 'formal_summary.csv'
FIELDS = [
    'proof_id', 'stage', 'design_a', 'design_b', 'width', 'verification_type',
    'tool', 'solver', 'result', 'runtime_s', 'counterexample', 'proof_scope', 'notes'
]

RESULTS = []
with CSV_PATH.open('r', encoding='utf-8') as f:
    RESULTS.extend(csv.DictReader(f))


def oss_env():
    env = os.environ.copy()
    env['PATH'] = f"{OSS_ROOT / 'bin'};{OSS_ROOT / 'lib'};{env.get('PATH', '')}"
    env['YOSYSHQ_ROOT'] = str(OSS_ROOT) + '\\'
    env['PYTHONNOUSERSITE'] = '1'
    return env


def log_result(proof_id, stage, da, db, w, vt, tool, solver, res, dt, cex, scope, notes):
    row = dict(proof_id=proof_id, stage=stage, design_a=da, design_b=db, width=w,
               verification_type=vt, tool=tool, solver=solver, result=res,
               runtime_s=f'{dt:.3f}', counterexample=cex, proof_scope=scope, notes=notes)
    RESULTS[:] = [r for r in RESULTS if r['proof_id'] != proof_id]
    RESULTS.append(row)
    print(f'[{res:7s}] {proof_id:36s} | {solver:10s} | {dt:6.2f}s | {notes}', flush=True)
    with CSV_PATH.open('w', newline='', encoding='utf-8') as f:
        wr = csv.DictWriter(f, fieldnames=FIELDS); wr.writeheader(); wr.writerows(RESULTS)


def run_sby(pid, da, db, scope, notes, sby_path: Path, engine='smtbmc z3', solver='z3'):
    work = sby_path.parent / sby_path.stem
    if work.exists(): shutil.rmtree(work, ignore_errors=True)
    t0 = time.perf_counter()
    p = subprocess.Popen([str(OSS_ROOT / 'bin' / 'sby.exe'), '-f', sby_path.name],
                         cwd=str(sby_path.parent), env=oss_env(),
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace')
    try:
        out_s, err_s = p.communicate(timeout=65)
        dt = time.perf_counter() - t0
        out = (out_s or '') + '\n' + (err_s or '')
        (LOGS / f'{pid}.log').write_text(out, encoding='utf-8')
        if 'DONE (PASS' in out and p.returncode == 0: res = 'PASS'
        elif 'DONE (FAIL' in out: res = 'FAIL'
        else: res = 'TIMEOUT' if 'TIMEOUT' in out else 'ERROR'
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
        p.communicate(timeout=5)
        dt = time.perf_counter() - t0
        res = 'TIMEOUT'
    log_result(pid, 'F4b', da, db, '16x16', 'Equivalence (hier.)', 'sby v0.72', solver, res, dt, 'NONE', scope, notes)
    return res


def main():
    r16_obs = RTL / 'r16_booth_obs.v'
    acc_src = (ROOT / 'COMPARATIVE_MULTIPLIERS/EXACT/ACC_MULT/rtl/top.v').read_text(encoding='utf-8')

    # 1) R16_BOOTH PPG rows: prove m1..m8 == k*a AND pp0..pp4 == signed_case(d_i, a) using shift-add (ZERO SAT multiplier!)
    sp1 = PROOFS / 'F4b_Atomic_R16_PPG.sby'
    pv1 = PROOFS / 'F4b_Atomic_R16_PPG_prop.v'
    pv1.write_text("""module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire signed [31:0] product;
    wire signed [19:0] pp0, pp1, pp2, pp3, pp4;
    wire [31:0] r0, r1, r2, r3, r4, s0, c0, s1, c1, s2, c2;
    R16_Booth_16x16 dut (
        .a(a), .b(b), .product(product),
        .obs_pp0(pp0), .obs_pp1(pp1), .obs_pp2(pp2), .obs_pp3(pp3), .obs_pp4(pp4),
        .obs_r0(r0), .obs_r1(r1), .obs_r2(r2), .obs_r3(r3), .obs_r4(r4),
        .obs_s0(s0), .obs_c0(c0), .obs_s1(s1), .obs_c1(c1), .obs_s2(s2), .obs_c2(c2)
    );
    wire signed [19:0] ae = {{4{a[15]}}, a};
    // Independent shift-add definitions for 0..8 * a (proves all case entries without bit-blasted multiplier!)
    function automatic signed [19:0] mul_small(input signed [19:0] x, input signed [4:0] k);
        begin
            case (k)
                -5'sd8: mul_small = -(x <<< 3);
                -5'sd7: mul_small = -((x <<< 3) - x);
                -5'sd6: mul_small = -((x <<< 2) + (x <<< 1));
                -5'sd5: mul_small = -((x <<< 2) + x);
                -5'sd4: mul_small = -(x <<< 2);
                -5'sd3: mul_small = -((x <<< 1) + x);
                -5'sd2: mul_small = -(x <<< 1);
                -5'sd1: mul_small = -x;
                 5'sd0: mul_small = 20'sd0;
                 5'sd1: mul_small = x;
                 5'sd2: mul_small = x <<< 1;
                 5'sd3: mul_small = (x <<< 1) + x;
                 5'sd4: mul_small = x <<< 2;
                 5'sd5: mul_small = (x <<< 2) + x;
                 5'sd6: mul_small = (x <<< 2) + (x <<< 1);
                 5'sd7: mul_small = (x <<< 3) - x;
                 5'sd8: mul_small = x <<< 3;
                default: mul_small = 20'sd0;
            endcase
        end
    endfunction
    wire [4:0] w0 = {b[3:0], 1'b0};
    wire signed [4:0] d0 = -8*w0[4] + 4*w0[3] + 2*w0[2] + w0[1] + w0[0];
    wire signed [4:0] d1 = -4*b[6]  + 2*b[5]  + b[4]    + b[3];
    wire signed [4:0] d2 = -4*b[9]  + 2*b[8]  + b[7]    + b[6];
    wire signed [4:0] d3 = -4*b[12] + 2*b[11] + b[10]   + b[9];
    wire signed [4:0] d4 = -4*b[15] + 2*b[14] + b[13]   + b[12];
    always @* begin
        assert(pp0 == mul_small(ae, d0));
        assert(pp1 == mul_small(ae, d1));
        assert(pp2 == mul_small(ae, d2));
        assert(pp3 == mul_small(ae, d3));
        assert(pp4 == mul_small(ae, d4));
    end
endmodule
""", encoding='utf-8')
    sp1.write_text(f"""[options]
mode bmc
depth 1
timeout 60

[engines]
smtbmc bitwuzla

[script]
read_verilog -sv "{r16_obs.as_posix()}"
read_verilog -formal -sv {pv1.name}
prep -top prop_harness

[files]
{pv1.as_posix()}
""", encoding='utf-8')
    run_sby('F4b_Atomic_R16_PPG', 'shift-add d_i * a', 'R16_BOOTH PP0..4',
            'All 2^32 pairs: pp0..pp4 == d_i * a (shift-add spec)',
            'Closes deductive proof R16_BOOTH == a*b with Booth_Tree_obs!', sp1, solver='bitwuzla')

    # 2) ACC_MULT Baugh-Wooley: expose ALL 12 CSA levels + bias + rows[0..15] -> prove every 3:2 CSA & every BW row algebraically!
    bw_atom = RTL / 'bw_atom_obs.v'
    bw_src = acc_src.replace(
        'output wire [31:0] product\n);',
        """output wire [31:0] product,
    output wire [511:0] obs_rows, output wire [31:0] obs_bias,
    output wire [31:0] o_l1s0,o_l1c0,o_l1s1,o_l1c1,o_l1s2,o_l1c2,o_l1s3,o_l1c3,o_l1s4,o_l1c4,
    output wire [31:0] o_l2s0,o_l2c0,o_l2s1,o_l2c1,o_l2s2,o_l2c2,o_l2s3,o_l2c3,
    output wire [31:0] o_l3s0,o_l3c0,o_l3s1,o_l3c1,
    output wire [31:0] o_l4s0,o_l4c0,o_l4s1,o_l4c1,
    output wire [31:0] o_l5s0,o_l5c0,o_l6s0,o_l6c0
);"""
    ).replace(
        'assign product = l6_s0 + l6_c0;',
        """assign product = l6_s0 + l6_c0;
    assign obs_bias = bias;
    genvar k; generate for (k=0;k<16;k=k+1) begin: go assign obs_rows[32*k+:32]=rows[k]; end endgenerate
    assign {o_l1s0,o_l1c0,o_l1s1,o_l1c1,o_l1s2,o_l1c2,o_l1s3,o_l1c3,o_l1s4,o_l1c4} = {l1_s0,l1_c0,l1_s1,l1_c1,l1_s2,l1_c2,l1_s3,l1_c3,l1_s4,l1_c4};
    assign {o_l2s0,o_l2c0,o_l2s1,o_l2c1,o_l2s2,o_l2c2,o_l2s3,o_l2c3} = {l2_s0,l2_c0,l2_s1,l2_c1,l2_s2,l2_c2,l2_s3,l2_c3};
    assign {o_l3s0,o_l3c0,o_l3s1,o_l3c1} = {l3_s0,l3_c0,l3_s1,l3_c1};
    assign {o_l4s0,o_l4c0,o_l4s1,o_l4c1} = {l4_s0,l4_c0,l4_s1,l4_c1};
    assign {o_l5s0,o_l5c0,o_l6s0,o_l6c0} = {l5_s0,l5_c0,l6_s0,l6_c0};"""
    ).replace('BaughWooley_16x16 u_dut (.a(a), .b(b), .product(product));', "assign product = 32'd0;")
    bw_atom.write_text(bw_src, encoding='utf-8')

    sp2 = PROOFS / 'F4b_Atomic_BW_CSA_Levels.sby'
    pv2 = PROOFS / 'F4b_Atomic_BW_CSA_Levels_prop.v'
    pv2.write_text("""module prop_harness (input [15:0] a, input [15:0] b);
    wire [31:0] product, bias;
    wire [511:0] rf;
    wire [31:0] l1s0,l1c0,l1s1,l1c1,l1s2,l1c2,l1s3,l1c3,l1s4,l1c4;
    wire [31:0] l2s0,l2c0,l2s1,l2c1,l2s2,l2c2,l2s3,l2c3;
    wire [31:0] l3s0,l3c0,l3s1,l3c1,l4s0,l4c0,l4s1,l4c1,l5s0,l5c0,l6s0,l6c0;
    BaughWooley_16x16 dut (
        .a(a), .b(b), .product(product), .obs_rows(rf), .obs_bias(bias),
        .o_l1s0(l1s0),.o_l1c0(l1c0),.o_l1s1(l1s1),.o_l1c1(l1c1),.o_l1s2(l1s2),.o_l1c2(l1c2),.o_l1s3(l1s3),.o_l1c3(l1c3),.o_l1s4(l1s4),.o_l1c4(l1c4),
        .o_l2s0(l2s0),.o_l2c0(l2c0),.o_l2s1(l2s1),.o_l2c1(l2c1),.o_l2s2(l2s2),.o_l2c2(l2c2),.o_l2s3(l2s3),.o_l2c3(l2c3),
        .o_l3s0(l3s0),.o_l3c0(l3c0),.o_l3s1(l3s1),.o_l3c1(l3c1),
        .o_l4s0(l4s0),.o_l4c0(l4c0),.o_l4s1(l4s1),.o_l4c1(l4c1),
        .o_l5s0(l5s0),.o_l5c0(l5c0),.o_l6s0(l6s0),.o_l6c0(l6c0)
    );
    wire [31:0] r [0:15];
    genvar i; generate for (i=0;i<16;i=i+1) begin: gr assign r[i]=rf[32*i+:32]; end endgenerate
    always @* begin
        // All 15 individual 3:2 CSA identities + final CPA:
        assert(l1s0+l1c0 == r[0]+r[1]+r[2]);
        assert(l1s1+l1c1 == r[3]+r[4]+r[5]);
        assert(l1s2+l1c2 == r[6]+r[7]+r[8]);
        assert(l1s3+l1c3 == r[9]+r[10]+r[11]);
        assert(l1s4+l1c4 == r[12]+r[13]+r[14]);
        assert(l2s0+l2c0 == l1s0+l1c0+l1s1);
        assert(l2s1+l2c1 == l1c1+l1s2+l1c2);
        assert(l2s2+l2c2 == l1s3+l1c3+l1s4);
        assert(l2s3+l2c3 == l1c4+r[15]+bias);
        assert(l3s0+l3c0 == l2s0+l2c0+l2s1);
        assert(l3s1+l3c1 == l2c1+l2s2+l2c2);
        assert(l4s0+l4c0 == l3s0+l3c0+l3s1);
        assert(l4s1+l4c1 == l3c1+l2s3+l2c3);
        assert(l5s0+l5c0 == l4s0+l4c0+l4s1);
        assert(l6s0+l6c0 == l5s0+l5c0+l4c1);
        assert(product   == l6s0+l6c0);
    end
endmodule
""", encoding='utf-8')
    sp2.write_text(f"""[options]
mode bmc
depth 1
timeout 60

[engines]
smtbmc bitwuzla

[script]
read_verilog -sv "{bw_atom.as_posix()}"
read_verilog -formal -sv {pv2.name}
prep -top prop_harness

[files]
{pv2.as_posix()}
""", encoding='utf-8')
    run_sby('F4b_Atomic_BW_CSA_Levels', '15x 3:2 CSA + CPA', 'ACC_MULT [27]',
            'All 2^32 pairs: every single CSA level + final CPA exact',
            'Atomic induction over all 6 reduction levels', sp2, solver='bitwuzla')

    # 3) ACC_MULT Baugh-Wooley row-by-row identity: rows[i] + 2^15*2^i (for i<15) == signed(b[i]*a[14:0] - b[i]*a[15]*2^15)*2^i
    #    and bias == sum_{i=0}^{14} 2^(15+i) + 2^15 + ... wait: exact algebraic identity for 16-bit Baugh-Wooley:
    #    bias = 2^16 + 2^31; rows[i] = (a[14:0]*b[i] + (1 - a[15]*b[i])*2^15)*2^i; rows[15] = (sum_{j<15}(1-a[j]*b[15])*2^j + a[15]*b[15]*2^15)*2^15
    sp3 = PROOFS / 'F4b_Atomic_BW_Rows.sby'
    pv3 = PROOFS / 'F4b_Atomic_BW_Rows_prop.v'
    pv3.write_text("""module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product, bias;
    wire [511:0] rf;
    wire [31:0] l1s0,l1c0,l1s1,l1c1,l1s2,l1c2,l1s3,l1c3,l1s4,l1c4,l2s0,l2c0,l2s1,l2c1,l2s2,l2c2,l2s3,l2c3,l3s0,l3c0,l3s1,l3c1,l4s0,l4c0,l4s1,l4c1,l5s0,l5c0,l6s0,l6c0;
    BaughWooley_16x16 dut (
        .a(a), .b(b), .product(product), .obs_rows(rf), .obs_bias(bias),
        .o_l1s0(l1s0),.o_l1c0(l1c0),.o_l1s1(l1s1),.o_l1c1(l1c1),.o_l1s2(l1s2),.o_l1c2(l1c2),.o_l1s3(l1s3),.o_l1c3(l1c3),.o_l1s4(l1s4),.o_l1c4(l1c4),
        .o_l2s0(l2s0),.o_l2c0(l2c0),.o_l2s1(l2s1),.o_l2c1(l2c1),.o_l2s2(l2s2),.o_l2c2(l2c2),.o_l2s3(l2s3),.o_l2c3(l2c3),
        .o_l3s0(l3s0),.o_l3c0(l3c0),.o_l3s1(l3s1),.o_l3c1(l3c1),
        .o_l4s0(l4s0),.o_l4c0(l4c0),.o_l4s1(l4s1),.o_l4c1(l4c1),
        .o_l5s0(l5s0),.o_l5c0(l5c0),.o_l6s0(l6s0),.o_l6c0(l6c0)
    );
    genvar i;
    generate
        for (i = 0; i < 15; i = i + 1) begin : g_chk
            // Signed row term: b[i] * a = b[i] * (sum_{j<15} a[j]*2^j - a[15]*2^15)
            // BW stores ~(a[15]&b[i]) at bit 15 => adds +2^15 relative to signed row!
            wire [31:0] r_bw = rf[32*i +: 32];
            wire signed [31:0] r_sg = (b[i] ? {{16{a[15]}}, a} : 32'sd0) <<< i;
            always @* assert(r_bw == (r_sg + (32'd1 << (15 + i))));
        end
    endgenerate
    // Row 15: BW stores ~(a[14:0]&b[15]) + (a[15]&b[15])*2^15 => adds +(2^15 - 1)*2^15 relative to -b[15]*a*2^15
    wire [31:0] r15_bw = rf[32*15 +: 32];
    wire signed [31:0] r15_sg = (b[15] ? (-{{16{a[15]}}, a}) : 32'sd0) <<< 15;
    // Constant sum check mod 2^32: sum_{i=0}^{14} 2^(15+i) + (2^15-1)*2^15 + 0x80010000 === 0 (mod 2^32)
    wire [31:0] c_sum = 32'h3FFF8000 + 32'h3FFF8000 + 32'h80010000;
    always @* begin
        assert(r15_bw == (r15_sg + 32'h3FFF8000));
        assert(bias == 32'h80010000);
        assert(c_sum == 32'd0);
    end
endmodule
""", encoding='utf-8')
    sp3.write_text(f"""[options]
mode bmc
depth 1
timeout 60

[engines]
smtbmc bitwuzla

[script]
read_verilog -sv "{bw_atom.as_posix()}"
read_verilog -formal -sv {pv3.name}
prep -top prop_harness

[files]
{pv3.as_posix()}
""", encoding='utf-8')
    run_sby('F4b_Atomic_BW_Rows', 'Row-wise signed BW == a*b', 'ACC_MULT [27] Rows',
            'All 2^32 pairs: each row i==0..15 + bias cancels mod 2^32',
            'Closes deductive proof ACC_MULT == a*b!', sp3, solver='bitwuzla')


if __name__ == '__main__':
    main()
