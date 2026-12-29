module Carry_Chains_1 (
    input [40:4] prop,
    input [40:4] gen,
    input cin,
    output wire [41:4] product
);
wire [43:4] cout, sum;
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
    .DI(gen[27:20]), .S(prop[27:20])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst3 (
    .CO(cout[35:28]), .O(sum[35:28]),
    .CI(cout[27]), .CI_TOP(1'b0),
    .DI(gen[35:28]), .S(prop[35:28])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst4 (
    .CO(cout[43:36]), .O(sum[43:36]),
    .CI(cout[35]), .CI_TOP(1'b0),
    .DI({3'b0, gen[40:36]}), .S({3'b0, prop[40:36]})
);
assign product[41:4] = sum[41:4];
endmodule
