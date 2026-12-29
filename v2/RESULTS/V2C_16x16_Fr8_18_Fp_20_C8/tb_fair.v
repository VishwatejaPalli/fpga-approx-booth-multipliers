`timescale 1ns / 1ps
module tb_fair;
    localparam integer N = 20000;
    reg [15:0] mul_A, mul_B;
    reg [31:0] vecs [0:N-1];
    wire [31:0] result;
    integer i, fd;
    top dut (.a(mul_A), .b(mul_B), .product(result));
    initial begin
        mul_A = 0; mul_B = 0;
        $readmemh("fair_saif_16bit_20k.txt", vecs);
        fd = $fopen("V2C_16x16_Fr8_18_Fp_20_C8_sim_20k.csv", "w");
        for (i = 0; i < N; i = i + 1) begin
            mul_A = vecs[i][31:16];
            mul_B = vecs[i][15:0];
            #10;
            $fwrite(fd, "%04h,%04h,%08h\n", mul_A, mul_B, result);
        end
        $fclose(fd);
        $display("FAIR_SIM_DONE: %0d independent pairs", N);
        $finish;
    end
endmodule
