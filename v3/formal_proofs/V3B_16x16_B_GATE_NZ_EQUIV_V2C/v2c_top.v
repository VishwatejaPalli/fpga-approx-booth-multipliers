`timescale 1ns / 1ps
module v2c_top(
    input wire [15:0] a,
    input wire [15:0] b,
    output wire [31:0] product
);
    Approxi_Multi #(.F_R8(18), .F_S1(20), .F_S2(20)) ABM (
        .a(a), .b(b), .product(product)
    );
endmodule
