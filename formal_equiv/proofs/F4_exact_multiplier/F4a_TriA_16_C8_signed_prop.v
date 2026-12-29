module prop_harness (input signed [15:0] a);
    wire [16:0] tri_a;
    Triple_A_Generation u (.a(a), .tri_a(tri_a));
    wire signed [17:0] ref3 = {{2{a[15]}}, a} + {{1{a[15]}}, a, 1'b0};
    always @* assert(tri_a == ref3[16:0]);
endmodule
