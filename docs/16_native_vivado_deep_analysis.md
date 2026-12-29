# 16 — Native Vivado `2026.1` Deep FPGA Sign-Off & Hierarchical SDF Power Analysis

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

This report captures **every native FPGA physical, structural, sign-off, QoR, and hierarchical glitch-power analysis** executed directly inside **AMD Vivado `2026.1` Enterprise** (single-session Tcl batch: [vivado_deep_fpga_analysis.tcl](../v2/vivado_deep_fpga_analysis.tcl), parser: [parse_deep_fpga_analysis.py](../v2/parse_deep_fpga_analysis.py)) across all **13 routed OOC DCPs** on **`xcvu065-ffvc1517-3-e`**.

Raw CSVs: [deep_vivado_fpga_summary.csv](../v2/RESULTS/deep_vivado_analysis/deep_vivado_fpga_summary.csv) and [sdf_hier_power_breakdown.csv](../v2/RESULTS/deep_vivado_analysis/sdf_hier_power_breakdown.csv).

---

## 1. Native Vivado `2026.1` Tool Capability Audit (Equivalence Boundary)

Direct Tcl command probing (`help *equiv*`, `help *formal*`, `help *cec*`, `help *verify*`) confirmed:
- **Included natively in Vivado `2026.1` Enterprise:** `report_route_status`, `report_drc`, `report_methodology`, `report_carry_chains`, `report_design_analysis` (`-complexity`, `-logic_level_distribution`), `report_high_fanout_nets`, `report_utilization -hierarchical`, `report_qor_assessment`, `report_power -hier all`, and `xsim` (behavioral, `funcsim`, and slow-corner SDF `timesim`).
- **NOT included natively in Vivado `2026.1`:** No built-in formal **SAT/SMT Combinational Equivalence Checker** (`equiv`/`formal`/`cec` return empty; AMD defers formal LEC/CEC to external Synopsys Formality, Cadence Conformal, or Yosys `eqy`). All functional equivalence checks in this project therefore rely on **Vivado XSim** (`9/9` exhaustive sub-block checks, `1M/1M` `A1 ≡ A2`, `20k/20k` model `≡` routed `funcsim`, `3M` `32×32` RTL vectors, and `7,921` / `34,225` directed corners with `0` X/Z).

---

## 2. Sign-Off, Routing, Carry-Chain, Fanout, Logic-Level & QoR Summary (All 13 DCPs)

| Design | Routed Nets | Unrouted / Err | DRC (`E`/`CW`/`W`)* | `LUTLP-1` Loop | Meth. Checks | Carry Chains (`max`/`avg` CLB) | Top Fanout Net (`FO`) | `LL_max` (top 64) | QoR Score† |
|---|---:|---:|---|---|---|---|---|---:|---|
| `Exact_16x16` | 324 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | `8` (`4` / `3`) | `a[3]` (`38`) | 12 | `5` |
| `ABM_16x16_F18` | 179 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | **`3`** (`3` / `2`) | `b[12]` (`44`) | 10 | `5` |
| `ABM_16x16_F20` | 168 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | **`3`** (`3` / `2`) | `b[12]` (`40`) | 10 | `5` |
| `V2C_16x16 (16/18, C8)` | 187 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | **`3`** (`3` / `2`) | `b[12]` (`48`) | 10 | `5` |
| **`V2C_16x16 (18/20, C8)`** | **176** | **`0 / 0`** | **`0 / 0 / 1`** | **NO** | **`0`** | **`3`** (`3` / `2`) | `b[12]` (`44`) | **9** | **`5`** |
| `A2_16x16_F18_CARRY8` | 179 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | **`3`** (`3` / `2`) | `b[12]` (`44`) | 10 | `5` |
| `Exact_32x32` | 1,333 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | `16` (`7` / `5`) | `a[30]` (`75`) | 16 | `5` |
| `ABM_32x32_F30` | 807 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | **`6`** (`7` / `5`) | `b[28]` (`100`) | 15 | `5` |
| `V2C_32x32 (28/30, C8)` | 822 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | **`6`** (`7` / `5`) | `b[28]` (`103`) | 15 | `5` |
| `ABM_32x32_F40` | 687 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | **`6`** (`7` / `5`) | `b[28]` (`80`) | 14 | `5` |
| `V2C_32x32 (38/40, C8)` | 703 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | **`6`** (`7` / `5`) | `b[28]` (`84`) | **17** | `5` |
| `ABM_32x32_F50` | 589 | `0 / 0` | `0 / 0 / 1` | **NO** | `0` | **`6`** (`7` / `5`) | `b[28]` (`60`) | 16 | `5` |
| **`V2C_32x32 (48/50, C8)`** | **601** | **`0 / 0`** | **`0 / 0 / 1`** | **NO** | **`0`** | **`6`** (`7` / `5`) | `b[28]` (`64`) | **17** | **`5`** |

*\*The single DRC Warning on every DCP is `CFGBVS-1` (expected in OOC mode where configuration-bank voltage properties are not assigned); `0` Errors, `0` Critical Warnings, `0` combinational loops (`LUTLP-1`), and `0` `report_methodology` findings across all 13/13 designs.*
*†`report_qor_assessment` returns `5 - Design runs will meet timing` (`Utilization 5.0 OK`, `Congestion 5.0 OK`, `Netlist OK`). Note honestly that `Timing 5.0 OK` / `Constraints 5.0 OK` reflect unconstrained combinational OOC mode (`Requirement 0.000 ns`).*

### Structural Findings
1. **`−62.5%` fewer distinct carry chains at BOTH bit widths:** `ABM`/`BC-FABM` use **`3` chains** vs `Exact_16x16`'s **`8`**, and **`6` chains** vs `Exact_32x32`'s **`16`** — directly reducing inter-chain routing nets (`176` vs `324` on `16×16`, **`−45.7%`**; `601` vs `1,333` on `32×32`, **`−54.9%`**).
2. **`LL_max` distribution catches deeper non-worst-slack paths:** `V2C_16x16 (18/20)` is strictly **`LL_max = 9`** across *all 64* worst paths (vs `10` on `V1_F20` and `12` on `Exact_16x16`). Conversely, `V2C_32x32 (38/40)` and `(48/50)` contain **`2` paths at `LL = 17`** (1 level deeper than their `LL = 16` critical delay path) — helping explain `BC-FABM (48/50)`'s slightly higher SDF glitching.

---

## 3. Hierarchical SDF Glitch-Aware Power Decomposition (`report_power -hier all`, `100.0%` SAIF, `fb = 0`)

Values below are scaled cleanly from the `10×` SDF `timesim` SAIF reports back to **actual `mW @ 100 MHz`** (`0.1 mW` resolution; `Device Static = 0.648 W` excluded):

### 3.1 `16×16` Submodule Power (`mW @ 100 MHz`, `5,000` Uniform Pairs)

| Submodule | `Exact_16x16` | `V1_F18` | `BC-FABM (16/18)` | `V1_F20` | **`BC-FABM (18/20)`** |
|---|---:|---:|---:|---:|---:|
| **`top` Total Dynamic (`CLB / Sig`)** | **6.10** (`3.5 / 2.6`) | **5.60** (`3.3 / 2.3`) | **5.60** (`3.2 / 2.4`) | **4.50** (`2.8 / 1.7`) | **5.10** (`3.1 / 2.0`) |
| `Tri_a` (`sig / logic`) | *(flattened)* | `1.00` (`0.7 / 0.3`) | `1.00` (`0.7 / 0.3`) | `0.60` (`0.4 / 0.3`) | **`0.90`** (`0.6 / 0.3`) |
| `Carry_Chains_1` (`sig / logic`) | *(flattened)* | `0.50` (`0.4 / <0.1`) | `0.50` (`0.5 / <0.1`) | `0.40` (`0.4 / <0.1`) | `0.40` (`0.4 / <0.1`) |
| Remaining PPG/PPA (`ABM` flat LUTs) | `6.10` | `4.10` | `4.10` | `3.50` | `3.80` |

**Root-cause insight (`16×16`):** Moving from `V1_F20` (`4.50 mW`) to `BC-FABM (18/20)` (`5.10 mW`) adds `+0.60 mW` — and **`+0.30 mW` (`50%` of the entire increase!) dissipates inside `Tri_a` (`0.6 → 0.9 mW`)** because keeping `F_R8 = 18` drives 2 extra active bits of `tri_a` fanout into exact Radix-8 PPGs! Meanwhile, `BC-FABM (16/18)` matches `V1_F18` down to `0.1 mW` in every block while cutting `MED` by `−54.2%` and `bias` by `−96.4%`.

### 3.2 `32×32` Submodule Power (`mW @ 100 MHz`, `5,000` Uniform Pairs)

| Submodule | `Exact_32x32` | `V1_F50` (`15 LL` / `16` max) | **`BC-FABM (48/50)`** (`16 LL` / `17` max) | `Δ` (`V2C − V1_F50`) |
|---|---:|---:|---:|---:|
| **`top` Total Dynamic (`CLB / Sig`)** | **30.40** (`16.8 / 13.6`) | **21.30** (`11.8 / 9.6`) | **22.80** (`12.2 / 10.6`) | **`+1.50`** (`+0.4 / +1.0`) |
| `Tri_a` (`sig / logic`) | *(flattened)* | `3.50` (`2.9 / 0.7`) | **`3.70`** (`3.1 / 0.7`) | `+0.20` |
| `Carry_Chains_1` (`sig / logic`) | *(flattened)* | `0.40` (`0.4 / <0.1`) | **`0.60`** (`0.6 / <0.1`) | `+0.20` |
| `Carry_Chains_2` (`sig / logic`) | *(flattened)* | `1.20` (`1.2 / <0.1`) | **`1.40`** (`1.4 / <0.1`) | `+0.20` |
| `Carry_Chains_3` (`sig / logic`) | *(flattened)* | `1.00` (`0.9 / <0.1`) | `0.90` (`0.8 / <0.1`) | `−0.10` |
| `Carry_Chains_4` (`sig / logic`) | *(flattened)* | `1.50` (`1.4 / <0.1`) | **`1.90`** (`1.8 / 0.1`) | **`+0.40`** |
| `Carry_Chains_5` (`sig / logic`) | *(flattened)* | `0.30` (`0.0 / 0.3`) | `0.30` (`0.0 / 0.3`) | `0.00` |
| Remaining PPG/PPA (`ABM` flat LUTs) | `30.40` | `13.40` | `14.00` | `+0.60` |

**Root-cause insight (`32×32`):** Every milliwatt of `BC-FABM (48/50)`'s `+1.50 mW` SDF glitch premium over `V1_F50` is now **completely localized**: **`+0.40 mW` in `Carry_Chains_4`**, `+0.20 mW` each in `Tri_a`, `Carry_Chains_1`, and `Carry_Chains_2`, `−0.10 mW` in `Carry_Chains_3`, and `+0.60 mW` in flattened exact Radix-8 PPG/PPA logic — while `Signal` switching drives `67%` (`+1.0` of `+1.5 mW`) of the increase. This confirms that **future glitch-reduction work should target balancing `Tri_a` and `Carry_Chains_4` arrival skews** (not operand isolation or `LUT1` fanout splitting!).
