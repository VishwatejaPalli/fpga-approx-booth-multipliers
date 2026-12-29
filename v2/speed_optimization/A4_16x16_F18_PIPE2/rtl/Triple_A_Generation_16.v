module Triple_A_Generation (
    input [15:0] a,
    output wire [16:0] tri_a
);
parameter LUT_INIT = 64'h6666666688888888;
wire [16:1] gen, prop;
genvar i;
generate
for (i = 1; i < 16; i = i+1) begin
    LUT6_2 #(.INIT(LUT_INIT)) Tri_A_LUT (
        .I0(a[i-1]), .I1(a[i]), .I2(1'b1), .I3(1'b1), .I4(1'b1), .I5(1'b1),
        .O6(prop[i]), .O5(gen[i])
    );
end
endgenerate
assign gen[16] = 1'b0;
assign prop[16] = 1'b0;

wire [16:1] cout, sum;
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst0 (
    .CO(cout[8:1]), .O(sum[8:1]),
    .CI(1'b0), .CI_TOP(1'b0),
    .DI(gen[8:1]), .S(prop[8:1])
);
CARRY8 #(.CARRY_TYPE("SINGLE_CY8")) CARRY8_inst1 (
    .CO(cout[16:9]), .O(sum[16:9]),
    .CI(cout[8]), .CI_TOP(1'b0),
    .DI(gen[16:9]), .S(prop[16:9])
);
assign tri_a[16:0] = {sum[16:1], a[0]};
endmodule
