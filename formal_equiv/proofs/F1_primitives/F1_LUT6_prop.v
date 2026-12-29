module prop_harness (input [5:0] x);
    wire o0, o1, o2;
    localparam [63:0] P0 = 64'h001E601818067800; // Acc_Radix8 LUT_INIT0
    localparam [63:0] P1 = 64'hDFCFDDCCFEFCEECC; // Acc_Radix8 LUT_INIT1
    localparam [63:0] P2 = 64'h1FF8F81FF81F1FF8; // Type-A* Prop*
    LUT6 #(.INIT(P0)) u0 (.I0(x[0]),.I1(x[1]),.I2(x[2]),.I3(x[3]),.I4(x[4]),.I5(x[5]),.O(o0));
    LUT6 #(.INIT(P1)) u1 (.I0(x[0]),.I1(x[1]),.I2(x[2]),.I3(x[3]),.I4(x[4]),.I5(x[5]),.O(o1));
    LUT6 #(.INIT(P2)) u2 (.I0(x[0]),.I1(x[1]),.I2(x[2]),.I3(x[3]),.I4(x[4]),.I5(x[5]),.O(o2));
    always @* begin
        assert(o0 == P0[x]);
        assert(o1 == P1[x]);
        assert(o2 == P2[x]);
    end
endmodule