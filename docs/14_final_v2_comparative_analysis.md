# 14 — Stage 7: Final Comparative Analysis & Research Contribution (`Exact` vs. `V1` vs. `BC-FABM`)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

This report synthesizes all seven stages of the **Improved V2 Architecture — Analysis and Optimization Plan** ([08](../docs/08_v2_baseline_comparison.md)–[13](../docs/13_v2_application_validation.md)), presenting the unified `Exact` vs. `V1` (`FABM`, Guo et al. *IEEE TVLSI* Mar. 2026) vs. `BC-FABM` (**Decoupled Hybrid-Radix PPG/PPA + Native UltraScale `CARRY8`**) comparison across both **`16×16`** and **`32×32`** bit widths on **`xcvu065-ffvc1517-3-e`** (AMD Vivado `2026.1`, `100.0%` SAIF net match, `fb = 0`).

---

## 1. Unified Master Architecture Comparison (`100%` SAIF, `1,000,000` Pairs)

### 1.1 `16×16` Combinational Multipliers (`Exact` vs. `V1` vs. `BC-FABM` vs. Rejected Variants)

| Design | Architecture / `(F_R8, F_PPA)` | `LUT` | `C8` | Delay (ns) | `funcsim` Dyn (mW) | **`timesim` Dyn (mW)*** | `timesim` PDP (pJ)* | `MED` (1M) | `NMED (2³¹)` | `MRED (%)` | `PRED ≤2%` | Bias (1M) | JPEG Mean PSNR (dB) | FIR MSE (`a=h,b=x`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Exact_16x16` | Inferred `a*b` (`use_dsp="no"`) | 264 | 25 | 3.821 | 3.4 | **6.10** | **23.31** | `0` | `0` | `0.0000` | 100.00% | `0` | 37.345 | `0` |
| `V1_F14` | `FABM (14, 14)` + `CARRY4` | 218 | 8 | 3.710 | 3.9 | — | — | 19,969 | `9.30e-6` | 0.0474 | 99.68% | −4,675 | 37.342 | 19.7 (`a=x,b=h`) |
| `V1_F16` | `FABM (16, 16)` + `CARRY4` | 206 | 8 | 3.414 | 3.6 | — | — | 38,249 | `1.78e-5` | 0.1309 | 99.22% | −12,392 | 37.333 | 99.4 (`a=x,b=h`) |
| `V1_F18` (`A1`) | `FABM (18, 18)` + `CARRY4` | 194 | 8 | 3.553 | 3.6 | **5.60** | **19.90** | 132,851 | `6.19e-5` | 0.4533 | 97.66% | −43,177 | 37.188 | 1,411 (`a=x,b=h`) |
| `V1_F20` | `FABM (20, 20)` + `CARRY4` | 183 | 8 | 3.315 | 3.3 | **4.50** | **14.92** | 530,094 | `2.47e-4` | 1.7027 | 91.70% | −175,398 | **33.697** | 32,282 (`a=x,b=h`) |
| **`BC-FABM (16/18, C8)`** | **Decoupled `(16, 18)` + `CARRY8`** | **202** | **8** | **3.465** | **3.5** | **5.60** | **19.40** | **60,864** | **`2.83e-5`** | **0.2488** | **98.73%** | **−1,533** | **37.332** | **211** |
| **`BC-FABM (18/20, C8)`** | **Decoupled `(18, 20)` + `CARRY8`** | **191** | **8** | **3.425** | **3.3** | **5.10** | **17.47** | **231,563** | **`1.08e-4`** | **0.8413** | **95.86%** | **−5,006** | **37.155** | **3,054** |
| `A3` *(Rejected)* | Inferred `+` carry (`18, 18`) | 219 | 9 | 4.598 | 4.3 | — | — | 131,543† | `6.13e-5` | 0.8039† | 96.60%† | −44,196† | — | — |
| `D1/D2` *(Rejected)* | Booth operand isolation (`18, 18`) | 288–338 | 8 | 3.83–3.85 | 6.0–6.1 | — | — | 131,543† | `6.13e-5` | 0.8039† | 96.60%† | −44,196† | — | — |

*\*Slow-corner SDF post-route `timesim` (`100 MHz`, `5,000` uniform pairs, `INFO: [XSIM 43-3452]`, `100.0%` SAIF, `fb = 0`). †`20,000`-pair `funcsim` validation set.*
*(Separate non-combinational reference: `A4_16x16_F18_PIPE2` [2-stage pipeline, `clk=3.0 ns`] = `192 LUT`, `127 FF`, `8 C8`, `2.456 ns` stage, `Fmax = 408.3 MHz`, `17.4 mW @ 333 MHz` [`5.22 mW` @ `100 MHz` eq.].)*

### 1.2 `32×32` Combinational Multipliers (`Exact` vs. `V1` vs. `BC-FABM` — Unconstrained OOC, `100.0%` SAIF, `1M` Pairs)

| Design | `(F_R8, F_PPA)` | `LUT` | `C8` | Delay (ns) | `funcsim` Dyn (mW) | PDP (pJ) | `MED` (1M) | `NMED (2⁶³)` | `MRED (%)` | `PRED ≤2%` | Bias (1M) | Max `|e|` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Exact_32x32` | exact | 1,032 | 82 | 5.123 | 15.10 | 77.36 | `0` | `0` | `0.0000` | 100.00% | `0` | `0` |
| `V1_F30` | `(30, 30)` | 818 | 31 | 5.860 | 17.00 | 99.62 | `1.648e+10` | `1.79e-9` | `6.94e-6` | 100.0000% | `−6.47e+8` | `7.18e+10` |
| **`BC-FABM (28/30, C8)`** | **`(28, 30)`** | **833** | **31** | **5.756** | **15.80 (−7.1%)** | **90.94 (−8.7%)** | `1.640e+10` | `1.78e-9` | **`6.49e-6`** | 100.0000% | **`−2.69e+8 (−58.4%)`** | `6.97e+10` |
| `V1_F40` | `(40, 40)` | 698 | 31 | 4.822 | 14.80 | 71.37 | `8.573e+11` | `9.30e-8` | `0.001315` | 99.9959% | `−4.73e+11` | `4.82e+12` |
| **`BC-FABM (38/40, C8)`** | **`(38, 40)`** | **714** | **31** | **4.846** | **14.00 (−5.4%)** | **67.84 (−4.9%)** | **`3.853e+11 (−55.1%)`** | **`4.18e-8`** | **`0.000584 (−55.6%)`** | **99.9988%** | **`−8.14e+10 (−82.8%)`** | **`2.55e+12 (−47.1%)`** |
| `V1_F50` | `(50, 50)` | 604 | 31 | 4.635 | 13.20 | 61.18 | `6.185e+14` | `6.71e-5` | `0.788556` | 95.9445% | `−2.12e+14` | `3.85e+15` |
| **`BC-FABM (48/50, C8)`** | **`(48, 50)`** | **615** | **31** | **4.566** | **12.70 (−3.8%)** | **57.99 (−5.2%)** | **`2.678e+14 (−56.7%)`** | **`2.90e-5`** | **`0.371279 (−52.9%)`** | **97.8359%** | **`+4.37e+13 (−79.4%)`** | **`1.75e+15 (−54.5%)`** |

---

## 2. Headline Gains Summary (`BC-FABM` vs. `V1` and `Exact`)

1. **`V2C_16x16_Fr8_18_Fp_20_C8` (Best Overall `16×16` Tradeoff):**
   - **vs. `Exact_16x16`:** **`−27.7%` LUTs**, **`−68.0%` `CARRY8`**, **`−10.4%` delay**, **`−16.4%` SDF glitch-aware dynamic power** (`6.1 → 5.1 mW`), **`−25.1%` glitch-aware PDP** (`23.31 → 17.47 pJ`), JPEG mean PSNR within `−0.19 dB`.
   - **vs. `V1_F20`:** **`−56.3%` MED**, **`−50.6%` MRED**, **`−97.1%` signed bias**, **`−55.0%` max `|e|`**, **`+5.68 dB` JPEG geometric edges**, **`+8.11 dB` FIR stopband attenuation** (`10.6×` lower MSE).
   - **vs. `V1_F18`:** **`−3` LUTs**, **`−3.6%` delay**, **`−8.9%` SDF dynamic power** (`5.6 → 5.1 mW`), **`−12.2%` SDF PDP** (`19.90 → 17.47 pJ`), **`−88.4%` signed bias**, comparable JPEG quality (`37.16` vs `37.19 dB`).
2. **`V2C_32x32_Fr8_48_Fp_50_C8` (Best Overall `32×32` Tradeoff):**
   - **vs. `Exact_32x32`:** **`−40.4%` LUTs**, **`−62.2%` `CARRY8`**, **`−10.9%` delay**, **`−15.9%` zero-delay dynamic power** (`15.1 → 12.7 mW`), **`−25.0%` zero-delay PDP**, and **`−25.0%` SDF glitch-aware dynamic power** (`30.4 → 22.8 mW`) / **`−33.2%` SDF PDP** (`155.74 → 104.10 pJ`)!
   - **vs. `V1_F50`:** **`−56.7%` MED**, **`−52.9%` MRED**, **`−79.4%` `|bias|`**, **`−54.5%` max `|e|`**, **`+1.89 pp` `PRED ≤2%`**, **`−1.5%` delay**, **`−3.8%` zero-delay dynamic power** / **`−5.2%` zero-delay PDP** — *note:* under slow-corner SDF `timesim`, `BC-FABM (48/50)` uses **`+7.0%` more glitch-aware power** (`22.8` vs `21.3 mW`, `+5.4%` PDP, mirroring `16×16` `18/20` vs `F20`) due to `+11` exact Radix-8 LUTs (`TC: 21.34M` vs `19.88M`).
3. **Every Stage 2–5 Hypothesis Was Tested Empirically (No Unverified Claims):**
   - **Confirmed Wins:** Decoupled `F_R8 = F_PPA − 2` (zero-gate negative-`App_radix8` / positive-`Type-A*` bias cancellation!), native UltraScale `CARRY8` (`−0.1 mW` on `16×16`, `−0.5 to −1.2 mW` on `32×32`), zero-cost FIR operand swap (`a=h, b=x`), and `set_max_delay 4.5` placement co-location (`−29.4%` delay on `32×32 F30`).
   - **Documented Negative Results (Rejected Cleanly):** Post-adder constant/sign/Booth compensation on `BC-FABM` (bias overshoot / `<1.8%` MED gain vs adder cost), Booth zero-digit operand isolation `D1`/`D2` (`+67%–69%` power), behavioral inferred `+` carry `A3` (`+29.4%` delay, `+54.6%` PDP), and `9× DONT_TOUCH LUT1` fanout splitting on `b[22/25/28]` (`+11.7%` power, `+12.9%` PDP).

---

## 3. All Seven Required Comparison Graphs (`docs/figures/stage7/`)

1. **MRED vs. LUT:** [1_mred_vs_lut.png](../docs/figures/stage7/1_mred_vs_lut.png)
2. **NMED vs. Delay:** [2_nmed_vs_delay.png](../docs/figures/stage7/2_nmed_vs_delay.png)
3. **NMED vs. Power** (`16×16` SDF glitch-aware + `32×32` zero-delay `100%`-SAIF): [3_nmed_vs_power.png](../docs/figures/stage7/3_nmed_vs_power.png)
4. **MRED vs. PDP:** [4_mred_vs_pdp.png](../docs/figures/stage7/4_mred_vs_pdp.png)
5. **Delay vs. LUT:** [5_delay_vs_lut.png](../docs/figures/stage7/5_delay_vs_lut.png)
6. **Power vs. Delay:** [6_power_vs_delay.png](../docs/figures/stage7/6_power_vs_delay.png)
7. **Application Quality Comparison (JPEG 2-D DCT + 41-Tap FIR):** [7_application_quality_comparison.png](../docs/figures/stage7/7_application_quality_comparison.png)

---

## 4. Related-Work Positioning & Defensible Novelty Assessment (2024–2026)

### 4.1 Direct Comparison vs. Base Paper (Different Tool/Power Conditions Clearly Separated)

| Work | Platform & Tool | Power Methodology | `16×16` LUT / `C8` | `16×16` Logic/Dyn Power | `16×16` Delay | `32×32` LUT / `C8` | `MRED` (`F=18 / 20 / 50`) |
|---|---|---|---|---|---|---|---|
| Guo et al. `FABM` (*IEEE TVLSI*, Mar. 2026, Tables VII–VIII) | `xcvu065`, Vivado `2018.2` | Post-synth **logic power only** | `196 / 8` (`F18`), `184 / 8` (`F20`) | `1.92 / 1.80 mW` (logic) | `6.93 / 6.79 ns` | `606 / 31` (`F50`) | `0.45% / 1.70% / 0.79%` |
| Our `V1` Reproduction (`FABM`) | `xcvu065-ffvc1517-3-e`, Vivado `2026.1` | OOC routed, `100%` SAIF `funcsim` (and SDF `timesim`) | `194 / 8` (`F18`), `183 / 8` (`F20`) | `2.2 / 2.1 mW` CLB (`3.6 / 3.3 mW` dyn; `5.6 / 4.5 mW` SDF) | `3.55 / 3.32 ns` | `604 / 31` (`F50`) | `0.45% / 1.70% / 0.79%` |
| **Our `BC-FABM` (`F_R8 = F_PPA − 2`, native `CARRY8`)** | `xcvu065-ffvc1517-3-e`, Vivado `2026.1` | OOC routed, `100%` SAIF `funcsim` (and SDF `timesim`) | **`202 / 8` (`16/18`), `191 / 8` (`18/20`)** | **`2.1 mW` CLB (`3.5 / 3.3 mW` dyn; `5.6 / 5.1 mW` SDF)** | **`3.47 / 3.43 ns`** | **`615 / 31` (`48/50`)** | **`0.25% / 0.84% / 0.37%`** |

*(DOI reference: Y. Guo, X. Li, X. Luo, H. Sun, H. Waris, and W. Liu, "FPGA-Based Low-Power Signed Approximate Multipliers for Diverse Error-Resilient Applications," IEEE TVLSI, vol. 34, no. 3, pp. 1029–1042, Mar. 2026, doi:10.1109/TVLSI.2026.3654164. Vivado `2018.2` vs `2026.1` delay numbers are NOT directly equivalent due to OOC vs I/O pad path timing and logic-power vs full-dynamic reporting.)*

### 4.2 Defensible Research Contribution (2024–2026 Context)
Recent 2024–2026 FPGA approximate-multiplier literature emphasizes LUT6-native Booth/hard-multiple approximation, partial-product truncation/perforation, constant/conditional error recovery, and `CARRY8`-aware mapping — see [07_literature_and_novelty_report.md](../docs/07_literature_and_novelty_report.md) for full bibliography checks. Because **decoupling two parameters, instantiating `CARRY8`, and swapping operand ports are individually known design techniques**, we make **NO inflated novelty claim** for those building blocks in isolation.

Instead, our **strictly evidence-backed thesis/paper contribution** is:
1. **Discovery & quantification of asymmetric PPG/PPA error-sign cancellation** in Guo et al.'s hybrid radix-8/16 `FABM` architecture (`App_radix8` negative bias driven by `0001`/`1110` vs. `Type-A*` positive residual bias driven by `0000`/`1111`), exploited cleanly by **`F_R8 = F_PPA − 2`** to collapse bias by **`96%–97%` (`16×16`)** and **`58%–83%` (`32×32`)** and halve `MED`/`MRED`/`max|e|` with **zero correction-adder hardware**.
2. **UltraScale-native `CARRY8` retargeting (`SINGLE_CY8`)** yielding repeatable dynamic-power & PDP wins across **both widths** (`−0.1 mW` on `3/3` `16×16` pairs; **`−3.8%` to `−7.1%` power and `−4.9%` to `−8.7%` PDP on `3/3` `32×32` designs** even with `+11–16` LUTs).
3. **Glitch-aware SDF `timesim` validation** revealing that zero-delay `funcsim` masks `Exact_16x16`'s `1.79×` glitch amplification (`3.4 → 6.1 mW`), flipping the power ranking so both `V1` and `BC-FABM` deliver genuine post-route dynamic power (`−8.2%` to `−26.2%`) and PDP (`−14.6%` to `−36.0%`) savings.
4. **End-to-end DSP validation + zero-cost operand-orientation guideline (`a=h, b=x`)**, rescuing `F=20` JPEG edges by **`+5.68 dB`** (3 synthetic images), rescuing **USC-SIPI House (`4.1.05.tiff`, `256×256`)** by **`+1.11 dB` gray / `+1.59 dB` RGB** (`+9.05` / `+11.03 dB` pure multiplier fidelity, `docs/13 §1.4`), and cutting 41-tap FIR MSE by **`10.6×`** (`+8.11 dB` stopband attenuation across 8–16 kHz).
5. **Rigorous negative-result documentation** ruling out post-adder compensation on `BC-FABM`, operand isolation (`+67%–69%` power), inferred `+` carry chains (`+29.4%` delay), and `LUT1` fanout splitting (`+11.7%` power) under identical `100.0%`-SAIF measurement conditions.

---

## 5. Remaining Limitations & Future Work
- **Formal equivalence checking (`formal_equiv/` + `v3/`):** **Completed** using YosysHQ OSS CAD Suite `2026-12-26` (`Yosys 0.72`, `EQY`, `SBY`, `Bitwuzla 0.9.1`, `Z3 4.15.5`) — `69` logged runs (`46 PASS, 16 FAIL, 6 TIMEOUT, 1 ERROR`) plus `6/6` `V3` exhaustive proofs (`2³²` pairs, `24.67 s`), proving `ZERO_B`, `A4` 3-cycle latency, deductive exact `R16_BOOTH`/`ACC_MULT`, and uncovering the **`ZERO_A`** asymmetry (see [formal_verification_report.md](../formal_equiv/reports/formal_verification_report.md) and [17_v3_zero_a_gating_study.md](../docs/17_v3_zero_a_gating_study.md)).
- **32×32 SDF `timesim` glitch-aware power:** **Completed (`Stage 4B`, `Exact_32x32` / `V1_F50` / `BC-FABM 48/50`)** — confirmed `Exact_32x32` doubles (`2.01×`, `15.1 → 30.4 mW`), widening glitch-aware savings to `−25.0%` to `−29.9%` dyn / `−33.2%` to `−36.6%` PDP vs `Exact_32x32` (see [11_v2_power_optimization.md §5](../docs/11_v2_power_optimization.md)). Intermediate `F30/28_30` & `F40/38_40` SDF runs remain optional via `--all`.
- **Dynamic runtime `F` selection (`V2-F`):** Remains deferred pending evidence that MUX/control overhead does not negate `BC-FABM`'s clean `9–10`-level combinational efficiency.
