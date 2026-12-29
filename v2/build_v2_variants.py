#!/usr/bin/env python3
"""Generate clean, isolated V2 RTL variants under v2/{accuracy,speed,power}_optimization/."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2] if Path(__file__).resolve().parent.name == 'SCRIPTS' else Path(__file__).resolve().parents[1]
V1_16 = ROOT / 'v1_raw_projects' / 'ABM_16x16_F14' / 'rtl'


def copy_base_16(dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    for fn in ('Acc_Radix8_16.v', 'Approxi_Mult_16.v', 'Carry_Chains_1_16.v', 'Carry_Chains_2_16.v', 'Triple_A_Generation_16.v', 'top.v'):
        (dst / fn).write_text((V1_16 / fn).read_text(encoding='utf-8'), encoding='utf-8')


def make_decoupled_16(dst: Path, f_r8: int, f_s1: int, f_s2: int):
    """Modify Approxi_Mult_16.v to expose separate F_R8, F_S1, F_S2 parameters."""
    copy_base_16(dst)
    src = (dst / 'Approxi_Mult_16.v').read_text(encoding='utf-8')
    src = src.replace(
        'module Approxi_Multi #(parameter approximate_bit=5\'d15)(',
        f'module Approxi_Multi #(parameter F_R8={f_r8}, parameter F_S1={f_s1}, parameter F_S2={f_s2})('
    )
    # Replace approximate_bit ONLY within each respective section!
    # Section 1: PP1..PP4 PPG (before "Step 1")
    i_s1 = src.index('/////////////*********** Step 1')
    i_s2 = src.index('/////////////*********** Step 2')
    part_ppg = src[:i_s1].replace('approximate_bit', 'F_R8')
    part_s1 = src[i_s1:i_s2].replace('approximate_bit', 'F_S1')
    part_s2 = src[i_s2:].replace('approximate_bit', 'F_S2')
    (dst / 'Approxi_Mult_16.v').write_text(part_ppg + part_s1 + part_s2, encoding='utf-8')
    top_v = (
        '`timescale 1ns / 1ps\n'
        'module top(\n'
        '    input wire [15:0] a,\n'
        '    input wire [15:0] b,\n'
        '    output wire [31:0] product\n'
        ');\n'
        f'    Approxi_Multi #(.F_R8({f_r8}), .F_S1({f_s1}), .F_S2({f_s2})) ABM (\n'
        '        .a(a), .b(b), .product(product)\n'
        '    );\n'
        'endmodule\n'
    )
    (dst / 'top.v').write_text(top_v, encoding='utf-8')


def make_carry8_16(dst: Path, f_r8: int, f_s1: int, f_s2: int):
    """A2: Native UltraScale CARRY8 primitives for Triple_A, Carry_Chains_1, Carry_Chains_2."""
    make_decoupled_16(dst, f_r8, f_s1, f_s2)
    tri_v = """module Triple_A_Generation (
    input [15:0] a,
    output wire [16:0] tri_a
);
parameter LUT_INIT = 64'h6666666688888888;
wire [16:1] gen, prop;
genvar i;
generate
for (i = 1; i < 16; i = i+1) begin
    LUT6_2 #(.INIT(LUT_INIT)) Tri_A_LUT (
        .I0(a[i-1]), .I1(a[i]), .I2(1'b1), .I3(1'b1), .I4(1'b1), .I5(1'b1),
        .O6(prop[i]), .O5(gen[i])
    );
end
endgenerate
assign gen[16] = 1'b0;
assign prop[16] = 1'b0;

wire [16:1] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[8:1]), .O(sum[8:1]),
    .CI(1'b0), .CI_TOP(1'b0),
    .DI(gen[8:1]), .S(prop[8:1])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[16:9]), .O(sum[16:9]),
    .CI(cout[8]), .CI_TOP(1'b0),
    .DI(gen[16:9]), .S(prop[16:9])
);
assign tri_a[16:0] = {sum[16:1], a[0]};
endmodule
"""
    cc1_v = """module Carry_Chains_1 (
    input [26:4] prop,
    input [26:4] gen,
    input cin,
    output wire [27:4] product
);
wire [27:4] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[11:4]), .O(sum[11:4]),
    .CI(cin), .CI_TOP(1'b0),
    .DI(gen[11:4]), .S(prop[11:4])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[19:12]), .O(sum[19:12]),
    .CI(cout[11]), .CI_TOP(1'b0),
    .DI(gen[19:12]), .S(prop[19:12])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[27:20]), .O(sum[27:20]),
    .CI(cout[19]), .CI_TOP(1'b0),
    .DI({1'b0, gen[26:20]}), .S({1'b0, prop[26:20]})
);
assign product[27:4] = sum[27:4];
endmodule
"""
    cc2_v = """module Carry_Chains_2 (
    input [31:10] prop,
    input [31:10] gen,
    input cin,
    output wire [31:10] product
);
wire [33:10] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[17:10]), .O(sum[17:10]),
    .CI(cin), .CI_TOP(1'b0),
    .DI(gen[17:10]), .S(prop[17:10])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[25:18]), .O(sum[25:18]),
    .CI(cout[17]), .CI_TOP(1'b0),
    .DI(gen[25:18]), .S(prop[25:18])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[33:26]), .O(sum[33:26]),
    .CI(cout[25]), .CI_TOP(1'b0),
    .DI({2'b0, gen[31:26]}), .S({2'b0, prop[31:26]})
);
assign product[31:10] = sum[31:10];
endmodule
"""
    (dst / 'Triple_A_Generation_16.v').write_text(tri_v, encoding='utf-8')
    (dst / 'Carry_Chains_1_16.v').write_text(cc1_v, encoding='utf-8')
    (dst / 'Carry_Chains_2_16.v').write_text(cc2_v, encoding='utf-8')


def make_inferred_16(dst: Path, f_r8: int, f_s1: int, f_s2: int):
    """A3: Clean behavioral inferred carry structures (exact algebraic equivalence to CARRY4/CARRY8)."""
    make_decoupled_16(dst, f_r8, f_s1, f_s2)
    tri_v = """module Triple_A_Generation (
    input [15:0] a,
    output wire [16:0] tri_a
);
    assign tri_a = {a[15], a} + {a, 1'b0};
endmodule
"""
    # Exact algebraic equivalence for carry chain (prop, gen, cin):
    # A[k] = prop[k] | gen[k]; B[k] = (~prop[k]) & gen[k]
    # Check: (p,g)=(0,0)->(0,0) s=c,co=0; (0,1)->(1,1) s=c,co=1; (1,x)->(1,0) s=~c,co=c
    cc1_v = """module Carry_Chains_1 (
    input [26:4] prop,
    input [26:4] gen,
    input cin,
    output wire [27:4] product
);
    wire [22:0] A_op = prop | gen;
    wire [22:0] B_op = (~prop) & gen;
    assign product = {1'b0, A_op} + {1'b0, B_op} + cin;
endmodule
"""
    cc2_v = """module Carry_Chains_2 (
    input [31:10] prop,
    input [31:10] gen,
    input cin,
    output wire [31:10] product
);
    wire [21:0] A_op = prop | gen;
    wire [21:0] B_op = (~prop) & gen;
    wire [22:0] sum_ext = {1'b0, A_op} + {1'b0, B_op} + cin;
    assign product = sum_ext[21:0];
endmodule
"""
    (dst / 'Triple_A_Generation_16.v').write_text(tri_v, encoding='utf-8')
    (dst / 'Carry_Chains_1_16.v').write_text(cc1_v, encoding='utf-8')
    (dst / 'Carry_Chains_2_16.v').write_text(cc2_v, encoding='utf-8')


def make_operand_iso_16(dst: Path, f_r8: int, f_s1: int, f_s2: int, keep_iso: bool):
    """Track D: Booth-digit-aware operand isolation per PP row (matching exact radix-8/16 zero encodings)."""
    make_decoupled_16(dst, f_r8, f_s1, f_s2)
    src = (dst / 'Approxi_Mult_16.v').read_text(encoding='utf-8')
    attr = '(* keep = "true" *) ' if keep_iso else ''
    # Insert row-wise isolation signals right after tri_a generation
    iso_block = (
        f"\n// Track D: Booth-digit-aware operand isolation\n"
        f"{attr}wire nz0 = (b[3:1] != 3'b000) && (b[3:1] != 3'b111);\n"
        f"{attr}wire nz1 = (b[6:3] != 4'b0000) && (b[6:3] != 4'b1111);\n"
        f"{attr}wire nz2 = (b[9:6] != 4'b0000) && (b[9:6] != 4'b1111);\n"
        f"{attr}wire nz3 = (b[12:9] != 4'b0000) && (b[12:9] != 4'b1111);\n"
        f"{attr}wire nz4 = (b[15:12] != 4'b0000) && (b[15:12] != 4'b1111);\n"
    )
    for k in range(5):
        iso_block += (
            f"{attr}wire [18:0] ma{k} = nz{k} ? mult_a : 19'd0;\n"
            f"{attr}wire [16:0] ta{k} = nz{k} ? tri_a  : 17'd0;\n"
        )
    src = src.replace('genvar i;', iso_block + '\ngenvar i;', 1)
    # Route row-isolated ma_k/ta_k into PP0..PP4 ONLY (not sign extension or carry chains)
    i_sign = src.index('// Sign bit extension')
    head = src[:i_sign]
    tail = src[i_sign:]
    # Split head by row banners
    m0 = head.index('App_radix16_inst')
    m1 = head.index('for PP1')
    m2 = head.index('for PP2')
    m3 = head.index('for PP3')
    m4 = head.index('for PP4')
    s0 = head[m0:m1].replace('mult_a[', 'ma0[').replace('tri_a[', 'ta0[')
    s1 = head[m1:m2].replace('mult_a[', 'ma1[').replace('tri_a[', 'ta1[')
    s2 = head[m2:m3].replace('mult_a[', 'ma2[').replace('tri_a[', 'ta2[')
    s3 = head[m3:m4].replace('mult_a[', 'ma3[').replace('tri_a[', 'ta3[')
    s4 = head[m4:].replace('mult_a[', 'ma4[').replace('tri_a[', 'ta4[')
    (dst / 'Approxi_Mult_16.v').write_text(head[:m0] + s0 + s1 + s2 + s3 + s4 + tail, encoding='utf-8')


def make_pipe2_16(dst: Path, f_r8: int, f_s1: int, f_s2: int):
    """Separate 2-stage pipelined architecture (Stage 1: PPG + Step 1, Stage 2: Step 2)."""
    make_carry8_16(dst, f_r8, f_s1, f_s2)
    src = (dst / 'Approxi_Mult_16.v').read_text(encoding='utf-8')
    src = src.replace(
        '    input wire [15:0] a,\n    input wire [15:0] b,\n    \n    output wire [31:0] product',
        '    input wire clk,\n    input wire [15:0] a,\n    input wire [15:0] b,\n    output reg [31:0] product'
    )
    # Insert pipeline registers between Carry_Chains_1 and Step 2!
    marker = '/////////////*********** Step 2 ***********///////////////////////'
    pipe_regs = (
        '\n// Pipeline Stage 1 -> Stage 2 registers\n'
        'reg [27:4] S_r;\n'
        'reg [19:0] PP3_r;\n'
        'reg [18:0] PP4_r;\n'
        'reg [3:0] PP0_lo_r;\n'
        'always @(posedge clk) begin\n'
        '    S_r <= S;\n'
        '    PP3_r <= PP3;\n'
        '    PP4_r <= PP4;\n'
        '    PP0_lo_r <= PP0[3:0];\n'
        'end\n'
    )
    i_s2 = src.index(marker)
    head = src[:i_s2 + len(marker)]
    tail = src[i_s2 + len(marker):]
    # Replace S[, PP3[, PP4[ and PP0[3:0] in tail with registered signals
    tail = tail.replace('S[', 'S_r[').replace('PP3[', 'PP3_r[').replace('PP4[', 'PP4_r[').replace('PP0[3:0]', 'PP0_lo_r')
    # Replace final continuous assigns with registered output
    tail = tail.replace(
        'Carry_Chains_2 Carry_Chains_2 (\n    .prop(prop1),\n    .gen(gen1),\n    .cin(1\'b0),\n    .product(product[31:10])\n);    \nassign product[9:4] = S_r[9:4];\nassign product[3:0] = PP0_lo_r;',
        'wire [31:10] prod_hi_w;\nCarry_Chains_2 Carry_Chains_2 (\n    .prop(prop1),\n    .gen(gen1),\n    .cin(1\'b0),\n    .product(prod_hi_w)\n);\nalways @(posedge clk) begin\n    product <= {prod_hi_w, S_r[9:4], PP0_lo_r};\nend'
    )
    (dst / 'Approxi_Mult_16.v').write_text(head + pipe_regs + tail, encoding='utf-8')
    top_v = (
        '`timescale 1ns / 1ps\n'
        'module top(\n'
        '    input wire clk,\n'
        '    input wire [15:0] a,\n'
        '    input wire [15:0] b,\n'
        '    output wire [31:0] product\n'
        ');\n'
        '    reg [15:0] a_r, b_r;\n'
        '    always @(posedge clk) begin a_r <= a; b_r <= b; end\n'
        f'    Approxi_Multi #(.F_R8({f_r8}), .F_S1({f_s1}), .F_S2({f_s2})) ABM (\n'
        '        .clk(clk), .a(a_r), .b(b_r), .product(product)\n'
        '    );\n'
        'endmodule\n'
    )
    (dst / 'top.v').write_text(top_v, encoding='utf-8')


def main():
    v2 = ROOT / 'v2'
    # Track B: Accuracy optimization (decoupled F_r8, F_s1, F_s2)
    make_decoupled_16(v2 / 'accuracy_optimization' / 'V2_16x16_Fr8_18_Fp_20' / 'rtl', 18, 20, 20)
    make_decoupled_16(v2 / 'accuracy_optimization' / 'V2_16x16_Fr8_16_Fp_18' / 'rtl', 16, 18, 18)
    make_decoupled_16(v2 / 'accuracy_optimization' / 'V2_16x16_Fr8_15_Fp_17' / 'rtl', 15, 17, 17)
    make_decoupled_16(v2 / 'accuracy_optimization' / 'V2_16x16_Fr8_14_Fp_16' / 'rtl', 14, 16, 16)
    make_decoupled_16(v2 / 'accuracy_optimization' / 'V2_16x16_Fr8_16_Fp_20_17' / 'rtl', 16, 20, 17)

    # Track A: Speed & routing optimization (controlled at V1 F18 baseline)
    make_decoupled_16(v2 / 'speed_optimization' / 'A1_16x16_F18_CARRY4' / 'rtl', 18, 18, 18)
    make_carry8_16(v2 / 'speed_optimization' / 'A2_16x16_F18_CARRY8' / 'rtl', 18, 18, 18)
    make_inferred_16(v2 / 'speed_optimization' / 'A3_16x16_F18_INFERRED' / 'rtl', 18, 18, 18)
    make_pipe2_16(v2 / 'speed_optimization' / 'A4_16x16_F18_PIPE2' / 'rtl', 18, 18, 18)

    # Track D: Power optimization (Booth-digit-aware operand isolation, controlled at V1 F18)
    make_operand_iso_16(v2 / 'power_optimization' / 'D1_16x16_F18_ISO_FREE' / 'rtl', 18, 18, 18, keep_iso=False)
    make_operand_iso_16(v2 / 'power_optimization' / 'D2_16x16_F18_ISO_KEEP' / 'rtl', 18, 18, 18, keep_iso=True)

    # Combined candidate (Track B winner + Track A CARRY8/inferred to be confirmed after Track A runs)
    make_carry8_16(v2 / 'combined_architecture' / 'V2C_16x16_Fr8_18_Fp_20_C8' / 'rtl', 18, 20, 20)
    make_carry8_16(v2 / 'combined_architecture' / 'V2C_16x16_Fr8_16_Fp_18_C8' / 'rtl', 16, 18, 18)
    make_inferred_16(v2 / 'combined_architecture' / 'V2C_16x16_Fr8_18_Fp_20_INF' / 'rtl', 18, 20, 20)
    make_inferred_16(v2 / 'combined_architecture' / 'V2C_16x16_Fr8_16_Fp_18_INF' / 'rtl', 16, 18, 18)
    print("Generated all V2 16x16 RTL variants cleanly.")


if __name__ == '__main__':
    main()
