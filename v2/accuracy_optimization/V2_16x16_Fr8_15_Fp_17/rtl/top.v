`timescale 1ns / 1ps
module top(
    input wire [15:0] a,
    input wire [15:0] b,
    output wire [31:0] product
);
    Approxi_Multi #(.F_R8(15), .F_S1(17), .F_S2(17)) ABM (
        .a(a), .b(b), .product(product)
    );
endmodule
