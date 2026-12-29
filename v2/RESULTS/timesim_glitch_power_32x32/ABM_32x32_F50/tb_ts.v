`timescale 1ns / 1ps
module tb_ts;
    localparam integer N = 5000;
    reg [31:0] mul_A = 0, mul_B = 0;
    reg [63:0] vecs [0:N-1];
    wire [63:0] result;
    integer i;
    top dut (.a(mul_A), .b(mul_B), .product(result));
    initial begin
        $readmemh("fair_saif_32bit_5k.txt", vecs);
        // Wait 110 ns for glbl GSR release before starting measured activity window
        #110;
        for (i = 0; i < N; i = i + 1) begin
            mul_A = vecs[i][63:32];
            mul_B = vecs[i][31:0];
            #10;
        end
        $display("TS_SIM_DONE: %0d pairs", N);
        $finish;
    end
endmodule
