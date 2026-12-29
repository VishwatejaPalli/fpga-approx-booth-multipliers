module prop_harness (input [5:0] x);
    wire o5, o6;
    localparam [63:0] P = 64'h6666666688888888; // Triple_A_Generation LUT6_2
    LUT6_2 #(.INIT(P)) u (.I0(x[0]),.I1(x[1]),.I2(x[2]),.I3(x[3]),.I4(x[4]),.I5(x[5]),.O5(o5),.O6(o6));
    always @* begin
        assert(o5 == P[{1'b0, x[4:0]}]);
        assert(o6 == P[x]);
    end
endmodule