module Carry_Chains_1 (
    input [26:4] prop,
    input [26:4] gen,
    input cin,
    output wire [27:4] product
);
    wire [22:0] A_op = prop | gen;
    wire [22:0] B_op = (~prop) & gen;
    assign product = {1'b0, A_op} + {1'b0, B_op} + cin;
endmodule
