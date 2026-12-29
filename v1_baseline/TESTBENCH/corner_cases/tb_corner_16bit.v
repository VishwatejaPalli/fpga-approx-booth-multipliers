`timescale 1ns / 1ps
module tb_corner;
    localparam integer N = 7921;
    reg [15:0] mul_A, mul_B;
    reg [31:0] vecs [0:N-1];
    wire [31:0] result;
    integer i, fp;

    top dut (.a(mul_A), .b(mul_B), .product(result));

    initial begin
        mul_A = 0;
        mul_B = 0;
        fp = $fopen("corner_results.csv", "w");
        if (fp == 0) begin
            $display("ERROR: cannot open corner_results.csv");
            $finish;
        end
        $readmemh("corner_16bit_pairs.txt", vecs);
        for (i = 0; i < N; i = i + 1) begin
            mul_A = vecs[i][31:16];
            mul_B = vecs[i][15:0];
            #10;
            $fdisplay(fp, "%h,%h,%h", mul_A, mul_B, result);
        end
        $fclose(fp);
        $display("CORNER_DONE: %0d pairs", N);
        $finish;
    end
endmodule
