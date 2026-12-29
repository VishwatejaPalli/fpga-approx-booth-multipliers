module prop_harness (input ci, input ci_top, input [7:0] di, input [7:0] s);
    wire [7:0] co, o;
    CARRY8 #(.CARRY_TYPE("DUAL_CY4")) u (.CO(co), .O(o), .CI(ci), .CI_TOP(ci_top), .DI(di), .S(s));
    wire [7:0] rc;
    assign rc[0] = s[0] ? ci     : di[0];
    assign rc[1] = s[1] ? rc[0]  : di[1];
    assign rc[2] = s[2] ? rc[1]  : di[2];
    assign rc[3] = s[3] ? rc[2]  : di[3];
    assign rc[4] = s[4] ? ci_top : di[4];
    assign rc[5] = s[5] ? rc[4]  : di[5];
    assign rc[6] = s[6] ? rc[5]  : di[6];
    assign rc[7] = s[7] ? rc[6]  : di[7];
    always @* begin
        assert(co == rc);
        assert(o  == (s ^ {rc[6:4], ci_top, rc[2:0], ci}));
    end
endmodule