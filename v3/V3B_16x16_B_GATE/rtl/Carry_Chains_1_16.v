module Carry_Chains_1 (
    input [26:4] prop,
    input [26:4] gen,
    input cin,
    output wire [27:4] product
);
wire [27:4] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[11:4]), .O(sum[11:4]),
    .CI(cin), .CI_TOP(1'b0),
    .DI(gen[11:4]), .S(prop[11:4])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[19:12]), .O(sum[19:12]),
    .CI(cout[11]), .CI_TOP(1'b0),
    .DI(gen[19:12]), .S(prop[19:12])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[27:20]), .O(sum[27:20]),
    .CI(cout[19]), .CI_TOP(1'b0),
    .DI({1'b0, gen[26:20]}), .S({1'b0, prop[26:20]})
);
assign product[27:4] = sum[27:4];
endmodule
