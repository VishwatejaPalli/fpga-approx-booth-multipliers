`timescale 1ns / 1ps
// V3B: Port-B zero-gating fix for ZERO_A defect on locked V2C (Fr8=18, Fp=20, CARRY8)
// Exploits formally proven ZERO_B (b == 0 => product == 0) using 16-bit gating instead of 32-bit.
// Guarantees (a == 0) => (product == 0) and exact identity to V2C for all a != 0.
module v3_top(
    input  wire [15:0] a,
    input  wire [15:0] b,
    output wire [31:0] product
);
    wire        a_nz  = |a;
    wire [15:0] b_eff = a_nz ? b : 16'd0;

    Approxi_Multi #(.F_R8(18), .F_S1(20), .F_S2(20)) ABM (
        .a(a), .b(b_eff), .product(product)
    );
endmodule
