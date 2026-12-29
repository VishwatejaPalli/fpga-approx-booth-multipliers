module prop_harness (input [15:0] a, input [15:0] b);
    wire [31:0] product, bias;
    wire [511:0] rf;
    BaughWooley_16x16 dut (.a(a), .b(b), .product(product), .obs_rows_flat(rf), .obs_bias(bias));
    wire [31:0] rsum = rf[31:0]+rf[63:32]+rf[95:64]+rf[127:96]+rf[159:128]+rf[191:160]+rf[223:192]+rf[255:224]
                     + rf[287:256]+rf[319:288]+rf[351:320]+rf[383:352]+rf[415:384]+rf[447:416]+rf[479:448]+rf[511:480]+bias;
    always @* assert(product == rsum);
endmodule
