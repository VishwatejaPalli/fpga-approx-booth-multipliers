module prop_harness (input [15:0] a, input [15:0] b);
    wire [31:0] product;
    BaughWooley_16x16 dut (.a(a), .b(b), .product(product));
    wire [31:0] row_sum = dut.rows[0] + dut.rows[1] + dut.rows[2] + dut.rows[3]
                        + dut.rows[4] + dut.rows[5] + dut.rows[6] + dut.rows[7]
                        + dut.rows[8] + dut.rows[9] + dut.rows[10] + dut.rows[11]
                        + dut.rows[12] + dut.rows[13] + dut.rows[14] + dut.rows[15]
                        + dut.bias;
    always @* begin
        assert(dut.product == row_sum);
    end
endmodule
