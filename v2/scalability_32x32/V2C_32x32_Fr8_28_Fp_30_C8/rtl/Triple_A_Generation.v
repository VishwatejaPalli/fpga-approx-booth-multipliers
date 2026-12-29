module Triple_A_Generation (
    input [31:0] a,
    output wire [32:0] tri_a
);
parameter LUT_INIT = 64'h6666666688888888;
wire [32:1] gen, prop;
genvar i;
generate
for (i = 1; i < 32; i = i+1) begin
    LUT6_2 #(.INIT(LUT_INIT)) Tri_A_LUT (
        .I0(a[i-1]), .I1(a[i]), .I2(1'b1), .I3(1'b1), .I4(1'b1), .I5(1'b1),
        .O6(prop[i]), .O5(gen[i])
    );
end
endgenerate
assign gen[32] = 1'b0;
assign prop[32] = 1'b0;

wire [32:1] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[8:1]), .O(sum[8:1]), .CI(1'b0), .CI_TOP(1'b0), .DI(gen[8:1]), .S(prop[8:1])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[16:9]), .O(sum[16:9]), .CI(cout[8]), .CI_TOP(1'b0), .DI(gen[16:9]), .S(prop[16:9])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst2 (
    .CO(cout[24:17]), .O(sum[24:17]), .CI(cout[16]), .CI_TOP(1'b0), .DI(gen[24:17]), .S(prop[24:17])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst3 (
    .CO(cout[32:25]), .O(sum[32:25]), .CI(cout[24]), .CI_TOP(1'b0), .DI(gen[32:25]), .S(prop[32:25])
);
assign tri_a[32:0] = {sum[32:1], a[0]};
endmodule
