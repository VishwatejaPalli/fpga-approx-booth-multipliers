module Carry_Chains_3 (
    input [55:17] prop,
    input [55:17] gen,
    input cin,
    output wire [56:17] product
);
wire [56:17] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[24:17]), .O(sum[24:17]),
    .CI(cin), .CI_TOP(1'b0),
    .DI(gen[24:17]), .S(prop[24:17])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[32:25]), .O(sum[32:25]),
    .CI(cout[24]), .CI_TOP(1'b0),
    .DI(gen[32:25]), .S(prop[32:25])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[40:33]), .O(sum[40:33]),
    .CI(cout[32]), .CI_TOP(1'b0),
    .DI(gen[40:33]), .S(prop[40:33])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst3 (
    .CO(cout[48:41]), .O(sum[48:41]),
    .CI(cout[40]), .CI_TOP(1'b0),
    .DI(gen[48:41]), .S(prop[48:41])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst4 (
    .CO(cout[56:49]), .O(sum[56:49]),
    .CI(cout[48]), .CI_TOP(1'b0),
    .DI({1'b0, gen[55:49]}), .S({1'b0, prop[55:49]})
);
assign product[56:17] = sum[56:17];
endmodule
