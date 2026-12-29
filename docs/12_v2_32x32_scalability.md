# 12 — Stage 5: `32×32` `BC-FABM` Scalability Validation

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

This report evaluates whether the winning `BC-FABM` decoupled hybrid-radix + native UltraScale `CARRY8` architecture scales from `16×16` to **`32×32`** across all three base-paper operating points (`F = 30, 40, 50`), using **unconstrained OOC P&R** (matching the V1 baseline apples-to-apples), **`100.0%` SAIF net annotation (`fb = 0`)**, **full `1,000,000`-pair XSim RTL simulation** (`xz = 0`), and **`34,225` directed signed corner cases** (`xz = 0`).

Supporting sources:
- [v2c_32x32_hw_summary.csv](../v2/RESULTS/scalability_32x32/v2c_32x32_hw_summary.csv)
- [v2c_32x32_1M_accuracy.csv](../v2/RESULTS/scalability_32x32/v2c_32x32_1M_accuracy.csv)
- [v2c_32x32_corners.csv](../v2/RESULTS/scalability_32x32/v2c_32x32_corners.csv)
- Builder & validator: [build_and_validate_v2c_32x32.py](../v2/build_and_validate_v2c_32x32.py)

---

## 1. Architecture Port (`16×16` → `32×32`)

- **Decoupled approximation parameters:** `F_R8 = F_PPA − 2` (`PP2`–`PP9` radix-8 PPG vs. Step 2 & Step 3 `Type-A*` PPA), preserving exact `PP0`/`PP1` radix-16 structure and Step 1 exact accumulation.
- **Native UltraScale `CARRY8` (`SINGLE_CY8`):** `Triple_A_Generation` (`4`), `Carry_Chains_1` (`5`), `Carry_Chains_2` (`5`), `Carry_Chains_3` (`5`), `Carry_Chains_4` (`5`), `Carry_Chains_5` (`7`) = **`31 CARRY8` total** (exact 1:1 structural match to Guo et al. Table VIII).
- **No `LUT1` fanout replication:** Excluded based on Stage 3 ([10_v2_timing_optimization.md](../docs/10_v2_timing_optimization.md)), where `9× DONT_TOUCH LUT1` buffers worsened constrained delay (`+1.1%`), power (`+11.7%`), and PDP (`+12.9%`).

---

## 2. Hardware Comparison (`xcvu065-ffvc1517-3-e`, Vivado `2026.1`, `100.0%` SAIF, `fb = 0`)

| Configuration | `F_R8 / F_PPA` | `LUT` | `CARRY8` | Total Delay (ns) | Logic (ns) | Route (ns) | `LL` | Zero-Delay Dyn (mW) | `CLB` / `Sig` (mW) | `PDP` (pJ) | Static (`W`) | SAIF (`fb=0`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| `Exact_32x32` | exact | 1,032 | 82 | 5.123 | 2.546 | 2.577 | 16 | 15.10 | 8.3 / 6.8 | 77.36 | 0.648 | 100.0% |
| `V1 ABM_32x32_F30` | `30 / 30` | 818 | 31 | 5.860 | 2.444 | 3.416 | 14 | 17.00 | 9.0 / 8.0 | 99.62 | 0.648 | 100.0% |
| **`V2C_32x32 (28/30, C8)`** | **`28 / 30`** | **833 (+1.8%)** | **31** | **5.756 (−1.8%)** | 2.455 | 3.301 | 14 | **15.80 (−7.1%)** | 8.4 / 7.4 | **90.94 (−8.7%)** | 0.649 | 100.0% |
| `V1 ABM_32x32_F40` | `40 / 40` | 698 | 31 | 4.822 | 2.372 | 2.450 | — | 14.80 | 8.4 / 6.4 | 71.37 | 0.648 | 100.0% |
| **`V2C_32x32 (38/40, C8)`** | **`38 / 40`** | **714 (+2.3%)** | **31** | 4.846 (+0.5%) | 2.137 | 2.709 | 16 | **14.00 (−5.4%)** | 7.9 / 6.2 | **67.84 (−4.9%)** | 0.649 | 100.0% |
| `V1 ABM_32x32_F50` | `50 / 50` | 604 | 31 | 4.635 | 2.331 | 2.304 | 15 | 13.20 | 7.8 / 5.3 | 61.18 | 0.648 | 100.0% |
| **`V2C_32x32 (48/50, C8)`** | **`48 / 50`** | **615 (+1.8%)** | **31** | **4.566 (−1.5%)** | 2.313 | 2.253 | 16 | **12.70 (−3.8%)** | 7.5 / 5.3 | **57.99 (−5.2%)** | 0.649 | 100.0% |

*(Timing-constraint headroom note from Stage 3: applying `set_max_delay 4.5` drops `V1 ABM_32x32_F30` alone from `5.860 → 4.136 ns` [`−29.4%`]; unconstrained numbers are kept above strictly for apples-to-apples comparison against the V1 baseline.)*

### Hardware Highlights
- **`BC-FABM` beats `V1` on dynamic power AND PDP at 3/3 `32×32` points** — even with `+11` to `+16` extra LUTs (`+1.8%` to `+2.3%`) — with **bigger relative savings than on `16×16`**:
  - `28/30` vs `V1_F30`: **`−7.1%` dyn power** (`17.0 → 15.8 mW`), **`−8.7%` PDP** (`99.62 → 90.94 pJ`)
  - `38/40` vs `V1_F40`: **`−5.4%` dyn power** (`14.8 → 14.0 mW`), **`−4.9%` PDP** (`71.37 → 67.84 pJ`)
  - `48/50` vs `V1_F50`: **`−3.8%` dyn power** (`13.2 → 12.7 mW`), **`−5.2%` PDP** (`61.18 → 57.99 pJ`)
- **`V2C_32x32 (48/50, C8)` vs `Exact_32x32`:** **`−40.4%` LUTs**, **`−62.2%` `CARRY8`**, **`−10.9%` delay**, **`−15.9%` dynamic power**, **`−25.0%` PDP**!

---

## 3. Full `1,000,000`-Pair Statistical Accuracy Comparison (`xz = 0`)

| Configuration | `MED` | `ΔMED` vs V1 | `NMED (2⁶³)` | `σ_e` | `MRED (%)` | `ΔMRED` vs V1 | `PRED ≤2%` | Mean Signed Bias | `Δ|bias|` vs V1 | Max `|e|` | `Δmax` vs V1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `V1_F30` | `1.648e+10` | Ref | `1.787e-9` | `2.297e+10` | `6.94e-6` | Ref | 100.0000% | `−6.475e+8` | Ref | `7.182e+10` | Ref |
| **`BC-FABM (28/30)`** | **`1.640e+10`** | `−0.5%` | `1.778e-9` | `2.296e+10` | **`6.49e-6`** | `−6.5%` | 100.0000% | **`−2.691e+8`** | **`−58.4%`** | **`6.973e+10`** | `−2.9%` |
| `V1_F40` | `8.573e+11` | Ref | `9.295e-8` | `9.721e+11` | `0.001315` | Ref | 99.9959% | `−4.734e+11` | Ref | `4.822e+12` | Ref |
| **`BC-FABM (38/40)`** | **`3.853e+11`** | **`−55.1%`** | **`4.178e-8`** | `4.852e+11` | **`0.000584`** | **`−55.6%`** | **99.9988%** | **`−8.142e+10`** | **`−82.8%`** | **`2.549e+12`** | **`−47.1%`** |
| `V1_F50` | `6.185e+14` | Ref | `6.706e-5` | `7.616e+14` | `0.788556` | Ref | 95.9445% | `−2.120e+14` | Ref | `3.848e+15` | Ref |
| **`BC-FABM (48/50)`** | **`2.678e+14`** | **`−56.7%`** | **`2.904e-5`** | `3.482e+14` | **`0.371279`** | **`−52.9%`** | **97.8359%** | **`+4.367e+13`** | **`−79.4%`** | **`1.752e+15`** | **`−54.5%`** |

### Directed Corner-Case Verification (`34,225` Signed Pairs Each)

| Configuration | Pairs | `X/Z` | Exact Matches (%) | Max `|e|` | Mean Bias | Status |
|---|---:|---:|---:|---:|---:|---|
| `V2C_32x32 (28/30, C8)` | 34,225 | 0 | 11.12% | `6.872e+10` | `−4.503e+7` | **PASS** |
| `V2C_32x32 (38/40, C8)` | 34,225 | 0 | 9.64% | `9.621e+11` | `−2.324e+10` | **PASS** |
| `V2C_32x32 (48/50, C8)` | 34,225 | 0 | 8.02% | `7.741e+14` | `−4.084e+12` | **PASS** |

*(Note: Zero-value & signed boundary pairs `[0, ±1, ±2³¹−1, −2³¹, alternating bits, ±2^k±1]` all complete cleanly with zero `X`/`Z` states.)*

---

## 4. Scalability Verdict

**`BC-FABM` scales seamlessly in accuracy and beats `Exact_32x32` decisively under both zero-delay and SDF glitch-aware power:**
1. **At `F=40` and `F=50`**, decoupling `F_R8 = F_PPA − 2` reproduces the exact same **`55%–57%` MED cut**, **`53%–56%` MRED cut**, **`47%–55%` max-error cut**, and **`79%–83%` signed-bias collapse** measured on `16×16`!
2. Notice `BC-FABM (48/50)` flips signed bias slightly **positive** (`+4.37e+13` vs `V1_F50`'s `−2.12e+14`), independently confirming the Stage 2 discovery that **`Type-A*` positive residual bias balances `App_radix8` negative bias across both bit widths**.
3. **At `F=30` (`28/30`)**, `MED` is nearly flat (`−0.5%`) because `App_radix16` (`PP0`, `PP1`) and `Type-A*` set the error floor — yet native `CARRY8` + decoupling still yields **`−7.1%` zero-delay dynamic power**, **`−8.7%` PDP**, and **`−58.4%` signed bias**.
4. **Stage 4B SDF `timesim` Glitch-Aware Check (`5k` pairs @ `100 MHz`, `100.0%` SAIF, `fb = 0`):** `Exact_32x32` (`82× C8`) **doubles** (`15.1 → 30.4 mW`, `2.01×`, `155.74 pJ`); **`BC-FABM (48/50)`** cuts SDF power **`−25.0%`** (`22.8 mW`) and PDP **`−33.2%`** (`104.10 pJ`) vs `Exact_32x32`, though `+11` extra exact Radix-8 LUTs (`16` vs `15` LL) raise SDF power `+1.5 mW` (`+7.0%`, `+5.4%` PDP) relative to `V1_F50` (`21.3 mW`, `98.73 pJ`) — mirroring `16×16` `BC-FABM (18/20)` vs `V1_F20` (see [11_v2_power_optimization.md §5](../docs/11_v2_power_optimization.md)).
