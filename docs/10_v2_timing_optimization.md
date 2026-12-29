# 10 — Stage 3: Speed, Carry-Chain & Physical Timing Optimization Analysis

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

This report presents controlled post-route timing optimization experiments on **`xcvu065-ffvc1517-3-e`** (Vivado `2026.1`, `100.0%` SAIF net match, `fb = 0`), covering:
1. **`16×16` Carry-chain architecture comparison (`A1` vs `A2` vs `A3`, plus pipelined `A4` separately).**
2. **`32×32 F30` Controlled high-fanout replication & timing-constraint experiments on `b[28]`, `b[25]`, `b[22]`.**
3. **Critical-path structural breakdown** (startpoint, endpoint, logic levels, cell/net delay, routing hops).

---

## 1. `16×16` Carry-Chain Comparison (`A1` / `A2` / `A3` — Combinational)

All three variants implement the exact same `ABM_16x16_F18` mathematical function (verified **`1,000,000 / 1,000,000`** identical for `A1 ≡ A2`, and **`65,536 / 65,536`** exhaustive `Triple_A_Generation` pass for `A3`):

| Experiment | Carry Structure | `LUT` | `CARRY8` | Delay (ns) | Logic Levels | Routes | Zero-Delay Dyn (mW) | PDP (pJ) | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`A1` (`ABM_16x16_F18`)** | Instantiated `CARRY4` (retiled to `CARRY8` by Vivado) | 194 | 8 | 3.553 | 10 | 4 | 3.60 | 12.79 | Baseline |
| **`A2` (`A2_16x16_F18_CARRY8`)** | **Native UltraScale `CARRY8` primitives** | **194** | **8** | **3.553 (0.0%)** | 10 | 4 | **3.50 (−2.8%)** | **12.44 (−2.7%)** | **WIN** (consistently `−0.1 mW` in 3/3 paired runs!) |
| `A3` (`A3_16x16_F18_INFERRED`) | Behavioral inferred `+` carry chains | 219 (+12.9%) | 9 (+1) | **4.598 (+29.4%)** | 12 | 7 | **4.30 (+19.4%)** | **19.77 (+54.6%)** | **REJECT** (destroys LUT-packing!) |

*(Separate architecture — pipelined, not directly compared to combinational delay: `A4_16x16_F18_PIPE2` [2-stage, `clk=3.0 ns`] achieves `192 LUT`, `127 FF`, `8 CARRY8`, `2.456 ns` max stage delay [`7` LL, `3` routes], `WNS = +0.551 ns`, `Fmax = 408.3 MHz`, `17.4 mW @ 333 MHz` [`5.22 mW` @ `100 MHz` equivalent].)*

### Why Native `CARRY8` (`A2`) Wins
- Replacing `2× CARRY4` with `1× CARRY8` (`SINGLE_CY8`) produced a repeatable **`−0.1 mW`** zero-delay dynamic power reduction in **3/3 paired runs** (`A1→A2`: `3.6→3.5 mW`, `V2_18_20→V2C`: `3.4→3.3 mW`, `V2_16_18→V2C`: `3.6→3.5 mW`) with identical LUT and `CARRY8` count.
- Conversely, behavioral inferred `+` (`A3`) breaks Vivado's `LUT6_2` dual-output packing and adds `1` `CARRY8`, `2` logic levels, and `3` routing hops (`+29.4%` delay, `+54.6%` PDP).

---

## 2. `32×32 F30` Controlled High-Fanout Replication & Timing Constraints

Hypothesis tested: in unconstrained OOC routing, `ABM_32x32_F30` reached `5.860 ns` (`L=2.444, R=3.416 ns`) with high-fanout ports `b[28] (100)`, `b[25] (94)`, `b[22] (88)`. We ran **five controlled experiments** (plus V1 baseline) using identical 20,000-pair 32-bit uniform stimulus and **`100.0%` SAIF net annotation (`fb = 0`)**:

| Variant | Constraint / RTL Modification | `LUT` | `C8` | Total Delay (ns) | Logic (ns) | Route (ns) | `LL` | `maxFO` | Dyn Power (mW) | PDP (pJ) | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `ABM_32x32_F30` (V1) | Unconstrained, unmodified RTL | 818 | 31 | 5.860 | 2.444 | 3.416 | 14 | 100 (`b[28]`) | 17.00 | 99.62 | V1 Baseline |
| **`F30_BASE_CONSTR`** | **`set_max_delay 4.5`, unmodified RTL** | **809** | **31** | **4.136 (−29.4%)** | **2.024** | **2.112 (−38.2%)** | 16 | 100 (`b[28]`) | 18.00 | **74.45 (−25.3%)** | **WIN (constraint only)** |
| `F30_PHYSOPT_EXPLORE` | `set_max_delay 4.5` + `phys_opt_design -directive Explore` | 809 | 31 | 4.136 | 2.024 | 2.112 | 16 | 100 (`b[28]`) | 18.00 | 74.45 | Identical (`WNS=+0.364 ns`) |
| `F30_FO24_PHYSOPT` | `-fanout_limit 24` + `set_max_delay 4.5` + `phys_opt -fanout_opt` | 809 | 31 | 4.136 | 2.024 | 2.112 | 16 | 100 (`b[28]`) | 18.00 | 74.45 | No effect on OOC ports |
| `F30_TRUE_REPL_NOCONST` | Slice-aware `9× DONT_TOUCH LUT1` split (`b[22/25/28]`), unconstrained | 827 (+9) | 31 | 5.687 (−3.0%) | 2.512 | 3.175 | 14 | 82 (`b[19]`) | 19.40 (+14.1%) | 110.33 (+10.8%) | **REJECT** |
| `F30_TRUE_REPL_CONSTR` | Slice-aware `9× DONT_TOUCH LUT1` split + `set_max_delay 4.5` | 818 (+9) | 31 | 4.183 (+1.1%) | 2.499 | **1.684** | 14 | 82 (`b[19]`) | **20.10 (+11.7%)** | **84.08 (+12.9%)** | **REJECT** |

Sources: [stage3_true_repl_summary.csv](../v2/RESULTS/stage3_timing_32x32/stage3_true_repl_summary.csv), [F30_BASE_CONSTR_ooc_timing.rpt](../v2/RESULTS/stage3_timing_32x32/F30_BASE_CONSTR/F30_BASE_CONSTR_ooc_timing.rpt), [F30_TRUE_REPL_CONSTR_high_fanout.rpt](../v2/RESULTS/stage3_timing_32x32/F30_TRUE_REPL_CONSTR/F30_TRUE_REPL_CONSTR_high_fanout.rpt).

*(Note: A naive single-bit regex split misses `.b(b[28:25])` / `.b(b[31:28])` slice ports inside `Acc_Radix8` generate loops; `rtl_true_repl3_b` rewrote every single-bit and slice reference explicitly with **`0` unbuffered refs remaining**, lowering `b[28]: 100→62`, `b[25]: 94→59`, `b[22]: 88→56` and shifting global `maxFO` to `b[19] (82)`.)*

---

## 3. Critical-Path Breakdown (`32×32 F30`)

From `F30_BASE_CONSTR_design_analysis.rpt` and `F30_BASE_CONSTR_ooc_timing.rpt`:
- **Startpoint → Endpoint:** `a[1]` (`fo=24`) → `product[61]`
- **Logical path (16 LL, 6 routing hops):**
  `LUT5(a[1]) → CARRY8 ×4 (Tri_a) → tri_a[32] (fo=10, 0.423 ns) → LUT5(App_radix16 PP0[33], 0.329 ns) → LUT6(fast_adder0) → CARRY8 ×2 (Carry_Chains_1) → s1[37] → LUT6(fast_adder1_gen) → CARRY8 ×2 → LUT6 → CARRY8 ×3 (Carry_Chains_5) → product[61]`
- **Key finding — `b[28]`, `b[25]`, `b[22]` are NOT on the critical path!**
  - Unconstrained OOC placement scattered `Tri_a` and `Carry_Chains_1`, inflating routing delay to `3.416 ns` (`5.860 ns` total).
  - Simply specifying **`set_max_delay -from [all_inputs] -to [all_outputs] 4.5`** co-locates `Tri_a` (`SLICE_X107Y220..Y223`) directly beside `Carry_Chains_1` (`SLICE_X106Y225..Y226`), slashing **routing delay by `−38.2%`** (`3.416 → 2.112 ns`), **total delay by `−29.4%`** (`5.860 → 4.136 ns`), and **PDP by `−25.3%`** (`99.62 → 74.45 pJ`) with **zero RTL modification**!
  - Adding `9× DONT_TOUCH LUT1` buffers cut routing slightly (`2.112 → 1.684 ns`), **but** raised logic delay (`2.024 → 2.499 ns`, `+23.5%`), dynamic power (`+11.7%`), and PDP (`+12.9%`) — proving **explicit `LUT1` fanout replication hurts overall efficiency**.

---

## 4. Stage 3 Design Rule for Stage 5 (`32×32 BC-FABM`)

1. **Retain native `CARRY8` primitives** (`4+5+5+5+5+7 = 31 CARRY8` in `32×32 BC-FABM`).
2. **Exclude `LUT1` fanout replication** (`--with-repl` disabled) from `V2C_32x32`.
3. **Methodology transparency:** Keep Stage 5 OOC synthesis **unconstrained** when comparing apples-to-apples against the unconstrained V1 `Exact_32x32` and `ABM_32x32_F30/40/50` baseline, while explicitly noting that timing-driven `set_max_delay 4.5` unlocks an additional `~29%` delay / `~25%` PDP headroom on `32×32` without RTL changes.
