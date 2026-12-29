module Carry_Chains_2 (
    input [31:10] prop,
    input [31:10] gen,
    input cin,
    output wire [31:10] product
);
wire [33:10] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[17:10]), .O(sum[17:10]),
    .CI(cin), .CI_TOP(1'b0),
    .DI(gen[17:10]), .S(prop[17:10])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[25:18]), .O(sum[25:18]),
    .CI(cout[17]), .CI_TOP(1'b0),
    .DI(gen[25:18]), .S(prop[25:18])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[33:26]), .O(sum[33:26]),
    .CI(cout[25]), .CI_TOP(1'b0),
    .DI({2'b0, gen[31:26]}), .S({2'b0, prop[31:26]})
);
assign product[31:10] = sum[31:10];
endmodule
