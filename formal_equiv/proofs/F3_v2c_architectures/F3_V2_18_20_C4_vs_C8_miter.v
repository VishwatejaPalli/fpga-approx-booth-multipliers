module miter (input [15:0] a, input [15:0] b);
    wire [31:0] p_g, p_d;
    gold_top u_g (.a(a), .b(b), .product(p_g));
    gate_top u_d (.a(a), .b(b), .product(p_d));
    always @* begin
        assert(p_g == p_d);
    end
endmodule
