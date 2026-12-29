module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product;
    BaughWooley_16x16 dut (.a(a), .b(b), .product(product));
    // Verify exact Baugh-Wooley bit-matrix equivalence to standard signed row products:
    //   sum_{i=0}^{14} (rows[i] >> i)[14:0] = a[14:0]*b[i], negated MSB term, bias 0x80010000
    wire [31:0] expected_rows [0:15];
    genvar i;
    generate
        for (i = 0; i < 15; i = i + 1) begin
            wire signed [16:0] term = b[i] ? {a[15], a} : 17'sd0;
            assign expected_rows[i] = ({{15{term[16]}}, term}) << i;
        end
    endgenerate
    wire signed [16:0] term15 = b[15] ? (-$signed({a[15], a})) : 17'sd0;
    assign expected_rows[15] = ({{15{term15[16]}}, term15}) << 15;
    wire [31:0] bw_sum = dut.rows[0]+dut.rows[1]+dut.rows[2]+dut.rows[3]+dut.rows[4]+dut.rows[5]+dut.rows[6]+dut.rows[7]+dut.rows[8]+dut.rows[9]+dut.rows[10]+dut.rows[11]+dut.rows[12]+dut.rows[13]+dut.rows[14]+dut.rows[15]+dut.bias;
    wire [31:0] sg_sum = expected_rows[0]+expected_rows[1]+expected_rows[2]+expected_rows[3]+expected_rows[4]+expected_rows[5]+expected_rows[6]+expected_rows[7]+expected_rows[8]+expected_rows[9]+expected_rows[10]+expected_rows[11]+expected_rows[12]+expected_rows[13]+expected_rows[14]+expected_rows[15];
    always @* assert(bw_sum == sg_sum);
endmodule
