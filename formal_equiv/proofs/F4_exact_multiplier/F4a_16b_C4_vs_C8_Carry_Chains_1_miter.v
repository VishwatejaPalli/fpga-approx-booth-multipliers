module miter (input [26:4] prop, input [26:4] gen, input cin);
    wire [27:4] p_g, p_d;
    gold_top u_g (.prop(prop), .gen(gen), .cin(cin), .product(p_g));
    gate_top u_d (.prop(prop), .gen(gen), .cin(cin), .product(p_d));
    always @* begin
        assert(p_g == p_d);
    end
endmodule
