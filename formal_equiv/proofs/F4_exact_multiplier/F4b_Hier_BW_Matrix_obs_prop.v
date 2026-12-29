module prop_harness (input signed [15:0] a, input signed [15:0] b);
    wire [31:0] product, bias;
    wire [511:0] rf;
    BaughWooley_16x16 dut (.a(a), .b(b), .product(product), .obs_rows_flat(rf), .obs_bias(bias));
    wire [31:0] bw_sum = rf[31:0]+rf[63:32]+rf[95:64]+rf[127:96]+rf[159:128]+rf[191:160]+rf[223:192]+rf[255:224]
                       + rf[287:256]+rf[319:288]+rf[351:320]+rf[383:352]+rf[415:384]+rf[447:416]+rf[479:448]+rf[511:480]+bias;
    wire [31:0] er [0:15];
    genvar i;
    generate
        for (i = 0; i < 15; i = i + 1) begin : ge
            wire signed [16:0] t = b[i] ? {a[15], a} : 17'sd0;
            assign er[i] = ({{15{t[16]}}, t}) << i;
        end
    endgenerate
    wire signed [16:0] t15 = b[15] ? (-$signed({a[15], a})) : 17'sd0;
    assign er[15] = ({{15{t15[16]}}, t15}) << 15;
    wire [31:0] sg_sum = er[0]+er[1]+er[2]+er[3]+er[4]+er[5]+er[6]+er[7]+er[8]+er[9]+er[10]+er[11]+er[12]+er[13]+er[14]+er[15];
    always @* assert(bw_sum == sg_sum);
endmodule
