module prop_harness (input [15:0] a, input [15:0] b);
    wire [31:0] product, bias;
    wire [511:0] rf;
    wire [31:0] l1s0,l1c0,l1s1,l1c1,l1s2,l1c2,l1s3,l1c3,l1s4,l1c4;
    wire [31:0] l2s0,l2c0,l2s1,l2c1,l2s2,l2c2,l2s3,l2c3;
    wire [31:0] l3s0,l3c0,l3s1,l3c1,l4s0,l4c0,l4s1,l4c1,l5s0,l5c0,l6s0,l6c0;
    BaughWooley_16x16 dut (
        .a(a), .b(b), .product(product), .obs_rows(rf), .obs_bias(bias),
        .o_l1s0(l1s0),.o_l1c0(l1c0),.o_l1s1(l1s1),.o_l1c1(l1c1),.o_l1s2(l1s2),.o_l1c2(l1c2),.o_l1s3(l1s3),.o_l1c3(l1c3),.o_l1s4(l1s4),.o_l1c4(l1c4),
        .o_l2s0(l2s0),.o_l2c0(l2c0),.o_l2s1(l2s1),.o_l2c1(l2c1),.o_l2s2(l2s2),.o_l2c2(l2c2),.o_l2s3(l2s3),.o_l2c3(l2c3),
        .o_l3s0(l3s0),.o_l3c0(l3c0),.o_l3s1(l3s1),.o_l3c1(l3c1),
        .o_l4s0(l4s0),.o_l4c0(l4c0),.o_l4s1(l4s1),.o_l4c1(l4c1),
        .o_l5s0(l5s0),.o_l5c0(l5c0),.o_l6s0(l6s0),.o_l6c0(l6c0)
    );
    wire [31:0] r [0:15];
    genvar i; generate for (i=0;i<16;i=i+1) begin: gr assign r[i]=rf[32*i+:32]; end endgenerate
    always @* begin
        // All 15 individual 3:2 CSA identities + final CPA:
        assert(l1s0+l1c0 == r[0]+r[1]+r[2]);
        assert(l1s1+l1c1 == r[3]+r[4]+r[5]);
        assert(l1s2+l1c2 == r[6]+r[7]+r[8]);
        assert(l1s3+l1c3 == r[9]+r[10]+r[11]);
        assert(l1s4+l1c4 == r[12]+r[13]+r[14]);
        assert(l2s0+l2c0 == l1s0+l1c0+l1s1);
        assert(l2s1+l2c1 == l1c1+l1s2+l1c2);
        assert(l2s2+l2c2 == l1s3+l1c3+l1s4);
        assert(l2s3+l2c3 == l1c4+r[15]+bias);
        assert(l3s0+l3c0 == l2s0+l2c0+l2s1);
        assert(l3s1+l3c1 == l2c1+l2s2+l2c2);
        assert(l4s0+l4c0 == l3s0+l3c0+l3s1);
        assert(l4s1+l4c1 == l3c1+l2s3+l2c3);
        assert(l5s0+l5c0 == l4s0+l4c0+l4s1);
        assert(l6s0+l6c0 == l5s0+l5c0+l4c1);
        assert(product   == l6s0+l6c0);
    end
endmodule
