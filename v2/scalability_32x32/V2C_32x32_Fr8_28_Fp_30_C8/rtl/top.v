`timescale 1ns / 1ps
module top(
    input wire [31:0] a,
    input wire [31:0] b,
    output wire [63:0] product
);
    Approxi_Multi #(.F_R8(28), .F_PPA(30)) ABM (
        .a(a), .b(b), .product(product)
    );
endmodule
