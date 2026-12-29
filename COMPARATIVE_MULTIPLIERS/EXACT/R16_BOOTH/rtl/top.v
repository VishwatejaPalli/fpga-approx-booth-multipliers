`timescale 1ns / 1ps
// Exact Structural Hybrid Radix-8 / Radix-16 Signed Booth Multiplier (16x16 -> 32)
// Reference concept: Y. Mounica et al., Comput. Electr. Eng., vol. 90, 2021 [13] (R16-Booth).
// Note: Independently implemented FPGA-mapped structural RTL (exact mathematical equivalence: 0 error).
// Partitioning of 16-bit signed B:
//   - PP0: Radix-16 on {b[3:0], b[-1]=0} -> signed digit d0 in [-8, +8] (exact 0, +-A..+-8A)
//   - PP1: Radix-8  on b[6:3]            -> signed digit d1 in [-4, +4] shifted << 4
//   - PP2: Radix-8  on b[9:6]            -> signed digit d2 in [-4, +4] shifted << 7
//   - PP3: Radix-8  on b[12:9]           -> signed digit d3 in [-4, +4] shifted << 10
//   - PP4: Radix-8  on b[15:12]          -> signed digit d4 in [-4, +4] shifted << 13
module R16_Booth_16x16 (
    input  wire signed [15:0] a,
    input  wire signed [15:0] b,
    output wire signed [31:0] product
);
    // Exact odd multiples of multiplicand A (signed 20-bit to hold up to +-8A safely)
    wire signed [19:0] a_ext = {{4{a[15]}}, a};
    wire signed [19:0] m1 = a_ext;
    wire signed [19:0] m2 = a_ext <<< 1;
    wire signed [19:0] m3 = m1 + m2;
    wire signed [19:0] m4 = a_ext <<< 2;
    wire signed [19:0] m5 = m4 + m1;
    wire signed [19:0] m6 = m3 <<< 1;
    wire signed [19:0] m7 = m4 + m3;
    wire signed [19:0] m8 = a_ext <<< 3;

    // Exact Radix-16 Booth decoder for {b[3:0], 1'b0}
    reg signed [19:0] pp0_val;
    wire [4:0] w0 = {b[3:0], 1'b0};
    // Exact signed Booth digit = -8*w[4] + 4*w[3] + 2*w[2] + w[1] + w[0]
    always @(*) begin
        case (w0)
            5'b00000, 5'b11111: pp0_val = 20'sd0;
            5'b00001, 5'b00010: pp0_val =  m1;
            5'b00011, 5'b00100: pp0_val =  m2;
            5'b00101, 5'b00110: pp0_val =  m3;
            5'b00111, 5'b01000: pp0_val =  m4;
            5'b01001, 5'b01010: pp0_val =  m5;
            5'b01011, 5'b01100: pp0_val =  m6;
            5'b01101, 5'b01110: pp0_val =  m7;
            5'b01111:           pp0_val =  m8;
            5'b10000:           pp0_val = -m8;
            5'b10001, 5'b10010: pp0_val = -m7;
            5'b10011, 5'b10100: pp0_val = -m6;
            5'b10101, 5'b10110: pp0_val = -m5;
            5'b10111, 5'b11000: pp0_val = -m4;
            5'b11001, 5'b11010: pp0_val = -m3;
            5'b11011, 5'b11100: pp0_val = -m2;
            5'b11101, 5'b11110: pp0_val = -m1;
            default:            pp0_val = 20'sd0;
        endcase
    end

    // Exact Radix-8 Booth function for 4-bit window {y3, y2, y1, y0} -> digit = -4*y3 + 2*y2 + y1 + y0
    function automatic signed [19:0] r8_pp;
        input [3:0] w;
        input signed [19:0] x1, x2, x3, x4;
        begin
            case (w)
                4'b0000, 4'b1111: r8_pp = 20'sd0;
                4'b0001, 4'b0010: r8_pp =  x1;
                4'b0011, 4'b0100: r8_pp =  x2;
                4'b0101, 4'b0110: r8_pp =  x3;
                4'b0111:          r8_pp =  x4;
                4'b1000:          r8_pp = -x4;
                4'b1001, 4'b1010: r8_pp = -x3;
                4'b1011, 4'b1100: r8_pp = -x2;
                4'b1101, 4'b1110: r8_pp = -x1;
                default:          r8_pp = 20'sd0;
            endcase
        end
    endfunction

    wire signed [31:0] pp0 = {{12{pp0_val[19]}}, pp0_val};
    wire signed [31:0] pp1_t = {{12{r8_pp(b[6:3],   m1, m2, m3, m4)[19]}}, r8_pp(b[6:3],   m1, m2, m3, m4)};
    wire signed [31:0] pp2_t = {{12{r8_pp(b[9:6],   m1, m2, m3, m4)[19]}}, r8_pp(b[9:6],   m1, m2, m3, m4)};
    wire signed [31:0] pp3_t = {{12{r8_pp(b[12:9],  m1, m2, m3, m4)[19]}}, r8_pp(b[12:9],  m1, m2, m3, m4)};
    wire signed [31:0] pp4_t = {{12{r8_pp(b[15:12], m1, m2, m3, m4)[19]}}, r8_pp(b[15:12], m1, m2, m3, m4)};

    // 5-row partial product accumulation (structured CSA tree + final CPA)
    wire [31:0] r0 = pp0;
    wire [31:0] r1 = pp1_t <<< 4;
    wire [31:0] r2 = pp2_t <<< 7;
    wire [31:0] r3 = pp3_t <<< 10;
    wire [31:0] r4 = pp4_t <<< 13;

    // Level 1 CSA: (r0, r1, r2) -> (s0, c0)
    wire [31:0] s0 = r0 ^ r1 ^ r2;
    wire [31:0] c0 = ((r0 & r1) | (r1 & r2) | (r0 & r2)) << 1;
    // Level 2 CSA: (s0, c0, r3) -> (s1, c1)
    wire [31:0] s1 = s0 ^ c0 ^ r3;
    wire [31:0] c1 = ((s0 & c0) | (c0 & r3) | (s0 & r3)) << 1;
    // Level 3 CSA: (s1, c1, r4) -> (s2, c2)
    wire [31:0] s2 = s1 ^ c1 ^ r4;
    wire [31:0] c2 = ((s1 & c1) | (c1 & r4) | (s1 & r4)) << 1;

    assign product = s2 + c2;
endmodule

(* use_dsp = "no" *)
module top (
    input  wire [15:0] a,
    input  wire [15:0] b,
    output wire [31:0] product
);
    R16_Booth_16x16 u_dut (.a(a), .b(b), .product(product));
endmodule
