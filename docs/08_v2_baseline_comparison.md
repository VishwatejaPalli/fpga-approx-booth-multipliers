# Stage 1 (`08`): V2 Reference Architecture & Baseline Comparison (`16×16`)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

**Objective:** Lock down the exact validated baseline and identify the best existing V2 configuration prior to further accuracy, timing, power, and `32×32` scalability experiments.

**Validation Standard:**
- **Accuracy:** Identical **1,000,000-pair** signed XSim RTL stimulus (`random_signed_16bit_numbers.txt`, `0` X/Z errors) + **7,921** directed corner cases (`0` X/Z).
- **Hardware:** AMD Vivado `2026.1` (win64), `xcvu065-ffvc1517-3-e`, out-of-context (`OOC`) routed netlists, **100.0% SAIF net matching (`fb = 0` fallback nets)**, `20,000` independent uniform signed pairs at `100 MHz` (`0.1 mW` resolution via exact `DURATION/10` scaling; zero-delay `funcsim` — glitch-aware `timesim` follows in Stage 4).
- **Sources:** [head_to_head_1M_V1_vs_V2C.csv](../v2/RESULTS/full_1M_validation/head_to_head_1M_V1_vs_V2C.csv), [final_16x16_v1_vs_v2.csv](../v2/RESULTS/final_comparison/final_16x16_v1_vs_v2.csv), [all_configurations_summary.csv](../v1_baseline/RESULTS/all_configurations_summary.csv).

---

## 1. Consolidated 1M-Validated Comparison Table (`16×16`)

| Metric | Exact `16×16` | `V1 F14` | `V1 F16` | `V1 F18` | `V1 F20` | **`BC-FABM 16/18` (`C8`)** | **`BC-FABM 18/20` (`C8`)** |
|---|---:|---:|---:|---:|---:|---:|---:|
| `F_r8` / `F_ppa` | exact | 14 / 14 | 16 / 16 | 18 / 18 | 20 / 20 | **16 / 18** | **18 / 20** |
| **MRED (%)** | 0.0000 | 0.0474 | 0.1309 | 0.4533 | 1.7027 | **0.2488** | **0.8413** |
| **NMED ($2^{31}$)** | 0.00 | $9.30\times 10^{-6}$ | $1.78\times 10^{-5}$ | $6.19\times 10^{-5}$ | $2.47\times 10^{-4}$ | **$2.83\times 10^{-5}$** | **$1.08\times 10^{-4}$** |
| **PRED $\le 2\%$ (%)** | 100.00 | 99.6781 | 99.2230 | 97.6634 | 91.7008 | **98.7293** | **95.8561** |
| **MED (LSB)** | 0 | 19,969.5 | 38,249.0 | 132,850.8 | 530,094.2 | **60,864.4** | **231,563.3** |
| **Error Std Dev ($\sigma_e$)** | 0 | 25,559.5 | 46,815.3 | 163,551.4 | 654,334.7 | **80,732.7** | **311,433.6** |
| **Max `\|Error\|` (1M)** | 0 | 113,654 | 262,472 | 879,696 | 3,716,880 | **435,875** | **1,673,520** |
| **Mean Signed Error (Bias)** | 0 | −4,674.7 | −12,392.4 | −43,177.2 | −175,398.2 | **−1,533.0** | **−5,005.9** |
| **Error Rate (%)** | 0.00 | 99.51 | 99.73 | 99.86 | 99.92 | 99.83 | 99.91 |
| **OOC Delay (ns)** | 3.821 | 3.710 | 3.414 | 3.553 | 3.315 | **3.465** | **3.425** |
| **Logic / Route Delay (ns)** | 1.896 / 1.925 | 1.719 / 1.991 | 1.615 / 1.799 | 1.825 / 1.728 | 1.723 / 1.592 | 1.767 / 1.698 | 1.577 / 1.848 |
| **Logic Levels** | 12 | 10 | — | 10 | 10 | 10 | **9** |
| **Dynamic Power (mW)** | 3.4 | 3.9 | 3.6 | 3.6 | 3.3 | **3.5** | **3.3** |
| **CLB Logic / Signals (mW)** | 1.9 / 1.5 | 2.3 / 1.6 | 2.2 / 1.4 | 2.2 / 1.4 | 2.1 / 1.2 | 2.1 / 1.4 | 2.1 / 1.3 |
| **Static Power (W)** | 0.648 | 0.648 | 0.648 | 0.648 | 0.648 | 0.648 | 0.648 |
| **Total Power (W)** | 0.651 | 0.652 | 0.652 | 0.652 | 0.651 | **0.651** | **0.651** |
| **LUT** | 264 | 218 | 206 | 194 | 183 | **202** | **191** |
| **CARRY8** | 25 | 8 | 8 | 8 | 8 | **8** | **8** |
| **PDP (pJ = mW × ns)** | 12.99 | 14.47 | 12.29 | 12.79 | 10.94 | **12.13** | **11.30** |
| **SAIF Match (%)** | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | **100.0%** | **100.0%** |

---

## 2. Identification of the Reference V2 Candidate(s)

Two complementary **Pareto-optimal BC-FABM reference architectures** emerge depending on the target design point:

1. **Primary Efficiency / Low-Power Reference — `V2C_16x16_Fr8_18_Fp_20_C8`:**
   - **Strictly beats `V1 F18`** on every hardware metric (`−3` LUTs, `−0.128 ns` delay, `−0.3 mW` dynamic power, `−11.6%` PDP, `−13.0%` PDP vs. `Exact`), shallowest combinational depth (`9` logic levels).
   - **Matches `V1 F20` dynamic power (`3.3 mW`)** while cutting 1M `MED` by **−56.3%**, `MRED` by **−50.6%**, `bias` by **−97.1%**, `max_abs` by **−55.0%**, and rescuing JPEG DCT edges by **+5.68 dB**.
2. **Primary Accuracy-Per-LUT Reference — `V2C_16x16_Fr8_16_Fp_18_C8`:**
   - **Strictly beats `V1 F18`** on delay (`−2.5%`), dynamic power (`−2.8%`), PDP (`−5.2%`), **and** all error metrics (`MED −54.2%`, `MRED −45.1%`, `bias −96.4%`, `max_abs −50.4%`, `PRED +1.07 pp`) for `+8` LUTs (still **4 fewer LUTs** than `V1 F16`).

**Remaining Weaknesses to Address in Stages 2–5:**
- `BC-FABM 18/20` still has `MRED = 0.8413%` (small-magnitude `0–25%` inputs) and `bias = −5,006` (vs. `0` exact).
- **Routing dominates delay (`49%–54%` @ 16-bit, `58%` @ `32×32 F30`)** due to high-fanout Booth overlap bits (`b[12]` = 44–48 loads @ 16-bit; **`b[28]` = 100 loads @ `32×32 F30`**).
- Zero-delay `funcsim` excludes combinational glitch power (**Stage 4** resolves this with SDF `timesim`).
- `BC-FABM` has not yet been scaled to **`32×32`** (**Stage 5** tests `28/30`, `38/40`, `48/50`).
