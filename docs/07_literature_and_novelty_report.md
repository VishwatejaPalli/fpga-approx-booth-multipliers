# Deliverable 7: Related-Work Comparison & Novelty Justification

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

> **Caution on Novelty Claims:** No novelty is claimed from merely combining standard techniques (native `CARRY8`, pipelining, or operand isolation). Every published value below is taken verbatim from **Guo et al., IEEE TVLSI, vol. 34, no. 3, Mar. 2026 (Tables VII & VIII)** unless explicitly marked as our own Vivado `2026.1` OOC measurement.

---

## 1. Comprehensive 16×16 Comparison Table

*Group A — Published Results (Guo et al., IEEE TVLSI 2026, Table VII; Vivado `2018.2`, `xcvu065-ffvc1517`, post-synth **logic power** only, delay includes unspecified I/O setup):*

| Work / Design | Architecture | Width | MRED (%) | NMED ($10^{-4}$) | PRED (%) | Delay (ns) | Power (mW, Logic) | LUT / Carry8 | PDP (mW·ns) | FPGA |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Exact Booth (Guo 2026) | Exact Booth | 16 | 0 | 0 | 100 | 7.71 | 2.57 | 286 / 36 | 19.81 | xcvu065 (2018.2) |
| R16-Booth [13] | Exact hybrid R8/R16 (ASIC) | 16 | 0 | 0 | 100 | 7.36 | 3.15 | 454 / 42 | 23.18 | xcvu065 (2018.2) |
| Acc-Mult [27] | Exact Baugh-Wooley (FPGA) | 16 | 0 | 0 | 100 | 7.43 | 3.66 | 209 / 31 | 27.19 | xcvu065 (2018.2) |
| ABM1 (Jiang [18], TC 2016) | Approx. Radix-8 (ASIC) | 16 | 0.05 | 0.11 | 99.85 | 7.67 | 2.77 | 273 / 33 | 21.25 | xcvu065 (2018.2) |
| ABM2-C9 (Jiang [18], TC 2016) | Approx. R8 + 9-LSB trunc. | 16 | 0.07 | 0.22 | 99.68 | 7.53 | 2.74 | 227 / 18 | 20.63 | xcvu065 (2018.2) |
| RAD64 (Leon [19], TVLSI 2018) | Hybrid R16/R4 approx. | 16 | 0.14 | 0.30 | 99.48 | 7.24 | 2.24 | 203 / 33 | 16.22 | xcvu065 (2018.2) |
| Booth-Approx (Ullah [33], TC 2021) | Approx. R4, cascaded carry | 16 | 0.06 | 0.10 | 99.57 | 8.68 | 2.14 | 137 / 16 | 18.58 | xcvu065 (2018.2) |
| AxBM1 (Waris [34], TCAS-II 2021) | Approx. R8, Wallace tree | 16 | 0.35 | 0.20 | 99.05 | 7.69 | 2.42 | 265 / 36 | 18.61 | xcvu065 (2018.2) |
| AxBM2 (Waris [34], TCAS-II 2021) | Approx. R8 + 15-LSB trunc. | 16 | 0.39 | 0.23 | 98.88 | 6.73 | 2.10 | 188 / 11 | 14.13 | xcvu065 (2018.2) |
| Truncation-14 (Frustaci [22], 2020) | Dynamic truncation + comp. | 16 | 0.14 | 0.08 | 99.33 | 6.96 | 2.51 | 322 / 23 | 17.47 | xcvu065 (2018.2) |
| Truncation-16 (Frustaci [22], 2020) | Dynamic truncation + comp. | 16 | 0.62 | 0.39 | 98.21 | 6.96 | 2.28 | 322 / 23 | 15.87 | xcvu065 (2018.2) |
| **Guo et al. FABM ($f=14$)** | Hybrid R8/R16 + Type-A* | 16 | 0.05 | 0.09 | 99.68 | 7.00 | 2.17 | 220 / 8 | 15.19 | xcvu065 (2018.2) |
| **Guo et al. FABM ($f=18$)** | Hybrid R8/R16 + Type-A* | 16 | 0.45 | 0.62 | 97.66 | 6.93 | 1.92 | 196 / 8 | 13.31 | xcvu065 (2018.2) |
| **Guo et al. FABM ($f=20$)** | Hybrid R8/R16 + Type-A* | 16 | 1.70 | 2.47 | 91.70 | 6.79 | 1.80 | 184 / 8 | 12.22 | xcvu065 (2018.2) |

*Group B — Our Measured Results (Vivado `2026.1`, `xcvu065-ffvc1517-3-e`, **OOC routed**, **100.0% SAIF (`fb = 0`)**, `CLB Logic` power listed in parens beside total dynamic power — **do not mix directly with Group A delays/powers without noting methodology difference**):*

| Design | Architecture | Width | MRED (%) | NMED ($10^{-4}$) | PRED (%) | OOC Delay (ns) | Dyn (CLB) (mW) | LUT / Carry8 | PDP (pJ) | FPGA |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `Exact_16x16` | Inferred `a*b` (`use_dsp="no"`) | 16 | 0 | 0 | 100 | 3.821 | 3.4 (1.9) | 264 / 25 | 12.99 | xcvu065-3-e (2026.1) |
| **Our V1 `FABM F14`** | Reprod. Guo 2026 (`CARRY4`) | 16 | 0.0474 | 0.093 | 99.68 | 3.710 | 3.9 (2.3) | 218 / 8 | 14.47 | xcvu065-3-e (2026.1) |
| **Our V1 `FABM F18`** | Reprod. Guo 2026 (`CARRY4`) | 16 | 0.4533 | 0.619 | 97.66 | 3.553 | 3.6 (2.2) | 194 / 8 | 12.79 | xcvu065-3-e (2026.1) |
| **Our V1 `FABM F20`** | Reprod. Guo 2026 (`CARRY4`) | 16 | 1.7027 | 2.468 | 91.70 | 3.315 | 3.3 (2.1) | 183 / 8 | 10.94 | xcvu065-3-e (2026.1) |
| **Our BC-FABM `16/18_C8`** | **Decoupled ($F_{r8}{=}16, F_{ppa}{=}18$) + `CARRY8`** | 16 | **0.2488** | **0.2834** | **98.73** | **3.465** | **3.5 (2.1)** | **202 / 8** | **12.13** | xcvu065-3-e (2026.1) |
| **Our BC-FABM `18/20_C8`** | **Decoupled ($F_{r8}{=}18, F_{ppa}{=}20$) + `CARRY8`** | 16 | **0.8413** | **1.0783** | **95.86** | **3.425** | **3.3 (2.1)** | **191 / 8** | **11.30** | xcvu065-3-e (2026.1) |

*All Group B accuracy metrics (`V1` and `BC-FABM`) are from full **1,000,000-pair** XSim RTL simulations using the identical V1 signed stimulus (`0` X/Z errors).*

---

## 2. 32×32 Comparison Table (Guo et al. Table VIII vs. Our V1 Fair OOC)

| Work / Design | MRED ($10^{-6}$) | NMED ($10^{-7}$) | PRED (%) | Delay (ns) | Power (mW) | LUT / Carry8 | PDP | Platform |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Exact Booth (Guo 2026) | 0 | 0 | 100 | 7.58 | 10.74 (logic) | 1064 / 85 | 81.41 | xcvu065 (2018.2) |
| Booth-Approx [33] | 0.02 | 0.02 | 100 | 13.66 | 9.08 (logic) | 529 / 64 | 124.03 | xcvu065 (2018.2) |
| Guo `FABM (f=30)` | 0.07 | 0.02 | 100 | 8.20 | 8.74 (logic) | 822 / 31 | 71.67 | xcvu065 (2018.2) |
| Guo `FABM (f=50)` | 7886 | 670.60 | 95.94 | 8.03 | 6.53 (logic) | 606 / 31 | 52.44 | xcvu065 (2018.2) |
| Our `Exact_32x32` | 0 | 0 | 100 | 5.123 | 15.1 (8.3 CLB) | 1032 / 82 | 77.36 | xcvu065-3-e (2026.1 OOC) |
| Our V1 `FABM F30` | 0.0694 | 0.0179 | 100.00 | 5.860 | 17.0 (9.0 CLB) | 818 / 31 | 99.62 | xcvu065-3-e (2026.1 OOC) |
| Our V1 `FABM F50` | 7885.56 | 670.59 | 95.94 | 4.635 | 13.2 (7.8 CLB) | 604 / 31 | 61.18 | xcvu065-3-e (2026.1 OOC) |

---

## 3. Research Taxonomy & Defensible Contribution Framing

| Category | Representative Works | Distinction from Our V2 Work |
|---|---|---|
| Approximate Radix-4/8 PPGs | Jiang [18], Ullah [33], Waris [34] | Single approximation boundary or uniform truncation; do not decouple PPG vs. overlap-parallel PPA cutoffs |
| Truncation & Bias Compensation | Li [24], Wang [25], Frustaci [22], Aizaz [23] | Add constant/probabilistic correction terms (which we showed worsen `MRED` by `+22%–38%` in FABM) |
| Hybrid-Radix FPGA Multipliers | Leon [19], Guo et al. (TVLSI 2026) | Guo et al. couples `App_radix8` and `Type-A*` PPA under a single parameter `F` |
| Adaptive Precision | Masadeh [6], Frustaci [22] | Runtime control muxing (Track C — deferred) |

### What Our Team Can Defensibly Claim (vs. Cannot Claim)
- **Defensible contributions (backed by measured Vivado `2026.1` evidence):**
  1. **Rigorous reproducibility & measurement audit** of Guo et al. (2026): corrected 3 RTL bugs, exposed `xsim` escaped-identifier SAIF failure (`5%–8%` → `100.0%`, `fb = 0`), isolated `OOC` fabric delay, and quantified exact baseline gap (`Exact_16x16`: `264 LUT / 25 C8` inferred vs `286 / 36` Booth).
  2. **Root-cause error-balance insight:** Quantified that `App_radix8` codes `0001`/`1110` drive `40%–62%` of `MED` and nearly all negative bias, whereas `INIT_PROP_STAR` is already optimal for `gen* = I2` — motivating **decoupled partitioning ($F_{r8} = F_{ppa} - 2$)** with native `CARRY8`.
  3. **Zero-cost operand-placement asymmetry finding:** Placing smaller sparse FIR coefficients on `a` (rather than `b`) under decoupled V2 cuts 41-tap FIR MSE by **6.7×–10.6×** and raises stopband attenuation by **+5.5 to +7.7 dB** with zero extra LUTs.
  4. **Evidence-backed negative results for FPGAs:** Demonstrated that per-row Booth operand isolation (`+67%–69%` power), behavioral inferred `+` carry RTL (`+29.4%` delay), constant bias shifting (`+22%–38%` `MRED`), and `000→+1A` LUT flipping (`~10×` `MRED`) all degrade performance on Virtex UltraScale.
- **Not claimed:** Architectural novelty of `CARRY8`, pipelining, or standalone approximate Booth encoding. A full systematic survey of post-2025 IEEE TCAS/TVLSI FPGA approximate multipliers is recommended before submitting a journal manuscript.
