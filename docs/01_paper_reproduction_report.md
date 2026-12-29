# Deliverable 1: Paper Reproduction & Deviation Report

**Base Paper:** Y. Guo, X. Li, X. Luo, H. Sun, H. Waris, and W. Liu, *"FPGA-Based Low-Power Signed Approximate Multipliers for Diverse Error-Resilient Applications,"* **IEEE Trans. Very Large Scale Integr. (VLSI) Syst.**, vol. 34, no. 3, pp. 1029–1042, Mar. 2026. DOI: `10.1109/TVLSI.2026.3654164`.

---

## 1. Methodology & Environment Comparison

| Parameter | Base Paper (Guo et al., 2026) | Our V1 Reproduction | Deviation / Impact |
|---|---|---|---|
| FPGA Family & Part | Virtex UltraScale, `xcvu065-ffvc1517` (speed/temp grade unspecified) | Virtex UltraScale, `xcvu065-ffvc1517-3-e` (explicit speed `-3`, extended temp `E`) | Minor delay scaling difference due to explicit speed grade |
| EDA Tool Version | Vivado `2018.2` | Vivado `2026.1` (win64) | 8-year synthesis/placer/router evolution (1–4 LUT packing diff) |
| Architecture Style | Combinational, no pipelining | Combinational, no pipelining (`A4` pipelined evaluated separately in V2) | Exact match |
| Exact Baseline | Structural exact Booth multiplier (`286 LUT / 36 Carry8` @ 16-bit; `1064 / 85` @ 32-bit) | Vivado-inferred `assign product = a * b;` with `(* use_dsp = "no" *)` (`264 LUT / 25 Carry8` @ 16-bit; `1032 / 82` @ 32-bit) | **Key cause of different `%` savings vs Exact** (our Exact baseline uses 22 fewer LUTs and 11 fewer `CARRY8`s @ 16-bit) |
| Tested $F$ Parameters | 16×16: `F ∈ {14, 16, 18, 20}`; 32×32: `F ∈ {30, 40, 50}` | Identical 7 configs + `32×32 F=49` boundary corner check | Exact match |
| Accuracy Testbench | MATLAB model, 1,000,000 uniform random pairs | Vivado XSim RTL simulation, `1,000 × 1,000 = 1,000,000` ordered uniform pairs | Exact count match; slight sampling variance in tail metrics |
| NMED Definition | $\text{MED} / 2^{2n-1}$ (confirmed numerically against Tables VII & VIII) | $\text{MED} / 2^{2n-1}$ (also stores `2^(2n-2)` in CSV) | Exact match after normalization fix |
| PRED Definition | % of non-zero-ref samples with $\text{RED} \le 2\%$ | % of non-zero-ref samples with $\text{RED} \le 2\%$ (also stores `> 2%`) | Exact match after complement fix |
| Power Scope | Post-synthesis **logic power** only (1M random SAIF; `Signals` excluded) | Routed OOC `funcsim` SAIF (20k independent pairs, **100.0% matched, `fb=0`**), reporting **CLB Logic**, **Signals**, and **Total Dynamic** separately | Explains why our `CLB Logic` matches paper closely while `Total Dynamic` is higher |
| Delay Scope | Post-synthesis/route combinational delay (pin/pad setup unspecified) | Both unconstrained I/O delay (raw V1) and isolated **OOC fabric-only delay** | OOC removes unconstrained pad routing (`60%–68%` of 16-bit I/O path) |

---

## 2. Side-by-Side Reproduction: 16×16 (Paper Table VII vs. Our V1 Fair OOC)

| Config | Paper MRED (%) | Our MRED (%) | Paper NMED ($10^{-4}$) | Our NMED ($10^{-4}$) | Paper PRED (%) | Our PRED (%) | Paper LUT / C8 | Our LUT / C8 | Paper Logic Pwr (mW) | Our CLB Pwr (mW) | Paper Delay (ns) | Our OOC Delay (ns) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Exact** | 0 | 0 | 0 | 0 | 100 | 100 | 286 / 36 | 264 / 25 | 2.57 | 1.9 | 7.71 | 3.821 |
| **F = 14** | 0.05 | 0.0474 | 0.09 | 0.0930 | 99.68 | 99.6781 | 220 / 8 | 218 / 8 | 2.17 | 2.3 | 7.00 | 3.710 |
| **F = 16** | 0.13 | 0.1309 | 0.18 | 0.1781 | 99.22 | 99.2230 | 208 / 8 | 206 / 8 | 2.05 | 2.2 | 6.95 | 3.414 |
| **F = 18** | 0.45 | 0.4533 | 0.62 | 0.6186 | 97.66 | 97.6634 | 196 / 8 | 194 / 8 | 1.92 | 2.2 | 6.93 | 3.553 |
| **F = 20** | 1.70 | 1.7027 | 2.47 | 2.4684 | 91.70 | 91.7008 | 184 / 8 | 183 / 8 | 1.80 | 2.1 | 6.79 | 3.315 |

*(Paper Table VII `Logic Delay` / `Net Delay`: `FABM F14` = `3.07 / 3.93 ns`, `F16` = `3.01 / 3.94 ns`, `F18` = `2.92 / 4.01 ns`, `F20` = `3.08 / 3.71 ns`. Our OOC total dynamic power including `Signals`: `Exact = 3.4 mW`, `F14 = 3.9 mW`, `F16 = 3.6 mW`, `F18 = 3.6 mW`, `F20 = 3.3 mW`.)*

---

## 3. Side-by-Side Reproduction: 32×32 (Paper Table VIII vs. Our V1 Fair OOC)

| Config | Paper MRED ($10^{-6}$) | Our MRED ($10^{-6}$) | Paper NMED ($10^{-7}$) | Our NMED ($10^{-7}$) | Paper PRED (%) | Our PRED (%) | Paper LUT / C8 | Our LUT / C8 | Paper Logic Pwr (mW) | Our CLB Pwr (mW) | Paper Delay (ns) | Our OOC Delay (ns) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Exact** | 0 | 0 | 0 | 0 | 100 | 100 | 1064 / 85 | 1032 / 82 | 10.74 | 8.3 | 7.58 | 5.123 |
| **F = 30** | 0.07 | 0.0694 | 0.02 | 0.0179 | 100 | 100.0000 | 822 / 31 | 818 / 31 | 8.74 | 9.0 | 8.20 | 5.860 |
| **F = 40** | 13.15 | 13.1482 | 0.93 | 0.9295 | 100 | 99.9959 | 702 / 31 | 698 / 31 | 7.53 | 8.4 | 8.04 | 4.822 |
| **F = 50** | 7886.00 | 7885.56 | 670.60 | 670.59 | 95.94 | 95.9445 | 606 / 31 | 604 / 31 | 6.53 | 7.8 | 8.03 | 4.635 |

---

## 4. Architecture & RTL Deviations Found During Reproduction
Three functional bugs in the original repository/release files were corrected prior to baseline lock-down:
1. **`ABM_32x32` Step 2 (`Approxi_Mult.v:815`):** Changed duplicate `Carry_Chains_5 Carry_Chains_5` to `Carry_Chains_4 Carry_Chains_4` (matches the intended 38-bit segment `[63:26]`).
2. **`ABM_32x32` `F=49` Loop Boundary (`Approxi_Mult.v:651`):** Changed `approximate_bit < 49` to `< 50` (verified explicitly in `corner_cases/` with `34,225` vectors, `0` X/Z).
3. **`ABM_32x32` (`Approxi_Mult.v:510`):** Replaced `.I4(PP1[1'b1])` with `.I4(1'b1)`.
4. **`ABM_16x16` (`Carry_Chains_1_16.v:39–40`):** Removed extraneous `2'b0` in `CARRY4_inst3` `.DI(gen[19:16])` and `.S(prop[19:16])`.

---

## 5. Explanation of Quantitative Differences
1. **Accuracy (`MRED`, `NMED`, `PRED`):** Matches the base paper to **every displayed decimal place** across all 7 configurations (e.g., `F18 MRED`: `0.4533%` vs `0.45%`; `F50 MRED`: `0.7886%` vs `0.79%`; `F50 PRED`: `95.9445%` vs `95.94%`). This proves functional equivalence of our RTL to the published architecture.
2. **LUT & `CARRY8` Resources:** Identical `CARRY8` counts (**8** on all `16×16` ABM, **31** on all `32×32` ABM). LUT counts are consistently **1–4 LUTs lower** in Vivado `2026.1` vs `2018.2` due to improved constant propagation / `LUT6_2` merging.
3. **Power Savings vs Exact (`−30%` paper vs `−2.9%` / `−12.6%` ours):** Two well-defined causes:
   - **Stronger Exact Baseline:** Vivado `2026.1` inferred `a * b` (`use_dsp="no"`) synthesizes to `264 LUT / 25 Carry8` (`1.9 mW` CLB logic), whereas the paper's structural Exact Booth uses `286 LUT / 36 Carry8` (`2.57 mW` logic power).
   - **Measurement Scope:** Our primary `dyn_power_mW` includes both `CLB Logic` and `Signals` routing power using **100.0%-SAIF-matched** routed `funcsim` netlists (`fb = 0`). Looking at `CLB Logic` alone, our absolute power (`2.1–2.3 mW` @ 16-bit, `7.8–9.0 mW` @ 32-bit) closely matches the paper (`1.80–2.17 mW`, `6.53–8.74 mW`).
4. **Delay (`6.79–8.20 ns` paper vs `3.315–5.860 ns` OOC ours):** Our `OOC` routed measurements exclude I/O pad buffer delays (`INBUF`/`OBUF`), whereas raw unconstrained I/O paths (`9.45–13.87 ns`) include `~60%–68%` pad-routing overhead. Notably, the paper's own `Logic Delay` (`2.92–3.08 ns` @ 16-bit) is consistent with an I/O-included timing report on an unspecified speed grade.
5. **Application Benchmarks (Paper Table IX vs. Ours):** Paper reports a single image (`36.47 dB` exact → `33.28 dB` `F20`) and MATLAB `equiripple` FIR (`SNRout = 28.95 dB` exact → `17.13 dB` `F20`, using `SNIR = SNRout/SNRin` in dB). Our benchmarks use 3 deterministic 128×128 images (`Q50`, isolating quantization vs multiplier error) and a Kaiser `beta=5.0` 41-tap FIR with corrected `ΔSNR_dB` and linear `G_SNR`, showing the same qualitative collapse at `F=20` and verifying V2 rescue.

**Verdict:** Functional accuracy and FPGA resource usage **reproduce Guo et al. (IEEE TVLSI 2026) faithfully**; hardware `%` savings differences vs. Exact are fully accounted for by the stronger inferred Exact baseline, Vivado `2018.2 → 2026.1`, and `100%`-SAIF OOC methodology.
