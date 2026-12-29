module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire signed [31:0] product;
    top dut (.a(a), .b(b), .product(product));
    wire signed [31:0] exact = a * b;
    always @* begin
        // b = +8192 (0x2000): only PP4 active with Booth digit +1 (0010); require a[6:0]==0 so all active bits >= F_PPA=20
        assume(b == 16'sh2000 && a[6:0] == 7'd0);
        assert(product == exact);
    end
endmodule
