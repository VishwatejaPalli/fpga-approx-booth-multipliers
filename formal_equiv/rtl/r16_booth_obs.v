`timescale 1ns / 1ps
// Yosys-parseable copy of COMPARATIVE_MULTIPLIERS/EXACT/R16_BOOTH/rtl/top.v
// Only change: split r8_pp(...)[19] into intermediate wire signed [19:0] so Yosys parser accepts it.
module R16_Booth_16x16 (
    input  wire signed [15:0] a,
    input  wire signed [15:0] b,
    output wire signed [31:0] product,
    output wire signed [19:0] obs_pp0, obs_pp1, obs_pp2, obs_pp3, obs_pp4,
    output wire [31:0] obs_r0, obs_r1, obs_r2, obs_r3, obs_r4,
    output wire [31:0] obs_s0, obs_c0, obs_s1, obs_c1, obs_s2, obs_c2
);
    wire signed [19:0] a_ext = {{4{a[15]}}, a};
    wire signed [19:0] m1 = a_ext;
    wire signed [19:0] m2 = a_ext <<< 1;
    wire signed [19:0] m3 = m1 + m2;
    wire signed [19:0] m4 = a_ext <<< 2;
    wire signed [19:0] m5 = m4 + m1;
    wire signed [19:0] m6 = m3 <<< 1;
    wire signed [19:0] m7 = m4 + m3;
    wire signed [19:0] m8 = a_ext <<< 3;

    reg signed [19:0] pp0_val;
    wire [4:0] w0 = {b[3:0], 1'b0};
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

    wire signed [19:0] pp1_w = r8_pp(b[6:3],   m1, m2, m3, m4);
    wire signed [19:0] pp2_w = r8_pp(b[9:6],   m1, m2, m3, m4);
    wire signed [19:0] pp3_w = r8_pp(b[12:9],  m1, m2, m3, m4);
    wire signed [19:0] pp4_w = r8_pp(b[15:12], m1, m2, m3, m4);

    wire signed [31:0] pp0   = {{12{pp0_val[19]}}, pp0_val};
    wire signed [31:0] pp1_t = {{12{pp1_w[19]}}, pp1_w};
    wire signed [31:0] pp2_t = {{12{pp2_w[19]}}, pp2_w};
    wire signed [31:0] pp3_t = {{12{pp3_w[19]}}, pp3_w};
    wire signed [31:0] pp4_t = {{12{pp4_w[19]}}, pp4_w};

    wire [31:0] r0 = pp0;
    wire [31:0] r1 = pp1_t <<< 4;
    wire [31:0] r2 = pp2_t <<< 7;
    wire [31:0] r3 = pp3_t <<< 10;
    wire [31:0] r4 = pp4_t <<< 13;

    wire [31:0] s0 = r0 ^ r1 ^ r2;
    wire [31:0] c0 = ((r0 & r1) | (r1 & r2) | (r0 & r2)) << 1;
    wire [31:0] s1 = s0 ^ c0 ^ r3;
    wire [31:0] c1 = ((s0 & c0) | (c0 & r3) | (s0 & r3)) << 1;
    wire [31:0] s2 = s1 ^ c1 ^ r4;
    wire [31:0] c2 = ((s1 & c1) | (c1 & r4) | (s1 & r4)) << 1;

    assign product = s2 + c2;
    assign obs_pp0 = pp0_val; assign obs_pp1 = pp1_w; assign obs_pp2 = pp2_w;
    assign obs_pp3 = pp3_w;   assign obs_pp4 = pp4_w;
    assign obs_r0 = r0; assign obs_r1 = r1; assign obs_r2 = r2; assign obs_r3 = r3; assign obs_r4 = r4;
    assign obs_s0 = s0; assign obs_c0 = c0; assign obs_s1 = s1; assign obs_c1 = c1;
    assign obs_s2 = s2; assign obs_c2 = c2;
endmodule

(* use_dsp = "no" *)
module top (
    input  wire [15:0] a,
    input  wire [15:0] b,
    output wire [31:0] product
);
    assign product = 32'd0;
endmodule
