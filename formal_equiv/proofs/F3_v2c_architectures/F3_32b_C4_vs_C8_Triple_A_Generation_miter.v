module miter (input [31:0] a);
    wire [32:0] p_g, p_d;
    gold_top u_g (.a(a), .tri_a(p_g));
    gate_top u_d (.a(a), .tri_a(p_d));
    always @* begin
        assert(p_g == p_d);
    end
endmodule
