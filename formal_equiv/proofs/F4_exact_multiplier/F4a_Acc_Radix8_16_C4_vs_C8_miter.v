module miter (input [2:0] a, input [3:0] b, input x3, input x4, input tri_a);
    wire p_g, p_d;
    gold_top u_g (.a(a), .b(b), .x3(x3), .x4(x4), .tri_a(tri_a), .pp(p_g));
    gate_top u_d (.a(a), .b(b), .x3(x3), .x4(x4), .tri_a(tri_a), .pp(p_d));
    always @* assert(p_g == p_d);
endmodule
