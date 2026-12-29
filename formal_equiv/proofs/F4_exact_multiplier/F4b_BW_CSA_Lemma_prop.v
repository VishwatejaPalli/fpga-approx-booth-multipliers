module prop_harness (input [31:0] x, input [31:0] y, input [31:0] z);
    wire [31:0] s = x ^ y ^ z;
    wire [31:0] c = ((x & y) | (y & z) | (x & z)) << 1;
    always @* assert((s + c) == (x + y + z));
endmodule
