`timescale 1ns / 1ps
// ABM2-C9: Approximate Radix-8 Booth Multiplier (ARA8-2C, 9-bit truncation)
// Exact reproduction of H. Jiang, J. Han, F. Qiao, and F. Lombardi,
// IEEE Trans. Computers, vol. 65, no. 8, pp. 2638-2644, Aug. 2016 [18].
// Note: In ABM2-C9, columns 0..8 are dropped from partial-product rows (before accumulation)
//       with NO +1 constant (only 15-bit truncation adds constant '1' at bit 17 per p. 6).
module ARA8_2C_Recoder (
    input  wire [15:0] y,
    output wire [17:0] tri_y
);
    assign tri_y[0]  = y[0];
    assign tri_y[17] = y[15];
    assign tri_y[1]  = 1'b0 ^ y[1] ^ y[0];
    assign tri_y[2]  = y[2];
    assign tri_y[3]  = y[1] ^ y[3] ^ y[2];
    assign tri_y[4]  = y[4];
    assign tri_y[5]  = y[3] ^ y[5] ^ y[4];
    assign tri_y[6]  = y[6];

    wire c7_in  = y[5];
    wire s7_raw = c7_in ^ y[7] ^ y[6];
    wire e7     = y[7] ? (~c7_in & ~y[6]) : (c7_in & y[6]);

    // Fig. 5(b): ARA8-2C partial error compensation
    assign tri_y[7] = s7_raw ^ e7;
    assign tri_y[8] = y[8];
    wire c7_out     = y[7];

    wire [7:0] hi_sum = {1'b0, y[15:9]} + {1'b0, y[14:8]} + {7'b0, c7_out};
    assign tri_y[15:9] = hi_sum[6:0];
    assign tri_y[16]   = hi_sum[7];
endmodule

module ABM2_C9_Jiang (
    input  wire signed [15:0] a,
    input  wire signed [15:0] b,
    output wire signed [31:0] product
);
    wire [17:0] y1 = {{2{a[15]}}, a};
    wire [17:0] y2 = {a[15], a, 1'b0};
    wire [17:0] y3;
    wire [17:0] y4 = {a, 2'b00};

    ARA8_2C_Recoder u_rec (.y(a), .tri_y(y3));

    wire [18:0] b_ext = {{2{b[15]}}, b, 1'b0};
    wire [31:0] mask  = 32'hFFFF_FFFF << 9; // Truncate columns 0..8

    wire [31:0] rows [0:5];
    genvar j;
    generate
        for (j = 0; j < 6; j = j + 1) begin : g_pp
            wire [3:0] w = b_ext[3*j + 3 : 3*j];
            wire mag0 = (w == 4'b0000) || (w == 4'b1111);
            wire neg  = w[3] & (~mag0); // Mask w==4'b1111 so 0 is not inverted to -1!
            wire mag1 = (w == 4'b0001) || (w == 4'b0010) || (w == 4'b1101) || (w == 4'b1110);
            wire mag2 = (w == 4'b0011) || (w == 4'b0100) || (w == 4'b1011) || (w == 4'b1100);
            wire mag3 = (w == 4'b0101) || (w == 4'b0110) || (w == 4'b1001) || (w == 4'b1010);
            wire mag4 = (w == 4'b0111) || (w == 4'b1000);

            wire [17:0] pmag  = ({18{mag1}} & y1) | ({18{mag2}} & y2) |
                                ({18{mag3}} & y3) | ({18{mag4}} & y4);
            wire [17:0] p_xor = pmag ^ {18{neg}};
            wire        cin_s = neg & (~mag0);
            wire signed [31:0] p_sh = {{13{p_xor[17]}}, p_xor[17], p_xor} <<< (3*j);
            wire signed [31:0] c_sh = cin_s ? (32'sd1 <<< (3*j)) : 32'sd0;
            assign rows[j] = (p_sh & mask) + (c_sh & mask);
        end
    endgenerate

    wire [31:0] s0 = rows[0] ^ rows[1] ^ rows[2];
    wire [31:0] c0 = ((rows[0] & rows[1]) | (rows[1] & rows[2]) | (rows[0] & rows[2])) << 1;
    wire [31:0] s1 = rows[3] ^ rows[4] ^ rows[5];
    wire [31:0] c1 = ((rows[3] & rows[4]) | (rows[4] & rows[5]) | (rows[3] & rows[5])) << 1;
    wire [31:0] s2 = s0 ^ c0 ^ s1;
    wire [31:0] c2 = ((s0 & c0) | (c0 & s1) | (s0 & s1)) << 1;
    wire [31:0] s3 = s2 ^ c2 ^ c1;
    wire [31:0] c3 = ((s2 & c2) | (c2 & c1) | (s2 & c1)) << 1;

    assign product = s3 + c3;
endmodule

(* use_dsp = "no" *)
module top (
    input  wire [15:0] a,
    input  wire [15:0] b,
    output wire [31:0] product
);
    ABM2_C9_Jiang u_dut (.a(a), .b(b), .product(product));
endmodule
