module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product;
    R16_Booth_16x16 dut (.a(a), .b(b), .product(product));
    wire [4:0] w0 = {b[3:0], 1'b0};
    wire signed [4:0] d0 = -8*w0[4] + 4*w0[3] + 2*w0[2] + w0[1] + w0[0];
    wire signed [3:0] d1 = -4*b[6]  + 2*b[5]  + b[4]    + b[3];
    wire signed [3:0] d2 = -4*b[9]  + 2*b[8]  + b[7]    + b[6];
    wire signed [3:0] d3 = -4*b[12] + 2*b[11] + b[10]   + b[9];
    wire signed [3:0] d4 = -4*b[15] + 2*b[14] + b[13]   + b[12];
    wire signed [31:0] ae = {{16{a[15]}}, a};
    // Verify Booth digit decomposition sums exactly to b AND CSA tree preserves 5-row sum
    wire signed [15:0] b_rec = d0 + (d1 <<< 4) + (d2 <<< 7) + (d3 <<< 10) + (d4 <<< 13);
    always @* begin
        assert(b_rec == b);
        assert((dut.s0 + dut.c0) == (dut.r0 + dut.r1 + dut.r2));
        assert((dut.s1 + dut.c1) == (dut.s0 + dut.c0 + dut.r3));
        assert((dut.s2 + dut.c2) == (dut.s1 + dut.c1 + dut.r4));
        assert(dut.product == (dut.r0 + dut.r1 + dut.r2 + dut.r3 + dut.r4));
    end
endmodule
