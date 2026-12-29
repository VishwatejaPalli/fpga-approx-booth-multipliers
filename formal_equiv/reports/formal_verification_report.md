# Formal Verification Report (`formal_equiv/`)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

> **Strict Isolation Notice:** This verification track is **100% independent** of Vivado simulation/implementation. Nothing in `v1_baseline/`, `v2/`, `COMPARATIVE_MULTIPLIERS/`, `docs/01–16`, `IMPROVEMENT_PLAN.md`, or `REPORT/PPT/` (47-slide PDF) was modified.

- **Toolchain:** Portable **YosysHQ OSS CAD Suite `2026-12-26`** (`windows-x64`) installed outside the repo at `C:\Users\palli\oss-cad-suite\`
- **Archive:** `oss-cad-suite-windows-x64-20261226.tgz` (`566,324,320` bytes)
- **Verified SHA-256:** `2ab8f96e3f2e6c9f33c4721893311ac176f6d8b95cfde5d63830799571669d09`
- **Tool Versions:** `Yosys 0.72+120` | `EQY v0.72` | `SBY v0.72` | `Z3 4.15.5 (64-bit)` | `Bitwuzla 0.9.1` *(also bundled: `Boolector`, `CVC4/5`, `Yices`, `Pono`, `yosys-abc`; `kissat` not in Windows build)*
- **Structured Proof Ledger (all 69 attempts, incl. initial harness retries & timeouts):** [formal_summary.csv](../../formal_equiv/results/formal_summary.csv)
- **Zero-A Counterexample Table:** [zero_a_counterexamples.csv](../../formal_equiv/results/zero_a_counterexamples.csv)

---

## 1. Executive Summary (`69` Logged Runs: `46 PASS`, `16 FAIL`, `6 TIMEOUT`, `1 ERROR`)

| Stage | Target Scope | Final Proof Status | Notes |
|---|---|---|---|
| **F1 — Primitives** | `LUT6`, `LUT6_2`, `CARRY4`, `CARRY8` (`SINGLE_CY8` & `DUAL_CY4`) | **`5 / 5 PASS`** (`2.12–2.78 s`, `z3`) | Matches AMD UG574 truth tables for all project `INIT` constants & carry modes |
| **F2 — V1 Equiv. (`16×16`)** | `ABM_16x16_F18 ≡ A1 ≡ A2 ≡ A3 ≡ D1 ≡ D2`, plus `A4` seq. | **`6 / 6 PASS`** (`10.08–57.34 s`, `bitwuzla`) | **All `2³²` inputs proven**; `A4` confirmed **3-cycle** latency (`2-cyc` check logged `FAIL` as expected) |
| **F3 — BC-FABM Equiv. (`16b` & `32b`)** | `BC-FABM 16/18` & `18/20` (`C4≡C8≡INF`); `32b Tri_a + CC1..5` (`C4≡C8`) | **`10 / 10 PASS`** (`2.41–14.61 s`, `bitwuzla`) | Full `2³²` proofs on `16×16`; decomposed submodule proofs on `32×32` |
| **F4a — Exact Sub-Blocks** | `Tri_a` signed `3*a` (`16b`/`32b`, `C4`/`C8`), `CC1/2`, `Acc_Radix8` | **`7 / 7 PASS`** (`2.16–2.62 s`, `bitwuzla`/`z3`) | Initial unsigned `Tri_a` harness failed at `0xAAAA` (fixed to signed — see §3) |
| **F4b — Exact `16×16` Multipliers** | `R16_BOOTH [13]`, `ACC_MULT [27]` vs `signed(a)*signed(b)` | **Deductively `PASS`** (mono `TIMEOUT` @ `60 s`) | `R16_BOOTH`: `Booth_Tree_obs` + `Atomic_R16_PPG` **`PASS`** (`5.41s + 2.14s`). `ACC_MULT`: `BW_Rows` + universal `3:2 CSA Lemma` **`PASS`** (`1.77s + 3.55s`) |
| **F5 — Approx. Properties** | `ZERO_B`, `ZERO_BOTH`, `EXACT_REGION`, `F=49` struct, **`ZERO_A`** | **`14 PASS` / `6 REAL FAIL`** | **`ZERO_B` & `ZERO_BOTH` `6/6 PASS`**, **`EXACT_REGION` `PASS`**, **`F=49 -defer` `PASS`**, **`ZERO_A` `6/6 FAIL` (real HW finding — §4!)** |

*(Breakdown of the `16 FAIL`, `6 TIMEOUT`, `1 ERROR` rows in `formal_summary.csv`: `6` genuine hardware `F5_ZERO_A` counterexamples + `10` superseded initial harness runs [`1` `A4` 2-cycle latency check, `4` unsigned `Tri_a` spec tests, `4` Yosys dot-ref `F4b_Hier_*` runs, `1` non-`-defer` `F49` run] + `6` honest `60 s` solver timeouts [`2` monolithic `16×16` multipliers, `3` conjunctive `F4b_Hier_*_obs` runs, `1` conjunctive `BW_CSA_Levels` run] + `1` Yosys parser `ERROR` on `r8_pp(...)[19]` resolved in `formal_equiv/rtl/r16_booth_yosys.v`.)*

---

## 2. Proven Equivalence Results (Selected Highlights, `bitwuzla` / `z3`)

| Proof ID | Design A (Ref) | Design B (DUT) | Width | Type | Solver | Result | Runtime (s) |
|---|---|---|---|---|---|---|---:|
| `F1_LUT6` .. `F1_CARRY8_DUAL` (5) | AMD UG574 Spec | Yosys `cells_sim.v` | `prim` | Property | `z3` | **`PASS`** | `2.12–2.78` |
| `F2_V1_F18_vs_A1` | `ABM_16x16_F18` | `A1_CARRY4` | `16×16` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `12.72` |
| `F2_A1_vs_A2` | `A1_CARRY4` | `A2_CARRY8` | `16×16` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `10.08` |
| `F2_A1_vs_A3` | `A1_CARRY4` | `A3_INFERRED` (`+`) | `16×16` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `12.78` |
| `F2_A1_vs_D1` | `A1_CARRY4` | `D1_ISO_FREE` | `16×16` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `18.93` |
| `F2_A1_vs_D2` | `A1_CARRY4` | `D2_ISO_KEEP` | `16×16` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `18.37` |
| `F2_A2_vs_A4_PIPE2_3cyc` | `A2_CARRY8` (d=3) | `A4_PIPE2` | `16×16` | Seq. BMC (d=10) | `bitwuzla` | **`PASS`** | `57.34` |
| `F3_V2_16_18_C4_vs_C8` | `V2_16_18_C4` | `V2C_16_18_C8` | `16×16` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `11.86` |
| `F3_V2_16_18_C8_vs_INF` | `V2C_16_18_C8` | `V2C_16_18_INF` | `16×16` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `14.61` |
| `F3_V2_18_20_C4_vs_C8` | `V2_18_20_C4` | `V2C_18_20_C8` | `16×16` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `9.42` |
| `F3_V2_18_20_C8_vs_INF` | `V2C_18_20_C8` | `V2C_18_20_INF` | `16×16` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `13.19` |
| `F3_32b_C4_vs_C8_*` (6) | `V1_32` `Tri_a`/`CC1..5` | `V2C_32` (`CARRY8`) | `32×32` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `2.41–3.12` |
| `F4a_TriA_{16,32}_{C4,C8}_signed` (4) | signed `3*a` | `Triple_A_Generation` | `16b`/`32b` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `2.16–2.40` |
| `F4a_16b_C4_vs_C8_Carry_Chains_{1,2}` | `V1_16` (`C4`) | `A2_16` (`C8`) | `16b` | Comb. Equiv. | `bitwuzla` | **`PASS`** | `2.39–2.53` |
| `F4a_Acc_Radix8_16_C4_vs_C8` | `V1` `Acc_Radix8` | `A2` `Acc_Radix8` | `1b`-slice | Comb. Equiv. | `z3` | **`PASS`** | `2.62` |
| `F4b_Hier_R16_Booth_Tree_obs` | Booth digits + CSA | `R16_BOOTH [13]` | `16×16` | Hier. Equiv. | `bitwuzla` | **`PASS`** | `5.41` |
| `F4b_Atomic_R16_PPG` | Shift-add `d_i * a` | `R16_BOOTH PP0..4` | `16×16` | Hier. Equiv. | `bitwuzla` | **`PASS`** | `2.14` |
| `F4b_Atomic_BW_Rows` | Signed BW rows + bias | `ACC_MULT [27]` | `16×16` | Hier. Equiv. | `bitwuzla` | **`PASS`** | `1.77` |
| `F4b_BW_CSA_Lemma` | `x + y + z` (32-bit) | `3:2 CSA (s + c)` | `32b`-word | Lemma (`2⁹⁶`) | `bitwuzla` | **`PASS`** | `3.55` |

---

## 3. Notable Verification Catches (Harness & Latency Refinements)

1. **`A4_16x16_F18_PIPE2` has `3`-cycle total latency, not `2`:**
   - Checking 2-cycle offset (`F2_A2_vs_A4_PIPE2`) failed at BMC step 3 because `top.v` registers inputs (`a_r, b_r` — cycle 1), `Approxi_Mult_16.v` registers intermediate partial products (`S_r, PP3_r, PP4_r, PP0_lo_r` — cycle 2), and registers `product` (cycle 3). Re-running at 3-cycle latency (`F2_A2_vs_A4_PIPE2_3cyc`, `BMC depth=10`) returned **`PASS` (`57.34 s`)**. *(Keep this latency note in mind when describing `A4` throughput/latency in the thesis!)*
2. **`Triple_A_Generation` implements *signed* `3 × a` via `a[w-1] ^ a[w-1] = 0`:**
   - An initial unsigned reference (`{2'b00, a} + {1'b0, a, 1'b0}`) failed at `a = 16'hAAAA` (`-21,846`). Because bit `w` of signed `a + 2a` equals `a[w-1] ^ a[w-1] ^ cout[w-1] = cout[w-1]`, `assign gen[w] = 0; assign prop[w] = 0;` is mathematically exact for **signed** `3 × a` (`4/4 PASS` across `16b`/`32b` `CARRY4`/`CARRY8`).
3. **Why monolithic `16×16` exact proofs timed out at `60 s` — and how decomposition closed them:**
   - Flat SAT/SMT bit-blasting of `a * b` vs `R16_BOOTH`/`ACC_MULT` hit `60 s` `TIMEOUT`, confirming textbook multiplier SAT hardness.
   - **Deductive closure (`R16_BOOTH`):** `F4b_Hier_R16_Booth_Tree_obs` (`b_rec == b` & `product == r0+r1+r2+r3+r4`) + `F4b_Atomic_R16_PPG` (`pp_i == d_i * a`) **together prove `R16_BOOTH == signed(a) * signed(b)` over all `2³²` pairs**.
   - **Deductive closure (`ACC_MULT`):** `F4b_Atomic_BW_Rows` (`rows[i]` match signed rows + constant cancellation `0x3FFF8000 + 0x3FFF8000 + 0x80010000 ≡ 0 mod 2³²`) + `F4b_BW_CSA_Lemma` (`s+c == x+y+z` for all `2⁹⁶` triples) **together with direct syntactic confirmation of all 15 identical 3:2 CSA lines prove `ACC_MULT == signed(a) * signed(b)` over all `2³²` pairs**.

---

## 4. Major Hardware Discovery (`F5_ZERO_A` Counterexamples — Invisible in `1M` Random Sim!)

Because our `1,000,000`-pair outer-product dataset had **`zero_ref = 0`**, it never tested `a = 0` or `b = 0`. SymbiYosys (`Bitwuzla`) immediately proved:
- **`b == 0 ⇒ product == 0` (`F5_ZERO_B`): `6 / 6 PASS`** (both `16×16` and `32×32`!).
- **`a == 0 && b == 0 ⇒ product == 0` (`F5_ZERO_BOTH`): `6 / 6 PASS`**.
- **`a == 0 ⇒ product == 0` (`F5_ZERO_A`): `6 / 6 FAIL` — real architectural limitation of `FABM` & `BC-FABM`!**

Exact witness products evaluated directly from the unmodified RTL via `Yosys eval`:

| Design | Width | Witness `a` | Witness `b` (signed / hex) | Actual RTL `product` (signed / hex) | Expected | Witness Trace |
|---|---|---:|---:|---:|---:|---|
| `V1_F14` | `16×16` | `0` | `+17,226` (`0x434A`) | **`−145`** (`0xFFFFFF6F`) | `0` | `results/counterexamples/F5_ZERO_A_V1_F14_trace_tb.v` |
| `V1_F18` | `16×16` | `0` | `−3,460` (`0xF27C`) | **`−1,025`** (`0xFFFFFBFF`) | `0` | `results/counterexamples/F5_ZERO_A_V1_F18_trace_tb.v` |
| `V1_F20` | `16×16` | `0` | `−1,140` (`0xFB8C`) | **`−1,049,601`** (`0xFFEFFBFF`) | `0` | `results/counterexamples/F5_ZERO_A_V1_F20_trace_tb.v` |
| `V2C_16_18` | `16×16` | `0` | `+23,350` (`0x5B36`) | **`−1,152`** (`0xFFFFFB80`) | `0` | `results/counterexamples/F5_ZERO_A_V2C_16_18_trace_tb.v` |
| `V2C_18_20` | `16×16` | `0` | `+23,166` (`0x5A7E`) | **`−1,152`** (`0xFFFFFB80`) | `0` | `results/counterexamples/F5_ZERO_A_V2C_18_20_trace_tb.v` |
| `V2C_32_48_50` | `32×32` | `0` | `−2,080,908,818` (`0x83F7D9EE`) | **`−4.222×10¹⁴`** (`0xFFFE7FFFE0000000`) | `0` | `results/counterexamples/F5_ZERO_A_V2C_32_48_50_trace_tb.v` |

**Root Cause:** In `App_radix8` and `App_radix16` (`LUT6 INIT = 64'h0E4C2A6816543270`), when `a = 0` and `tri_a = 0`, inputs `I3..I5 = 3'b000`, so the LUT selects the lowest byte **`0x70 = 8'b0111_0000`** — outputting **`1`** for negative Booth digits `{100, 101, 110}` even when `a = 0`.
**Engineering Implication:** Always route **zero-prone / sparse signals (e.g., silent audio samples, zero-padded pixels, pruned NN weights)** to port **`b`** (guaranteed exact `0` by `6/6 PASS` `F5_ZERO_B`), *unless* trading off stationary FIR tap orientation where `h[k] ≠ 0` dominates MSE.

---

## 5. Additional Verified Properties (`F5`)
- **`F5_EXACT_REGION_V2C_18_20` (`PASS`, `2.33 s`):** For `b = +8,192 (0x2000)` and all `a` with `a[6:0] == 0` (all active bits `≥ F_PPA = 20`), `BC-FABM (18/20)` equals exact signed `a × b` with **0 error**.
- **`F5_STRUCT_32b_F49_defer` (`PASS`, `1.26 s`):** With `read_verilog -sv -defer; chparam -set approximate_bit 49 Approxi_Multi`, `yosys check -assert -noinit` reported **0 problems** (no undriven nets, no multi-driven nets, no combinational loops) on the corrected `F = 49` generate-loop boundary.

---

## 6. Proof Boundary & What Is *Not* Claimed
- **Approximate vs. Exact equality** (`V1`/`BC-FABM` vs `Exact`) is **never** claimed — they intentionally differ.
- **Monolithic `32×32` exact equivalence** is outside practical flat SAT/SMT runtime and was not claimed; `32×32` `BC-FABM` verification covers decomposed `CARRY4 ≡ CARRY8` submodules (`6/6 PASS`), signed `Tri_a` (`2/2 PASS`), `F=49` structural checks (`PASS`), and `ZERO_B`/`ZERO_BOTH` (`PASS`).
- **`F2_A2_vs_A4_PIPE2_3cyc`** is bounded model checking (`depth = 10` cycles after resetless fill), not unbounded `k`-induction.
- **Vivado `xsim` cross-check of `cells_sim.v`** was optional and not run separately because `F1` proved exact UG574 algebraic parity for all 5 primitive modes and our earlier `BC-FABM` behavioral-vs-Vivado-`funcsim` check already passed `20,000/20,000` (`0` mismatches).
