module miter (input [31:10] prop, input [31:10] gen, input cin);
    wire [31:10] p_g, p_d;
    gold_top u_g (.prop(prop), .gen(gen), .cin(cin), .product(p_g));
    gate_top u_d (.prop(prop), .gen(gen), .cin(cin), .product(p_d));
    always @* begin
        assert(p_g == p_d);
    end
endmodule
