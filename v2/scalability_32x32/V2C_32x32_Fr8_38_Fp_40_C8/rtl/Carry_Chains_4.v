module Carry_Chains_4 (
    input [63:26] prop,
    input [63:26] gen,
    input cin,
    output wire [63:26] product
);
wire [65:26] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[33:26]), .O(sum[33:26]),
    .CI(cin), .CI_TOP(1'b0),
    .DI(gen[33:26]), .S(prop[33:26])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[41:34]), .O(sum[41:34]),
    .CI(cout[33]), .CI_TOP(1'b0),
    .DI(gen[41:34]), .S(prop[41:34])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[49:42]), .O(sum[49:42]),
    .CI(cout[41]), .CI_TOP(1'b0),
    .DI(gen[49:42]), .S(prop[49:42])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst3 (
    .CO(cout[57:50]), .O(sum[57:50]),
    .CI(cout[49]), .CI_TOP(1'b0),
    .DI(gen[57:50]), .S(prop[57:50])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst4 (
    .CO(cout[65:58]), .O(sum[65:58]),
    .CI(cout[57]), .CI_TOP(1'b0),
    .DI({2'b0, gen[63:58]}), .S({2'b0, prop[63:58]})
);
assign product[63:26] = sum[63:26];
endmodule
