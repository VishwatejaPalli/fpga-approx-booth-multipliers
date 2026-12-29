module Carry_Chains_2 (
    input [46:8] prop,
    input [46:8] gen,
    input cin,
    output wire [47:8] product
);
wire [47:8] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[15:8]), .O(sum[15:8]),
    .CI(cin), .CI_TOP(1'b0),
    .DI(gen[15:8]), .S(prop[15:8])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[23:16]), .O(sum[23:16]),
    .CI(cout[15]), .CI_TOP(1'b0),
    .DI(gen[23:16]), .S(prop[23:16])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[31:24]), .O(sum[31:24]),
    .CI(cout[23]), .CI_TOP(1'b0),
    .DI(gen[31:24]), .S(prop[31:24])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst3 (
    .CO(cout[39:32]), .O(sum[39:32]),
    .CI(cout[31]), .CI_TOP(1'b0),
    .DI(gen[39:32]), .S(prop[39:32])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst4 (
    .CO(cout[47:40]), .O(sum[47:40]),
    .CI(cout[39]), .CI_TOP(1'b0),
    .DI({1'b0, gen[46:40]}), .S({1'b0, prop[46:40]})
);
assign product[47:8] = sum[47:8];
endmodule
