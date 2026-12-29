`timescale 1ns / 1ps
// ABM1: Approximate Radix-8 Booth Multiplier (ARA8-2R, 0-bit truncation)
// Exact reproduction of H. Jiang, J. Han, F. Qiao, and F. Lombardi,
// "Approximate Radix-8 Booth Multipliers for Low-Power and High-Performance Operation,"
// IEEE Trans. Computers, vol. 65, no. 8, pp. 2638-2644, Aug. 2016 [18], Figs. 4, 5(a,c), 6, 10, 11.
// Note: Mapped to Virtex UltraScale xcvu065-ffvc1517-3-e with DSP disabled.
module ARA8_Recoder #(parameter RECOVERY = 1) (
    input  wire [15:0] y,
    output wire [17:0] tri_y
);
    assign tri_y[0]  = y[0];
    assign tri_y[17] = y[15];

    // Approximate 2-bit adders at i = 1, 3, 5 (Fig. 4 & Fig. 6):
    //   Cout = y[i], S[i+1] = y[i+1], S[i] = Cin ^ y[i] ^ y[i-1]
    //   Cin(i=1) = 1'b0, Cin(i=3) = y[1], Cin(i=5) = y[3], Cin(i=7) = y[5]
    assign tri_y[1] = 1'b0 ^ y[1] ^ y[0];
    assign tri_y[2] = y[2];
    assign tri_y[3] = y[1] ^ y[3] ^ y[2];
    assign tri_y[4] = y[4];
    assign tri_y[5] = y[3] ^ y[5] ^ y[4];
    assign tri_y[6] = y[6];

    // MSB approximate 2-bit adder at i = 7 with Fig. 5(a) error detector
    wire c7_in = y[5];
    wire s7_raw = c7_in ^ y[7] ^ y[6];
    wire e7 = y[7] ? (~c7_in & ~y[6]) : (c7_in & y[6]);

    wire s7_out, s8_out, c7_out;
    generate
        if (RECOVERY == 1) begin : g_ara8_2r
            // Fig. 5(c): Full error recovery (ARA8-2R -> ABM1)
            assign s7_out = s7_raw;
            assign s8_out = y[8] ^ e7;
            assign c7_out = e7 ? y[8] : y[7];
        end else begin : g_ara8_2c
            // Fig. 5(b): Partial error compensation (ARA8-2C -> ABM2-C9)
            assign s7_out = s7_raw ^ e7;
            assign s8_out = y[8];
            assign c7_out = y[7];
        end
    endgenerate

    assign tri_y[7] = s7_out;
    assign tri_y[8] = s8_out;

    // Upper 7-bit exact adder: y[15:9] + y[14:8] + c7_out
    wire [7:0] hi_sum = {1'b0, y[15:9]} + {1'b0, y[14:8]} + {7'b0, c7_out};
    assign tri_y[15:9] = hi_sum[6:0];
    assign tri_y[16]   = hi_sum[7]; // y[15] ^ y[15] ^ Co = Co
endmodule

module ABM_Radix8_Jiang #(
    parameter RECOVERY  = 1,   // 1 = ARA8-2R (ABM1), 0 = ARA8-2C (ABM2-C9)
    parameter TRUNC_BIT = 0    // 0 = ABM1, 9 = ABM2-C9
) (
    input  wire signed [15:0] a,
    input  wire signed [15:0] b,
    output wire signed [31:0] product
);
    // Multiplicand Y = a, Multiplier X = b (6 Radix-8 Booth digits for 16-bit signed X)
    wire [17:0] y1 = {{2{a[15]}}, a};
    wire [17:0] y2 = {a[15], a, 1'b0};
    wire [17:0] y3;
    wire [17:0] y4 = {a, 2'b00};

    ARA8_Recoder #(.RECOVERY(RECOVERY)) u_rec (.y(a), .tri_y(y3));

    // Sign-extend B to 18 bits + B[-1] = 0 -> 6 overlapping 4-bit groups: {b[3j+2:3j-1]}
    wire [18:0] b_ext = {{2{b[15]}}, b, 1'b0};

    wire signed [31:0] rows [0:5];
    genvar j, k;
    generate
        for (j = 0; j < 6; j = j + 1) begin : g_pp
            wire [3:0] w = b_ext[3*j + 3 : 3*j];
            // Exact Radix-8 Booth magnitude select (digit = -4*w[3] + 2*w[2] + w[1] + w[0])
            wire mag0 = (w == 4'b0000) || (w == 4'b1111);
            wire neg  = w[3] & (~mag0); // Mask w==4'b1111 so 0 is not inverted to -1!
            wire mag1 = (w == 4'b0001) || (w == 4'b0010) || (w == 4'b1101) || (w == 4'b1110);
            wire mag2 = (w == 4'b0011) || (w == 4'b0100) || (w == 4'b1011) || (w == 4'b1100);
            wire mag3 = (w == 4'b0101) || (w == 4'b0110) || (w == 4'b1001) || (w == 4'b1010);
            wire mag4 = (w == 4'b0111) || (w == 4'b1000);

            wire [17:0] pmag = ({18{mag1}} & y1) | ({18{mag2}} & y2) |
                               ({18{mag3}} & y3) | ({18{mag4}} & y4);
            wire [17:0] p_xor = pmag ^ {18{neg}};
            wire        cin_s = neg & (~mag0);
            wire signed [18:0] p_ext = {p_xor[17], p_xor};
            wire signed [31:0] p_sh  = {{13{p_ext[18]}}, p_ext} <<< (3*j);
            wire signed [31:0] c_sh  = cin_s ? (32'sd1 <<< (3*j)) : 32'sd0;
            // Apply bit-column truncation for ABM2-C9 (zero columns < TRUNC_BIT)
            wire [31:0] sum_row_raw = p_sh + c_sh;
            if (TRUNC_BIT > 0) begin : g_trunc
                wire [31:0] mask = 32'hFFFF_FFFF << TRUNC_BIT;
                assign rows[j] = (p_sh & mask) + (c_sh & mask);
            end else begin : g_notrunc
                assign rows[j] = p_sh + c_sh;
            end
        end
    endgenerate

    // Accurate Wallace/CSA tree (6 rows -> 2 rows -> final CPA)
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
    ABM_Radix8_Jiang #(.RECOVERY(1), .TRUNC_BIT(0)) u_dut (.a(a), .b(b), .product(product));
endmodule
