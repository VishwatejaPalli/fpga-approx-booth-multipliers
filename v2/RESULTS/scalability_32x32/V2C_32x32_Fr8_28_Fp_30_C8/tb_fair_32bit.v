`timescale 1ns / 1ps
module tb_fair;
    localparam integer N = 20000;
    reg [31:0] mul_A, mul_B;
    reg [63:0] vecs [0:N-1];
    wire [63:0] result;
    integer i;

    top dut (.a(mul_A), .b(mul_B), .product(result));

    initial begin
        mul_A = 0;
        mul_B = 0;
        $readmemh("fair_saif_32bit_20k.txt", vecs);
        for (i = 0; i < N; i = i + 1) begin
            mul_A = vecs[i][63:32];
            mul_B = vecs[i][31:0];
            #10;
        end
        $display("FAIR_SIM_DONE: %0d independent pairs", N);
        $finish;
    end
endmodule
