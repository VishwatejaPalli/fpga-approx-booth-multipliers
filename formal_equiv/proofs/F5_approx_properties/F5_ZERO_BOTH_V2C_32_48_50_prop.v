module prop_harness (input [31:0] a, input [31:0] b);
    wire [63:0] product;
    top dut (.a(a), .b(b), .product(product));
    always @* begin
        assume(a == 32'd0 && b == 32'd0);
        assert(product == 64'd0);
    end
endmodule
