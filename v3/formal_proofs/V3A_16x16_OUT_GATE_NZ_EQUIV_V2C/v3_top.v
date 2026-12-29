`timescale 1ns / 1ps
// V3A: Output zero-masking fix for ZERO_A defect on locked V2C (Fr8=18, Fp=20, CARRY8)
// Guarantees (a == 0) => (product == 0) and exact identity to V2C for all a != 0.
module v3_top(
    input  wire [15:0] a,
    input  wire [15:0] b,
    output wire [31:0] product
);
    wire        a_nz = |a;
    wire [31:0] p_raw;

    Approxi_Multi #(.F_R8(18), .F_S1(20), .F_S2(20)) ABM (
        .a(a), .b(b), .product(p_raw)
    );

    assign product = a_nz ? p_raw : 32'd0;
endmodule
