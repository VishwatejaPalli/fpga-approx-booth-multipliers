`timescale 1ns / 1ps
// Exact Structural Baugh-Wooley Signed Multiplier (16x16 -> 32)
// Reference concept: S. Ullah et al., IEEE TCAD, vol. 41, no. 2, 2022 [27] (Acc-Mult, Baugh-Wooley).
// Pure two's-complement Baugh-Wooley matrix:
//   - pp[i][j] = (a[j] & b[i])           for i < 15, j < 15
//   - pp[i][15] = ~(a[15] & b[i])        for i < 15
//   - pp[15][j] = ~(a[j] & b[15])        for j < 15
//   - pp[15][15] = (a[15] & b[15])
//   - Constant bias: + 2^16 + 2^31  (= 32'h8001_0000)
// Exact over ALL 2^32 signed input pairs (0 error).
module BaughWooley_16x16 (
    input  wire [15:0] a,
    input  wire [15:0] b,
    output wire [31:0] product,
    output wire [511:0] obs_rows, output wire [31:0] obs_bias,
    output wire [31:0] o_l1s0,o_l1c0,o_l1s1,o_l1c1,o_l1s2,o_l1c2,o_l1s3,o_l1c3,o_l1s4,o_l1c4,
    output wire [31:0] o_l2s0,o_l2c0,o_l2s1,o_l2c1,o_l2s2,o_l2c2,o_l2s3,o_l2c3,
    output wire [31:0] o_l3s0,o_l3c0,o_l3s1,o_l3c1,
    output wire [31:0] o_l4s0,o_l4c0,o_l4s1,o_l4c1,
    output wire [31:0] o_l5s0,o_l5c0,o_l6s0,o_l6c0
);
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
            assign rows[i] = {16'b0, pp} << i;
        end
    endgenerate

    // Balanced 4-level CSA reduction tree for 16 rows + Baugh-Wooley bias (32'h8001_0000)
    // Level 1: 16 + 1 = 17 rows -> five 3:2 CSAs (15 -> 10) + 2 pass = 12 rows
    wire [31:0] l1_s0, l1_c0, l1_s1, l1_c1, l1_s2, l1_c2, l1_s3, l1_c3, l1_s4, l1_c4;
    wire [31:0] bias = 32'h8001_0000;
    assign l1_s0 = rows[0]  ^ rows[1]  ^ rows[2];
    assign l1_c0 = ((rows[0] & rows[1]) | (rows[1] & rows[2]) | (rows[0] & rows[2])) << 1;
    assign l1_s1 = rows[3]  ^ rows[4]  ^ rows[5];
    assign l1_c1 = ((rows[3] & rows[4]) | (rows[4] & rows[5]) | (rows[3] & rows[5])) << 1;
    assign l1_s2 = rows[6]  ^ rows[7]  ^ rows[8];
    assign l1_c2 = ((rows[6] & rows[7]) | (rows[7] & rows[8]) | (rows[6] & rows[8])) << 1;
    assign l1_s3 = rows[9]  ^ rows[10] ^ rows[11];
    assign l1_c3 = ((rows[9] & rows[10]) | (rows[10] & rows[11]) | (rows[9] & rows[11])) << 1;
    assign l1_s4 = rows[12] ^ rows[13] ^ rows[14];
    assign l1_c4 = ((rows[12] & rows[13]) | (rows[13] & rows[14]) | (rows[12] & rows[14])) << 1;

    // Level 2: 12 rows -> four 3:2 CSAs -> 8 rows
    wire [31:0] l2_s0 = l1_s0 ^ l1_c0 ^ l1_s1;
    wire [31:0] l2_c0 = ((l1_s0 & l1_c0) | (l1_c0 & l1_s1) | (l1_s0 & l1_s1)) << 1;
    wire [31:0] l2_s1 = l1_c1 ^ l1_s2 ^ l1_c2;
    wire [31:0] l2_c1 = ((l1_c1 & l1_s2) | (l1_s2 & l1_c2) | (l1_c1 & l1_c2)) << 1;
    wire [31:0] l2_s2 = l1_s3 ^ l1_c3 ^ l1_s4;
    wire [31:0] l2_c2 = ((l1_s3 & l1_c3) | (l1_c3 & l1_s4) | (l1_s3 & l1_s4)) << 1;
    wire [31:0] l2_s3 = l1_c4 ^ rows[15] ^ bias;
    wire [31:0] l2_c3 = ((l1_c4 & rows[15]) | (rows[15] & bias) | (l1_c4 & bias)) << 1;

    // Level 3: 8 rows -> two 3:2 CSAs + 2 pass = 6 rows
    wire [31:0] l3_s0 = l2_s0 ^ l2_c0 ^ l2_s1;
    wire [31:0] l3_c0 = ((l2_s0 & l2_c0) | (l2_c0 & l2_s1) | (l2_s0 & l2_s1)) << 1;
    wire [31:0] l3_s1 = l2_c1 ^ l2_s2 ^ l2_c2;
    wire [31:0] l3_c1 = ((l2_c1 & l2_s2) | (l2_s2 & l2_c2) | (l2_c1 & l2_c2)) << 1;

    // Level 4: 6 rows -> two 3:2 CSAs -> 4 rows
    wire [31:0] l4_s0 = l3_s0 ^ l3_c0 ^ l3_s1;
    wire [31:0] l4_c0 = ((l3_s0 & l3_c0) | (l3_c0 & l3_s1) | (l3_s0 & l3_s1)) << 1;
    wire [31:0] l4_s1 = l3_c1 ^ l2_s3 ^ l2_c3;
    wire [31:0] l4_c1 = ((l3_c1 & l2_s3) | (l2_s3 & l2_c3) | (l3_c1 & l2_c3)) << 1;

    // Level 5: 4 -> 3 -> 2
    wire [31:0] l5_s0 = l4_s0 ^ l4_c0 ^ l4_s1;
    wire [31:0] l5_c0 = ((l4_s0 & l4_c0) | (l4_c0 & l4_s1) | (l4_s0 & l4_s1)) << 1;
    wire [31:0] l6_s0 = l5_s0 ^ l5_c0 ^ l4_c1;
    wire [31:0] l6_c0 = ((l5_s0 & l5_c0) | (l5_c0 & l4_c1) | (l5_s0 & l4_c1)) << 1;

    assign product = l6_s0 + l6_c0;
    assign obs_bias = bias;
    genvar k; generate for (k=0;k<16;k=k+1) begin: go assign obs_rows[32*k+:32]=rows[k]; end endgenerate
    assign {o_l1s0,o_l1c0,o_l1s1,o_l1c1,o_l1s2,o_l1c2,o_l1s3,o_l1c3,o_l1s4,o_l1c4} = {l1_s0,l1_c0,l1_s1,l1_c1,l1_s2,l1_c2,l1_s3,l1_c3,l1_s4,l1_c4};
    assign {o_l2s0,o_l2c0,o_l2s1,o_l2c1,o_l2s2,o_l2c2,o_l2s3,o_l2c3} = {l2_s0,l2_c0,l2_s1,l2_c1,l2_s2,l2_c2,l2_s3,l2_c3};
    assign {o_l3s0,o_l3c0,o_l3s1,o_l3c1} = {l3_s0,l3_c0,l3_s1,l3_c1};
    assign {o_l4s0,o_l4c0,o_l4s1,o_l4c1} = {l4_s0,l4_c0,l4_s1,l4_c1};
    assign {o_l5s0,o_l5c0,o_l6s0,o_l6c0} = {l5_s0,l5_c0,l6_s0,l6_c0};
endmodule

(* use_dsp = "no" *)
module top (
    input  wire [15:0] a,
    input  wire [15:0] b,
    output wire [31:0] product,
    output wire [511:0] obs_rows, output wire [31:0] obs_bias,
    output wire [31:0] o_l1s0,o_l1c0,o_l1s1,o_l1c1,o_l1s2,o_l1c2,o_l1s3,o_l1c3,o_l1s4,o_l1c4,
    output wire [31:0] o_l2s0,o_l2c0,o_l2s1,o_l2c1,o_l2s2,o_l2c2,o_l2s3,o_l2c3,
    output wire [31:0] o_l3s0,o_l3c0,o_l3s1,o_l3c1,
    output wire [31:0] o_l4s0,o_l4c0,o_l4s1,o_l4c1,
    output wire [31:0] o_l5s0,o_l5c0,o_l6s0,o_l6c0
);
    assign product = 32'd0;
endmodule
