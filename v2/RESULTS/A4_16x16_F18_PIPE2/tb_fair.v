`timescale 1ns / 1ps
module tb_fair;
    localparam integer N = 20000;
    reg clk = 0;
    reg [15:0] mul_A = 0, mul_B = 0;
    reg [31:0] vecs [0:N-1];
    wire [31:0] result;
    integer i, fd;
    always #1.500 clk = ~clk;
    top dut (.clk(clk), .a(mul_A), .b(mul_B), .product(result));
    initial begin
        $readmemh("fair_saif_16bit_20k.txt", vecs);
        fd = $fopen("A4_16x16_F18_PIPE2_sim_20k.csv", "w");
        for (i = 0; i < N + 2; i = i + 1) begin
            @(negedge clk);
            if (i < N) begin
                mul_A = vecs[i][31:16];
                mul_B = vecs[i][15:0];
            end else begin
                mul_A = 0; mul_B = 0;
            end
            @(posedge clk);
            #0.1;
            // Latency: a_r/b_r (cycle 0->1) -> S_r (1->2) -> product (2->3 posedge => i=2)
            if (i >= 2) begin
                $fwrite(fd, "%04h,%04h,%08h\n", vecs[i-2][31:16], vecs[i-2][15:0], result);
            end
        end
        $fclose(fd);
        $display("FAIR_SIM_DONE: %0d pipelined pairs", N);
        $finish;
    end
endmodule
