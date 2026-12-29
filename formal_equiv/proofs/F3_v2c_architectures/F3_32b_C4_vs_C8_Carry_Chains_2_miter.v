module miter (input [46:8] prop, input [46:8] gen, input cin);
    wire [47:8] p_g, p_d;
    gold_top u_g (.prop(prop), .gen(gen), .cin(cin), .product(p_g));
    gate_top u_d (.prop(prop), .gen(gen), .cin(cin), .product(p_d));
    always @* begin
        assert(p_g == p_d);
    end
endmodule
