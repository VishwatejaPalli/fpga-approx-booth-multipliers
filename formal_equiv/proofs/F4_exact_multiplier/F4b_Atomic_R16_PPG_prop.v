module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire signed [31:0] product;
    wire signed [19:0] pp0, pp1, pp2, pp3, pp4;
    wire [31:0] r0, r1, r2, r3, r4, s0, c0, s1, c1, s2, c2;
    R16_Booth_16x16 dut (
        .a(a), .b(b), .product(product),
        .obs_pp0(pp0), .obs_pp1(pp1), .obs_pp2(pp2), .obs_pp3(pp3), .obs_pp4(pp4),
        .obs_r0(r0), .obs_r1(r1), .obs_r2(r2), .obs_r3(r3), .obs_r4(r4),
        .obs_s0(s0), .obs_c0(c0), .obs_s1(s1), .obs_c1(c1), .obs_s2(s2), .obs_c2(c2)
    );
    wire signed [19:0] ae = {{4{a[15]}}, a};
    // Independent shift-add definitions for 0..8 * a (proves all case entries without bit-blasted multiplier!)
    function automatic signed [19:0] mul_small(input signed [19:0] x, input signed [4:0] k);
        begin
            case (k)
                -5'sd8: mul_small = -(x <<< 3);
                -5'sd7: mul_small = -((x <<< 3) - x);
                -5'sd6: mul_small = -((x <<< 2) + (x <<< 1));
                -5'sd5: mul_small = -((x <<< 2) + x);
                -5'sd4: mul_small = -(x <<< 2);
                -5'sd3: mul_small = -((x <<< 1) + x);
                -5'sd2: mul_small = -(x <<< 1);
                -5'sd1: mul_small = -x;
                 5'sd0: mul_small = 20'sd0;
                 5'sd1: mul_small = x;
                 5'sd2: mul_small = x <<< 1;
                 5'sd3: mul_small = (x <<< 1) + x;
                 5'sd4: mul_small = x <<< 2;
                 5'sd5: mul_small = (x <<< 2) + x;
                 5'sd6: mul_small = (x <<< 2) + (x <<< 1);
                 5'sd7: mul_small = (x <<< 3) - x;
                 5'sd8: mul_small = x <<< 3;
                default: mul_small = 20'sd0;
            endcase
        end
    endfunction
    wire [4:0] w0 = {b[3:0], 1'b0};
    wire signed [4:0] d0 = -8*w0[4] + 4*w0[3] + 2*w0[2] + w0[1] + w0[0];
    wire signed [4:0] d1 = -4*b[6]  + 2*b[5]  + b[4]    + b[3];
    wire signed [4:0] d2 = -4*b[9]  + 2*b[8]  + b[7]    + b[6];
    wire signed [4:0] d3 = -4*b[12] + 2*b[11] + b[10]   + b[9];
    wire signed [4:0] d4 = -4*b[15] + 2*b[14] + b[13]   + b[12];
    always @* begin
        assert(pp0 == mul_small(ae, d0));
        assert(pp1 == mul_small(ae, d1));
        assert(pp2 == mul_small(ae, d2));
        assert(pp3 == mul_small(ae, d3));
        assert(pp4 == mul_small(ae, d4));
    end
endmodule
