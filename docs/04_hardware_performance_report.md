# Deliverable 4: Hardware Performance Report (Power & Timing Characterization)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

**Platform:** AMD Vivado `2026.1` (win64) | **Device:** `xcvu065-ffvc1517-3-e` (Virtex UltraScale) | **Methodology:** Out-of-context (`OOC`) routed netlists, **100.0% SAIF net annotation (`fb = 0` fallback nets)** using 20,000 independent uniform signed pairs (`fair_saif_{16,32}bit_20k.txt`). Resolution of `0.1 mW` at `100 MHz` is achieved via exact `DURATION/10` scaling (identical static probabilities and transition counts; zero-delay `funcsim` excludes combinational glitching).

> **Why Static Power Is Constant (`0.648 W`):** Device static (leakage) power is dominated by the `xcvu065` die fabric (`358,080` LUTs, `44,760` `CARRY8`s), while each multiplier uses only `0.05%–0.29%` of the chip. Therefore, `Dynamic`, `CLB Logic`, and `Signals` power are the meaningful comparison metrics.

---

## 1. Combinational Designs — Power Breakdown (100 MHz, 100.0% SAIF, `fb = 0`)

| Design | Width | Dynamic (mW) | CLB Logic (mW) | Signals (mW) | Clock (mW) | Static (W) | Total (W) | SAIF Match |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Exact_16x16` | 16 | 3.4 | 1.9 | 1.5 | 0.0 | 0.648 | 0.651 | 100.0% (564/564) |
| `ABM_16x16_F14` | 16 | 3.9 | 2.3 | 1.6 | 0.0 | 0.648 | 0.652 | 100.0% (346/346) |
| `ABM_16x16_F16` | 16 | 3.6 | 2.2 | 1.4 | 0.0 | 0.648 | 0.652 | 100.0% (334/334) |
| `ABM_16x16_F18` (`A1`) | 16 | 3.6 | 2.2 | 1.4 | 0.0 | 0.648 | 0.652 | 100.0% (322/322) |
| `ABM_16x16_F20` | 16 | **3.3** | 2.1 | 1.2 | 0.0 | 0.648 | 0.651 | 100.0% (310/310) |
| `A2_16x16_F18_CARRY8` | 16 | 3.5 | 2.1 | 1.4 | 0.0 | 0.648 | 0.651 | 100.0% (320/320) |
| `A3_16x16_F18_INFERRED` | 16 | 4.3 | 2.4 | 1.9 | 0.0 | 0.648 | 0.652 | 100.0% (345/345) |
| `D1_16x16_F18_ISO_FREE` | 16 | 6.0 | 3.7 | 2.3 | 0.0 | 0.648 | 0.654 | 100.0% (482/482) |
| `D2_16x16_F18_ISO_KEEP` | 16 | 6.1 | 3.7 | 2.4 | 0.0 | 0.648 | 0.654 | 100.0% (501/501) |
| `V2_16x16_Fr8_18_Fp_20` | 16 | 3.4 | 2.1 | 1.3 | 0.0 | 0.648 | 0.651 | 100.0% (318/318) |
| **`V2C_16x16_Fr8_18_Fp_20_C8`** | 16 | **3.3** | 2.1 | 1.3 | 0.0 | 0.648 | 0.651 | 100.0% (316/316) |
| `V2_16x16_Fr8_16_Fp_18` | 16 | 3.6 | 2.1 | 1.4 | 0.0 | 0.648 | 0.651 | 100.0% (330/330) |
| **`V2C_16x16_Fr8_16_Fp_18_C8`** | 16 | **3.5** | 2.1 | 1.4 | 0.0 | 0.648 | 0.651 | 100.0% (328/328) |
| `Exact_32x32` | 32 | 15.1 | 8.3 | 6.8 | 0.0 | 0.648 | 0.663 | 100.0% (2,122/2,122) |
| `ABM_32x32_F30` | 32 | 17.0 | 9.0 | 8.0 | 0.0 | 0.648 | 0.665 | 100.0% (1,262/1,262) |
| `ABM_32x32_F40` | 32 | 14.8 | 8.4 | 6.4 | 0.0 | 0.648 | 0.663 | 100.0% (1,142/1,142) |
| `ABM_32x32_F50` | 32 | **13.2** | 7.8 | 5.3 | 0.0 | 0.648 | 0.661 | 100.0% (1,042/1,042) |

*Note on `ABM_16x16_F14` hierarchy breakdown (`100%` SAIF, Confidence = High):* `Tri_a` (`Triple_A_Generation`) consumes **15.4%** (`0.6 mW / 3.9 mW`), `Carry_Chains_1` consumes **7.7%** (`0.3 mW`), and the remaining PPG + PPA + `Carry_Chains_2` logic consumes **76.9%** (`3.0 mW`).

---

## 2. Combinational Designs — Timing & Efficiency Characterization

*(For pure combinational designs without a clock constraint, `WNS`/`TNS` are `N/A — UNCONSTRAINED`; critical-path delay is measured directly via `report_timing -from [all_inputs] -to [all_outputs]`.)*

| Design | LUT | CARRY8 | Total Delay (ns) | Logic Delay (ns) | Route Delay (ns) | Route % | Critical Path | PDP (pJ) | ADP (LUT·ns) |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| `Exact_16x16` | 264 | 25 | 3.821 | 1.896 | 1.925 | 50.4% | `b[9] → product[31]` | 12.99 | 1,008.7 |
| `ABM_16x16_F14` | 218 | 8 | 3.710 | 1.719 | 1.991 | 53.7% | `a[*] → product[31]` | 14.47 | 808.8 |
| `ABM_16x16_F16` | 206 | 8 | 3.414 | 1.615 | 1.799 | 52.7% | `a[*] → product[31]` | 12.29 | 703.3 |
| `ABM_16x16_F18` (`A1`) | 194 | 8 | 3.553 | 1.825 | 1.728 | 48.6% | `a[1] → product[31]` | 12.79 | 689.3 |
| `ABM_16x16_F20` | 183 | 8 | **3.315** | 1.723 | 1.592 | 48.0% | `a[*] → product[31]` | **10.94** | **606.6** |
| `A2_16x16_F18_CARRY8` | 194 | 8 | 3.553 | 1.825 | 1.728 | 48.6% | `a[1] → product[31]` | 12.44 | 689.3 |
| `A3_16x16_F18_INFERRED` | 219 | 9 | 4.598 | 1.903 | 2.695 | 58.6% | `a[0] → product[31]` | 19.77 | 1,007.0 |
| `D1_16x16_F18_ISO_FREE` | 338 | 8 | 3.849 | 1.937 | 1.912 | 49.7% | `a[1] → product[31]` | 23.09 | 1,301.0 |
| `D2_16x16_F18_ISO_KEEP` | 288 | 8 | 3.829 | 1.777 | 2.052 | 53.6% | `a[1] → product[31]` | 23.36 | 1,102.8 |
| `V2_16x16_Fr8_18_Fp_20` | 191 | 8 | 3.425 | 1.577 | 1.848 | 54.0% | `a[1] → product[31]` | 11.64 | 654.2 |
| **`V2C_16x16_Fr8_18_Fp_20_C8`** | **191** | **8** | **3.425** | **1.577** | **1.848** | 54.0% | `a[1] → product[31]` | **11.30** | **654.2** |
| `V2_16x16_Fr8_16_Fp_18` | 202 | 8 | 3.465 | 1.767 | 1.698 | 49.0% | `a[1] → product[31]` | 12.47 | 699.9 |
| **`V2C_16x16_Fr8_16_Fp_18_C8`** | **202** | **8** | **3.465** | **1.767** | **1.698** | 49.0% | `a[1] → product[31]` | **12.13** | **699.9** |
| `Exact_32x32` | 1,032 | 82 | 5.123 | 2.546 | 2.577 | 50.3% | `a[*] → product[*]` | 77.36 | 5,286.9 |
| `ABM_32x32_F30` | 818 | 31 | 5.860 | 2.444 | **3.416** | **58.3%** | `a[*] → product[*]` | 99.62 | 4,793.5 |
| `ABM_32x32_F40` | 698 | 31 | 4.822 | 2.372 | 2.450 | 50.8% | `a[*] → product[*]` | 71.37 | 3,365.8 |
| `ABM_32x32_F50` | 604 | 31 | **4.635** | 2.331 | 2.304 | 49.7% | `a[*] → product[*]` | **61.18** | **2,799.5** |

*Key routing bottleneck finding:* In `ABM_32x32_F30`, **logic delay (`2.444 ns`) is actually faster than `Exact_32x32` (`2.546 ns`)**, but **routing delay (`3.416 ns`, +32.6%)** makes it `14.4%` slower overall! Routing accounts for `48%–59%` of total fabric delay across every single design.

---

## 3. Pipelined Architecture — Reported Separately (`A4_16x16_F18_PIPE2`)

*(Never compare a pipelined clock period directly against a combinational delay without noting latency, FF overhead, and clock-tree power.)*

| Metric | `A4_16x16_F18_PIPE2` | vs. Combinational `A2_16x16_F18_CARRY8` |
|---|---:|---|
| LUTs / FFs / CARRY8 | `192` / `127` / `8` | −2 LUT, **+127 FF**, same CARRY8 |
| Clock Constraint | `3.000 ns` (`333.3 MHz`) | Combinational unconstrained |
| Stage Critical-Path Delay | **`2.456 ns`** (`1.435` logic + `1.021` route) | **−30.9%** stage delay |
| Worst Negative Slack (`WNS`) | **`+0.551 ns`** (`TNS = 0.000 ns`) | Timing MET |
| Estimated `Fmax` | **`408.3 MHz`** | vs. `281.5 MHz` (`1/3.553 ns`) comb. throughput |
| Latency | `2 cycles` core / `3 cycles` incl. I/O regs (`9.0 ns` @ 333 MHz) | vs. `1 cycle` (`3.553 ns`) |
| Critical Path | `a_r_reg[3]/C → ABM/S_r_reg[27]/D` | Stage 1 (`Tri_a` + PPG + Step 1) |
| Dynamic Power @ `333 MHz` | `17.4 mW` (`CLB 8.8`, `Signals 8.3`, `Clock ~3.0`) | `5.22 mW` @ `100 MHz` eq. (**+49% energy/op** vs `3.5 mW`) |
| Static / Total Power | `0.648 W` / `0.668 W` | Same die leakage |
| SAIF Net Match | **100.0% (`448/448`)**, `fb = 0` | Matched |

---

## 4. Limitations & Caveats
1. **Zero-delay `funcsim`:** Combinational glitches are not simulated; post-route `timesim` SDF power estimation is recommended future work to check whether shallower `ABM` depth produces extra glitch-power savings.
2. **Unconstrained I/O vs OOC:** Raw V1 unconstrained I/O delays (`9.45–16.12 ns`) remain archived in `v1_baseline/RESULTS/all_configurations_summary.csv` alongside OOC fabric-only delays.
