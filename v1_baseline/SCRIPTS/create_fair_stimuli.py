#!/usr/bin/env python3
"""Generate independent uniform shuffled (A, B) stimulus files (fixed seeds)
for fair SAIF power measurement and V2 train/val/test evaluation.
"""
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'
OUT.mkdir(parents=True, exist_ok=True)


def write_pairs(path: Path, bits: int, count: int, seed: int):
    rng = random.Random(seed)
    mask = (1 << bits) - 1
    hex_w = bits // 4
    with path.open('w') as f:
        for _ in range(count):
            a = rng.randint(0, mask)
            b = rng.randint(0, mask)
            f.write(f'{a:0{hex_w}x}_{b:0{hex_w}x}\n')


def write_tb(bits: int, count: int, vec_name: str, tb_name: str):
    w2 = 2 * bits
    tb = f"""`timescale 1ns / 1ps
module tb_fair;
    localparam integer N = {count};
    reg [{bits-1}:0] mul_A, mul_B;
    reg [{w2-1}:0] vecs [0:N-1];
    wire [{w2-1}:0] result;
    integer i;

    top dut (.a(mul_A), .b(mul_B), .product(result));

    initial begin
        mul_A = 0;
        mul_B = 0;
        $readmemh("{vec_name}", vecs);
        for (i = 0; i < N; i = i + 1) begin
            mul_A = vecs[i][{w2-1}:{bits}];
            mul_B = vecs[i][{bits-1}:0];
            #10;
        end
        $display("FAIR_SIM_DONE: %0d independent pairs", N);
        $finish;
    end
endmodule
"""
    (OUT / tb_name).write_text(tb, encoding='utf-8')


if __name__ == '__main__':
    # 20,000 independent uniform pairs @ 10ns = 200 us (0.35% toggle-rate SE)
    for bits in (16, 32):
        write_pairs(OUT / f'fair_saif_{bits}bit_20k.txt', bits, 20000, seed=20261222 + bits)
        write_tb(bits, 20000, f'fair_saif_{bits}bit_20k.txt', f'tb_fair_{bits}bit.v')
    # Separate train / val / test seeds for V2 compensation experiments (100k pairs each)
    for bits in (16, 32):
        for split, seed in [('train', 101), ('val', 202), ('test', 303)]:
            write_pairs(OUT / f'v2_{split}_{bits}bit_100k.txt', bits, 100000, seed=seed * 100 + bits)
    print(f'Generated fair SAIF stimuli and train/val/test splits in {OUT}')
