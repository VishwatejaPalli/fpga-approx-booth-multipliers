module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product;
    R16_Booth_16x16 dut (.a(a), .b(b), .product(product));
    wire [4:0] w0 = {b[3:0], 1'b0};
    wire signed [5:0] d0 = -8*w0[4] + 4*w0[3] + 2*w0[2] + w0[1] + w0[0];
    wire signed [4:0] d1 = -4*b[6]  + 2*b[5]  + b[4]    + b[3];
    wire signed [4:0] d2 = -4*b[9]  + 2*b[8]  + b[7]    + b[6];
    wire signed [4:0] d3 = -4*b[12] + 2*b[11] + b[10]   + b[9];
    wire signed [4:0] d4 = -4*b[15] + 2*b[14] + b[13]   + b[12];
    always @* begin
        assert(dut.pp0_val == ($signed({{4{a[15]}}, a}) * d0));
        assert(dut.pp1_w   == ($signed({{4{a[15]}}, a}) * d1));
        assert(dut.pp2_w   == ($signed({{4{a[15]}}, a}) * d2));
        assert(dut.pp3_w   == ($signed({{4{a[15]}}, a}) * d3));
        assert(dut.pp4_w   == ($signed({{4{a[15]}}, a}) * d4));
    end
endmodule
