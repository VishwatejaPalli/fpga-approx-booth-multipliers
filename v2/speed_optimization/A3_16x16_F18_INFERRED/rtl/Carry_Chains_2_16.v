module Carry_Chains_2 (
    input [31:10] prop,
    input [31:10] gen,
    input cin,
    output wire [31:10] product
);
    wire [21:0] A_op = prop | gen;
    wire [21:0] B_op = (~prop) & gen;
    wire [22:0] sum_ext = {1'b0, A_op} + {1'b0, B_op} + cin;
    assign product = sum_ext[21:0];
endmodule
