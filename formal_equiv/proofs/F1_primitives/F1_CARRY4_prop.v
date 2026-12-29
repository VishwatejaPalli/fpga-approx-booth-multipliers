module prop_harness (input ci, input cyinit, input [3:0] di, input [3:0] s);
    wire [3:0] co, o;
    CARRY4 u (.CO(co), .O(o), .CI(ci), .CYINIT(cyinit), .DI(di), .S(s));
    wire c0_in = ci | cyinit;
    wire r0 = s[0] ? c0_in : di[0];
    wire r1 = s[1] ? r0    : di[1];
    wire r2 = s[2] ? r1    : di[2];
    wire r3 = s[3] ? r2    : di[3];
    always @* begin
        assert(co == {r3, r2, r1, r0});
        assert(o  == (s ^ {r2, r1, r0, c0_in}));
    end
endmodule