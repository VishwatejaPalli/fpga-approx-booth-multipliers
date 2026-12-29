module miter (input [63:14] prop, input [63:14] gen, input cin);
    wire [63:14] p_g, p_d;
    gold_top u_g (.prop(prop), .gen(gen), .cin(cin), .product(p_g));
    gate_top u_d (.prop(prop), .gen(gen), .cin(cin), .product(p_d));
    always @* begin
        assert(p_g == p_d);
    end
endmodule
