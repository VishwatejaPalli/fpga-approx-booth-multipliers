module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product, bias;
    wire [511:0] rf;
    wire [31:0] l1s0,l1c0,l1s1,l1c1,l1s2,l1c2,l1s3,l1c3,l1s4,l1c4,l2s0,l2c0,l2s1,l2c1,l2s2,l2c2,l2s3,l2c3,l3s0,l3c0,l3s1,l3c1,l4s0,l4c0,l4s1,l4c1,l5s0,l5c0,l6s0,l6c0;
    BaughWooley_16x16 dut (
        .a(a), .b(b), .product(product), .obs_rows(rf), .obs_bias(bias),
        .o_l1s0(l1s0),.o_l1c0(l1c0),.o_l1s1(l1s1),.o_l1c1(l1c1),.o_l1s2(l1s2),.o_l1c2(l1c2),.o_l1s3(l1s3),.o_l1c3(l1c3),.o_l1s4(l1s4),.o_l1c4(l1c4),
        .o_l2s0(l2s0),.o_l2c0(l2c0),.o_l2s1(l2s1),.o_l2c1(l2c1),.o_l2s2(l2s2),.o_l2c2(l2c2),.o_l2s3(l2s3),.o_l2c3(l2c3),
        .o_l3s0(l3s0),.o_l3c0(l3c0),.o_l3s1(l3s1),.o_l3c1(l3c1),
        .o_l4s0(l4s0),.o_l4c0(l4c0),.o_l4s1(l4s1),.o_l4c1(l4c1),
        .o_l5s0(l5s0),.o_l5c0(l5c0),.o_l6s0(l6s0),.o_l6c0(l6c0)
    );
    genvar i;
    generate
        for (i = 0; i < 15; i = i + 1) begin : g_chk
            // Signed row term: b[i] * a = b[i] * (sum_{j<15} a[j]*2^j - a[15]*2^15)
            // BW stores ~(a[15]&b[i]) at bit 15 => adds +2^15 relative to signed row!
            wire [31:0] r_bw = rf[32*i +: 32];
            wire signed [31:0] r_sg = (b[i] ? {{16{a[15]}}, a} : 32'sd0) <<< i;
            always @* assert(r_bw == (r_sg + (32'd1 << (15 + i))));
        end
    endgenerate
    // Row 15: BW stores ~(a[14:0]&b[15]) + (a[15]&b[15])*2^15 => adds +(2^15 - 1)*2^15 relative to -b[15]*a*2^15
    wire [31:0] r15_bw = rf[32*15 +: 32];
    wire signed [31:0] r15_sg = (b[15] ? (-{{16{a[15]}}, a}) : 32'sd0) <<< 15;
    // Constant sum check mod 2^32: sum_{i=0}^{14} 2^(15+i) + (2^15-1)*2^15 + 0x80010000 === 0 (mod 2^32)
    wire [31:0] c_sum = 32'h3FFF8000 + 32'h3FFF8000 + 32'h80010000;
    always @* begin
        assert(r15_bw == (r15_sg + 32'h3FFF8000));
        assert(bias == 32'h80010000);
        assert(c_sum == 32'd0);
    end
endmodule
