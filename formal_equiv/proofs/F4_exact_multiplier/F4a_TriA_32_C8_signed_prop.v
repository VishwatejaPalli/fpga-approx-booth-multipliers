module prop_harness (input signed [31:0] a);
    wire [32:0] tri_a;
    Triple_A_Generation u (.a(a), .tri_a(tri_a));
    wire signed [33:0] ref3 = {{2{a[31]}}, a} + {{1{a[31]}}, a, 1'b0};
    always @* assert(tri_a == ref3[32:0]);
endmodule
