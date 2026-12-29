module miter (input clk, input [15:0] a, input [15:0] b);
    wire [31:0] p_g, p_d;
    gold_top u_g (.a(a), .b(b), .product(p_g));
    gate_top u_d (.clk(clk), .a(a), .b(b), .product(p_d));
    reg [31:0] g_d1, g_d2;
    reg [2:0] cyc = 0;
    always @(posedge clk) begin
        g_d1 <= p_g;
        g_d2 <= g_d1;
        if (cyc < 3'd4) cyc <= cyc + 3'd1;
        if (cyc >= 3'd2) assert(p_d == g_d2);
    end
endmodule
