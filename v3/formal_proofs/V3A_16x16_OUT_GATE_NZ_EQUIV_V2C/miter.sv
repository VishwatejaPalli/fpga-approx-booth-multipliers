module miter(input wire [15:0] a, input wire [15:0] b);
  wire [31:0] p_v3, p_v2c;
  v3_top  u_v3 (.a(a), .b(b), .product(p_v3));
  v2c_top u_v2c(.a(a), .b(b), .product(p_v2c));
  always @(*) begin
    if (a != 16'd0) assert(p_v3 == p_v2c);
  end
endmodule
