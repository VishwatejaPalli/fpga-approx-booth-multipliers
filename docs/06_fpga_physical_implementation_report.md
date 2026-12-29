# Deliverable 6: FPGA Implementation & Physical Feasibility Analysis

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

**Device:** `xcvu065-ffvc1517-3-e` (Virtex UltraScale: `358,080` LUTs, `44,760` `CARRY8`s, `716,160` FFs) | **Tool:** Vivado `2026.1` | **Source Reports:** `docs/data/physical_reports/*` and [fpga_physical_metrics_full.csv](../docs/data/fpga_physical_metrics_full.csv). All 12 representative designs were inspected directly from routed out-of-context checkpoints (`*_ooc_routed.dcp`).

---

## 1. Post-Route Physical Resource, Logic-Depth, Fanout & Congestion Table

| Design | LUT | CLB Slices | CARRY8 | FF | Logic Levels | Routes | HF on Crit. Path | Top-3 High-Fanout Nets (Loads) | Congestion (> L5) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `Exact_16x16` | 264 | 40 | 25 | 0 | 12 | 5 | 2 | `a[3]` (38), `a[1]` (36), `a[14]` (36) | None |
| `ABM_16x16_F14` | 218 | 34 | 8 | 0 | 10 | 5 | 4 | `b[12]` (52), `b[9]` (46), `b[6]` (40) | None |
| `ABM_16x16_F18` (`A1`) | 194 | 33 | 8 | 0 | 10 | 4 | 3 | `b[12]` (44), `b[9]` (38), `b[15]` (32) | None |
| `ABM_16x16_F20` | 183 | 28 | 8 | 0 | 10 | 4 | 2 | `b[12]` (40), `b[9]` (34), `b[15]` (30) | None |
| **`V2C_16x16_Fr8_18_Fp_20_C8`** | **191** | **33** | **8** | **0** | **9** | 5 | 4 | `b[12]` (44), `b[9]` (38), `b[15]` (32) | None |
| **`V2C_16x16_Fr8_16_Fp_18_C8`** | **202** | **31** | **8** | **0** | **10** | 5 | 3 | `b[12]` (48), `b[9]` (42), `b[6]` (36) | None |
| `A3_16x16_F18_INFERRED` | 219 | 34 | 9 | 0 | **12** | **7** | 4 | `b[12]` (44), `b[9]` (38), `b[15]` (32) | None |
| `A4_16x16_F18_PIPE2` *(sep.)* | 192 | 35 | 8 | **127** | **7** | **3** | 15 | `b_r[12]` (44), `b_r[9]` (38), `b_r[15]` (32) | None |
| `D2_16x16_F18_ISO_KEEP` | 288 | 42 | 8 | 0 | **11** | **6** | 4 | `b[12]` (46), `b[9]` (40), `b[6]` (34) | None |
| `Exact_32x32` | 1,032 | 155 | 82 | 0 | 16 | 7 | 2 | `a[30]` (75), `a[29]` (75), `a[3]` (75) | None |
| `ABM_32x32_F30` | 818 | 116 | 31 | 0 | 14 | **6** | 2 | **`b[28]` (100)**, `b[25]` (94), `b[22]` (88) | None |
| `ABM_32x32_F50` | 604 | 89 | 31 | 0 | 15 | 4 | 2 | `b[28]` (60), `b[25]` (54), `b[31]` (48) | None |

---

## 2. Post-Synthesis vs. Post-Route Utilization Comparison (V1 Baseline)
From [all_configurations_summary.csv](../v1_baseline/RESULTS/all_configurations_summary.csv):
- **Zero LUT/CARRY8 bloat during placement & routing:** Every V1 design retained identical `post_synth` and `post_route` LUT and `CARRY8` counts (`ABM_16x16_F14`: `218 / 8`; `F16`: `206 / 8`; `F18`: `194 / 8`; `F20`: `183 / 8`; `ABM_32x32_F30`: `818 / 31`; `F40`: `698 / 31`; `F50`: `604 / 31`; `Exact_16x16`: `265 / 25` non-OOC vs `264 / 25` OOC; `Exact_32x32`: `1031 / 82` vs `1032 / 82`).
- **DSP & BRAM Usage:** **0 DSPs, 0 BRAMs** across all 18 designs.

---

## 3. Physical Root Causes Explaining Delay & Power Paradoxes

1. **Why `ABM_32x32_F30` (818 LUTs) Is Slower Than `Exact_32x32` (1,032 LUTs):**
   - `ABM_32x32_F30` has **fewer logic levels** (`14` vs `16`) and faster **logic delay** (`2.444 ns` vs `2.546 ns`), **but its Booth overlap boundary nets (`b[28]` = 100 loads, `b[25]` = 94, `b[22]` = 88) drive massive fanout** — 1.33× higher than `Exact_32x32`'s max fanout (`75`).
   - This forces `6` routed segments on the critical path (`3.416 ns` route delay, `+32.6%` vs `Exact`), pushing total delay to `5.860 ns` (`+14.4%`).
   - In contrast, `ABM_32x32_F50` drops `b[28]` fanout to `60` (`4` routes), cutting routing delay to `2.304 ns` and total delay to `4.635 ns` (`−9.5%` vs `Exact`).

2. **Why `A3_16x16_F18_INFERRED` Is +29.4% Slower Than `A1`/`A2`:**
   - Behavioral `A_op + B_op` adds **`+25 LUTs`, `+1 CARRY8`, `+2 logic levels` (`12` vs `10`), and `+3 route hops` (`7` vs `4`)**, breaking direct single-stage `LUT6 → CARRY8` placement.

3. **Why `D2_16x16_F18_ISO_KEEP` (Operand Isolation) Costs +69% Power:**
   - Per-row gating inserts **`+94 LUTs` (`+9` CLB slices, `42` vs `33`), `+1 logic level` (`11` vs `10`), and `+2 route hops` (`6` vs `4`)** while leaving `b[12]` fanout unchanged/higher (`46` vs `44`).

4. **Overhead of Winning V2 Decoupling & Pipeline Registers:**
   - **`V2C_16x16_Fr8_18_Fp_20_C8`:** **`+8 LUTs`** vs `V1_F20` (`−3` vs `V1_F18`), **0 extra FFs**, **0 extra `CARRY8`s**, **same `33` CLB slices as `V1_F18`**, and **only `9` logic levels** (shallowest combinational path measured!).
   - **`A4_16x16_F18_PIPE2`:** Cuts logic depth from `10 → 7` levels and routes from `4 → 3`, at the cost of **`127` FFs** (`+2` CLB slices: `35` vs `33`) and clock-tree switching (`~3.0 mW` @ `333 MHz`).

5. **Device Feasibility & Routing Congestion:**
   - **No placer or router congestion windows above level 5** exist on any of the 12 inspected designs (`0` SLR crossings, `0` IO/config crossings in OOC).
   - Every design occupies **`< 0.30%`** of `xcvu065` LUTs and **`< 0.20%`** of `CARRY8`s, making all architectures trivially feasible for massive parallel integration (e.g., systolic arrays, CNN/DCT/FIR engines).

---

## 4. Critical-Path Summary (`report_design_analysis -timing`)
- **Combinational `ABM_16x16_*` & `V2C_*`:** Start at `a[1]` entering `Triple_A_Generation`, traverse the `3A` `CARRY8` chain → Booth PPG `LUT6` → Step 1 `Type-A*/A` `LUT6` + `CARRY8` → Step 2 `Type-A*/A` `LUT6` + `CARRY8` → `product[31]`.
- **`ABM_32x32_F30`:** `LUT5/a[1]-(1)-CARRY8-CARRY8-CARRY8-LUT6-(2)-LUT6-(1)-CARRY8-CARRY8-LUT6-(1)-CARRY8-(1)-CARRY8-LUT6-(1)-CARRY8-(1)-CARRY8/product[61]` (`14` logic levels, `6` routes).
- **`A4_16x16_F18_PIPE2`:** `a_r_reg[3]/C → ABM/S_r_reg[27]/D` (`7` logic levels, `3` routes, `WNS = +0.551 ns` @ `3.0 ns`).

*Actionable follow-on for future `32×32` speed work:* Register or replicate high-fanout Booth boundary bits (`b[28]`, `b[25]`, `b[22]`, `b[12]`) using `max_fanout` synthesis directives to eliminate the `F30` routing-delay spike!
