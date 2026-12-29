module miter (input clk, input [15:0] a, input [15:0] b);
    wire [31:0] p_g, p_d;
    gold_top u_g (.a(a), .b(b), .product(p_g));
    gate_top u_d (.clk(clk), .a(a), .b(b), .product(p_d));
    reg [31:0] g_d1 = 0, g_d2 = 0, g_d3 = 0;
    reg [2:0] cyc = 0;
    always @(posedge clk) begin
        g_d1 <= p_g;
        g_d2 <= g_d1;
        g_d3 <= g_d2;
        if (cyc < 3'd5) cyc <= cyc + 3'd1;
        if (cyc >= 3'd3) assert(p_d == g_d3);
    end
endmodule
