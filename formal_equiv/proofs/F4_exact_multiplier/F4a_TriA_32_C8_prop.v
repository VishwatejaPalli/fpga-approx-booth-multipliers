module prop_harness (input [31:0] a);
    wire [32:0] tri_a;
    Triple_A_Generation u (.a(a), .tri_a(tri_a));
    wire [33:0] ref3 = {2'b00, a} + {1'b0, a, 1'b0};
    always @* begin
        assert(tri_a == ref3[32:0]);
    end
endmodule
