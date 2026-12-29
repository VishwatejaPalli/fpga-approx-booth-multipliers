module prop_harness (input [15:0] a, input [15:0] b);
    wire [31:0] product;
    top dut (.a(a), .b(b), .product(product));
    always @* begin
        assume(b == 16'd0);
        assert(product == 32'd0);
    end
endmodule
