#!/usr/bin/env python3
"""Generate deterministic corner-case vectors (16-bit and 32-bit) and Verilog testbenches."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TB_DIR = ROOT / 'v1_baseline' / 'TESTBENCH' / 'corner_cases'
TB_DIR.mkdir(parents=True, exist_ok=True)


def to_u(v, bits):
    return v & ((1 << bits) - 1)


def generate_pairs(bits):
    hi = (1 << (bits - 1)) - 1
    lo = -(1 << (bits - 1))
    alt1 = int('01' * (bits // 2), 2)
    alt2 = int('10' * (bits // 2), 2)
    # Convert alt patterns to signed
    alt1_s = alt1 - (1 << bits) if alt1 & (1 << (bits - 1)) else alt1
    alt2_s = alt2 - (1 << bits) if alt2 & (1 << (bits - 1)) else alt2

    vals = [
        0, 1, -1, 2, -2, 3, -3,
        hi, lo, hi - 1, lo + 1,
        alt1_s, alt2_s,
    ]
    # Values around powers of two
    for k in range(2, bits - 1):
        p = 1 << k
        for x in (p - 1, p, p + 1, -p + 1, -p, -p - 1):
            if lo <= x <= hi:
                vals.append(x)
    # Long runs of 0s and 1s
    for k in range(1, bits - 1):
        vals.append((1 << k) - 1)
        vals.append(-((1 << k) - 1))
        vals.append(to_u(~((1 << k) - 1), bits) - (1 << bits))

    # Deduplicate preserving order
    seen = set()
    uniq = []
    for v in vals:
        if lo <= v <= hi and v not in seen:
            seen.add(v)
            uniq.append(v)

    # Explicit required edge pairs first, then cross-product of key values
    pairs = [
        (0, 0), (0, hi), (0, lo), (hi, 0), (lo, 0),
        (1, -1), (-1, 1), (-1, -1),
        (hi, -1), (-1, hi), (lo, 1), (1, lo), (lo, -1), (-1, lo),
        (hi, hi), (lo, lo), (hi, lo), (lo, hi),
        (alt1_s, alt2_s), (alt1_s, alt1_s), (alt2_s, alt2_s),
    ]
    pair_set = set(pairs)
    for a in uniq:
        for b in uniq:
            if (a, b) not in pair_set:
                pairs.append((a, b))
                pair_set.add((a, b))
    return pairs


def write_suite(bits):
    pairs = generate_pairs(bits)
    w2 = 2 * bits
    hex_w = bits // 4
    vec_file = TB_DIR / f'corner_{bits}bit_pairs.txt'
    with vec_file.open('w') as f:
        for a, b in pairs:
            f.write(f'{to_u(a, bits):0{hex_w}x}_{to_u(b, bits):0{hex_w}x}\n')

    tb = f"""`timescale 1ns / 1ps
module tb_corner;
    localparam integer N = {len(pairs)};
    reg [{bits-1}:0] mul_A, mul_B;
    reg [{w2-1}:0] vecs [0:N-1];
    wire [{w2-1}:0] result;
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
        $readmemh("corner_{bits}bit_pairs.txt", vecs);
        for (i = 0; i < N; i = i + 1) begin
            mul_A = vecs[i][{w2-1}:{bits}];
            mul_B = vecs[i][{bits-1}:0];
            #10;
            $fdisplay(fp, "%h,%h,%h", mul_A, mul_B, result);
        end
        $fclose(fp);
        $display("CORNER_DONE: %0d pairs", N);
        $finish;
    end
endmodule
"""
    (TB_DIR / f'tb_corner_{bits}bit.v').write_text(tb, encoding='utf-8')
    print(f'{bits}-bit corner suite: {len(pairs)} deterministic pairs -> {vec_file}')


if __name__ == '__main__':
    write_suite(16)
    write_suite(32)
    # Also write a special 32x32 F=49 top.v wrapper for boundary verification
    top_f49 = """`timescale 1ns / 1ps
module top(
    input wire [31:0] a,
    input wire [31:0] b,
    output wire [63:0] product
);
    Approxi_Multi #(.approximate_bit(10'd49)) ABM (
        .a(a), .b(b), .product(product)
    );
endmodule
"""
    (TB_DIR / 'top_32x32_F49.v').write_text(top_f49, encoding='utf-8')
