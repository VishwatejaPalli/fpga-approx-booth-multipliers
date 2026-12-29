module Carry_Chains_5 (
    input [63:14] prop,
    input [63:14] gen,
    input cin,
    output wire [63:14] product
);
wire [69:14] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[21:14]), .O(sum[21:14]),
    .CI(cin), .CI_TOP(1'b0),
    .DI(gen[21:14]), .S(prop[21:14])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[29:22]), .O(sum[29:22]),
    .CI(cout[21]), .CI_TOP(1'b0),
    .DI(gen[29:22]), .S(prop[29:22])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[37:30]), .O(sum[37:30]),
    .CI(cout[29]), .CI_TOP(1'b0),
    .DI(gen[37:30]), .S(prop[37:30])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst3 (
    .CO(cout[45:38]), .O(sum[45:38]),
    .CI(cout[37]), .CI_TOP(1'b0),
    .DI(gen[45:38]), .S(prop[45:38])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst4 (
    .CO(cout[53:46]), .O(sum[53:46]),
    .CI(cout[45]), .CI_TOP(1'b0),
    .DI(gen[53:46]), .S(prop[53:46])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst5 (
    .CO(cout[61:54]), .O(sum[61:54]),
    .CI(cout[53]), .CI_TOP(1'b0),
    .DI(gen[61:54]), .S(prop[61:54])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst6 (
    .CO(cout[69:62]), .O(sum[69:62]),
    .CI(cout[61]), .CI_TOP(1'b0),
    .DI({6'b0, gen[63:62]}), .S({6'b0, prop[63:62]})
);
assign product[63:14] = sum[63:14];
endmodule
