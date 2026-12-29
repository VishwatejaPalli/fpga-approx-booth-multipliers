module prop_harness (input [15:0] a);
    wire [16:0] tri_a;
    Triple_A_Generation u (.a(a), .tri_a(tri_a));
    wire [17:0] ref3 = {2'b00, a} + {1'b0, a, 1'b0};
    always @* begin
        assert(tri_a == ref3[16:0]);
    end
endmodule
