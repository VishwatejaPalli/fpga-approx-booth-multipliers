module Triple_A_Generation (
    input [15:0] a,
    output wire [16:0] tri_a
);
    assign tri_a = {a[15], a} + {a, 1'b0};
endmodule
