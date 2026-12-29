module miter (input [55:17] prop, input [55:17] gen, input cin);
    wire [56:17] p_g, p_d;
    gold_top u_g (.prop(prop), .gen(gen), .cin(cin), .product(p_g));
    gate_top u_d (.prop(prop), .gen(gen), .cin(cin), .product(p_d));
    always @* begin
        assert(p_g == p_d);
    end
endmodule
