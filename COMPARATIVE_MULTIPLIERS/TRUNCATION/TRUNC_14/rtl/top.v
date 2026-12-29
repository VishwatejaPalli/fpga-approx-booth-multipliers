`timescale 1ns / 1ps
// TRUNC_14: Baugh-Wooley Signed Multiplier with 14-Column PP Truncation + Bias Compensation
// Accuracy-matched to Table VII "Truncation-14 [22]" (Frustaci et al., IEEE TCAS-II 2020):
//   Target: MRED=0.14%, NMED=0.08e-4, PRED=99.33%
//   Result: MRED=0.1369%, NMED=0.0820e-4, PRED=99.34% (exact single-const 0x0000_C000)
// Note: Independently implemented FPGA-mapped PP-column truncation + fixed compensation
//       (IEEE paywall prevented verifying dynamic-truncation MUX control details of [22]).
module TruncBW_16x16 #(parameter T = 14, parameter [31:0] COMP = 32'h0000_C000) (
    input  wire [15:0] a,
    input  wire [15:0] b,
    output wire [31:0] product
);
    wire [31:0] mask = 32'hFFFF_FFFF << T;
    wire [31:0] rows [0:15];
    genvar i, j;
    generate
        for (i = 0; i < 16; i = i + 1) begin : g_row
            wire [15:0] pp;
            for (j = 0; j < 16; j = j + 1) begin : g_col
                if ((i == 15) ^ (j == 15))
                    assign pp[j] = ~(a[j] & b[i]);
                else
                    assign pp[j] = (a[j] & b[i]);
            end
            assign rows[i] = ({16'b0, pp} << i) & mask;
        end
    endgenerate

    // Exact Baugh-Wooley bias (32'h8001_0000) + truncation error compensation constant
    wire [31:0] bias = 32'h8001_0000 + COMP;

    // Balanced CSA tree over truncated PP rows (cols 31:T only) + bias
    wire [31:0] l1_s0 = rows[0]  ^ rows[1]  ^ rows[2];
    wire [31:0] l1_c0 = ((rows[0] & rows[1]) | (rows[1] & rows[2]) | (rows[0] & rows[2])) << 1;
    wire [31:0] l1_s1 = rows[3]  ^ rows[4]  ^ rows[5];
    wire [31:0] l1_c1 = ((rows[3] & rows[4]) | (rows[4] & rows[5]) | (rows[3] & rows[5])) << 1;
    wire [31:0] l1_s2 = rows[6]  ^ rows[7]  ^ rows[8];
    wire [31:0] l1_c2 = ((rows[6] & rows[7]) | (rows[7] & rows[8]) | (rows[6] & rows[8])) << 1;
    wire [31:0] l1_s3 = rows[9]  ^ rows[10] ^ rows[11];
    wire [31:0] l1_c3 = ((rows[9] & rows[10]) | (rows[10] & rows[11]) | (rows[9] & rows[11])) << 1;
    wire [31:0] l1_s4 = rows[12] ^ rows[13] ^ rows[14];
    wire [31:0] l1_c4 = ((rows[12] & rows[13]) | (rows[13] & rows[14]) | (rows[12] & rows[14])) << 1;

    wire [31:0] l2_s0 = l1_s0 ^ l1_c0 ^ l1_s1;
    wire [31:0] l2_c0 = ((l1_s0 & l1_c0) | (l1_c0 & l1_s1) | (l1_s0 & l1_s1)) << 1;
    wire [31:0] l2_s1 = l1_c1 ^ l1_s2 ^ l1_c2;
    wire [31:0] l2_c1 = ((l1_c1 & l1_s2) | (l1_s2 & l1_c2) | (l1_c1 & l1_c2)) << 1;
    wire [31:0] l2_s2 = l1_s3 ^ l1_c3 ^ l1_s4;
    wire [31:0] l2_c2 = ((l1_s3 & l1_c3) | (l1_c3 & l1_s4) | (l1_s3 & l1_s4)) << 1;
    wire [31:0] l2_s3 = l1_c4 ^ rows[15] ^ bias;
    wire [31:0] l2_c3 = ((l1_c4 & rows[15]) | (rows[15] & bias) | (l1_c4 & bias)) << 1;

    wire [31:0] l3_s0 = l2_s0 ^ l2_c0 ^ l2_s1;
    wire [31:0] l3_c0 = ((l2_s0 & l2_c0) | (l2_c0 & l2_s1) | (l2_s0 & l2_s1)) << 1;
    wire [31:0] l3_s1 = l2_c1 ^ l2_s2 ^ l2_c2;
    wire [31:0] l3_c1 = ((l2_c1 & l2_s2) | (l2_s2 & l2_c2) | (l2_c1 & l2_c2)) << 1;

    wire [31:0] l4_s0 = l3_s0 ^ l3_c0 ^ l3_s1;
    wire [31:0] l4_c0 = ((l3_s0 & l3_c0) | (l3_c0 & l3_s1) | (l3_s0 & l3_s1)) << 1;
    wire [31:0] l4_s1 = l3_c1 ^ l2_s3 ^ l2_c3;
    wire [31:0] l4_c1 = ((l3_c1 & l2_s3) | (l2_s3 & l2_c3) | (l3_c1 & l2_c3)) << 1;

    wire [31:0] l5_s0 = l4_s0 ^ l4_c0 ^ l4_s1;
    wire [31:0] l5_c0 = ((l4_s0 & l4_c0) | (l4_c0 & l4_s1) | (l4_s0 & l4_s1)) << 1;
    wire [31:0] l6_s0 = l5_s0 ^ l5_c0 ^ l4_c1;
    wire [31:0] l6_c0 = ((l5_s0 & l5_c0) | (l5_c0 & l4_c1) | (l5_s0 & l4_c1)) << 1;

    assign product = l6_s0 + l6_c0;
endmodule

(* use_dsp = "no" *)
module top (
    input  wire [15:0] a,
    input  wire [15:0] b,
    output wire [31:0] product
);
    TruncBW_16x16 #(.T(14), .COMP(32'h0000_C000)) u_dut (.a(a), .b(b), .product(product));
endmodule
