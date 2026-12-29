`timescale 1ns / 1ps
module top(
    input wire clk,
    input wire [15:0] a,
    input wire [15:0] b,
    output wire [31:0] product
);
    reg [15:0] a_r, b_r;
    always @(posedge clk) begin a_r <= a; b_r <= b; end
    Approxi_Multi #(.F_R8(18), .F_S1(18), .F_S2(18)) ABM (
        .clk(clk), .a(a_r), .b(b_r), .product(product)
    );
endmodule
