`timescale 1ns / 1ps
module tb_top;
    reg  [15:0] mul_A, mul_B;
    reg  [15:0] temp [0:999];
    wire [31:0] result;
    integer i, j, fp;

    top dut (.a(mul_A), .b(mul_B), .product(result));

    initial begin
        mul_A = { 16 {1'b0} };
        mul_B = { 16 {1'b0} };
        fp = $fopen("sim_results.csv", "w");
        if (fp == 0) begin
            $display("ERROR: cannot open sim_results.csv");
            $finish;
        end
        $readmemb("random_signed_16bit_numbers.txt", temp);
        for (i = 0; i < 1000; i = i + 1) begin
            mul_A = temp[i];
            for (j = 0; j < 1000; j = j + 1) begin
                mul_B = temp[j];
                #10;
                $fdisplay(fp, "%h,%h,%h", mul_A, mul_B, result);
            end
        end
        $fclose(fp);
        $display("SIM_DONE: 1000000 input pairs; result file sim_results.csv");
        $finish;
    end
endmodule
