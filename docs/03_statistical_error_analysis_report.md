# Deliverable 3: Statistical Error-Analysis Report

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

**Datasets:**
- **V1 Baseline (Full 1,000,000 Ordered Pairs per Config):** `<project>/sim/sim_results.csv` (exact arbitrary-precision Python signed int arithmetic).
- **V2 Track B (Independent 100k Train / Val / Test Splits):** [v2_trackB_train_val_test.csv](../v2/accuracy_optimization/v2_trackB_train_val_test.csv).
- **Raw Data Tables:** [v1_full_1M_statistical_metrics.csv](../docs/data/v1_full_1M_statistical_metrics.csv), [v1_quadrant_breakdown.csv](../v1_baseline/RESULTS/error_analysis/v1_quadrant_breakdown.csv), [v1_magnitude_breakdown.csv](../v1_baseline/RESULTS/error_analysis/v1_magnitude_breakdown.csv), [abm16_error_ablation.csv](../v1_baseline/RESULTS/error_analysis/abm16_error_ablation.csv).

---

## 1. Full 1,000,000-Sample V1 Statistical Metrics (All 7 Approximate Configs)

| Config | MED | NMED ($2^{2n-1}$) | MRED (%) | PRED $\le 2\%$ | Error Rate (%) | Exact (%) | Max `\|Error\|` | Mean Signed Error (Bias) | Error Std Dev ($\sigma_e$) | RMSE | Zero-Ref Count |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ABM_16x16_F14` | 19,969.5 | $9.299\times 10^{-6}$ | 0.0474% | 99.678% | 99.51% | 0.49% | 113,654 | −4,674.7 | 25,560 | 25,980 | 0 |
| `ABM_16x16_F16` | 38,249.0 | $1.781\times 10^{-5}$ | 0.1309% | 99.223% | 99.73% | 0.27% | 262,472 | −12,392.4 | 46,820 | 48,430 | 0 |
| `ABM_16x16_F18` | 132,850.8 | $6.186\times 10^{-5}$ | 0.4533% | 97.663% | 99.86% | 0.14% | 879,696 | −43,177.2 | 163,600 | 169,200 | 0 |
| `ABM_16x16_F20` | 530,094.2 | $2.468\times 10^{-4}$ | 1.7027% | 91.701% | 99.92% | 0.08% | 3,716,880 | −175,398.2 | 654,300 | 677,400 | 0 |
| `ABM_32x32_F30` | $1.648\times 10^{10}$ | $1.787\times 10^{-9}$ | 0.000007% | 100.000% | 100.00% | 0.0002% | $7.182\times 10^{10}$ | $-6.475\times 10^{8}$ | $2.297\times 10^{10}$ | $2.298\times 10^{10}$ | 0 |
| `ABM_32x32_F40` | $8.573\times 10^{11}$ | $9.295\times 10^{-8}$ | 0.00131% | 99.996% | 100.00% | 0.00% | $4.822\times 10^{12}$ | $-4.734\times 10^{11}$ | $9.721\times 10^{11}$ | $1.081\times 10^{12}$ | 0 |
| `ABM_32x32_F50` | $6.185\times 10^{14}$ | $6.706\times 10^{-5}$ | 0.7886% | 95.945% | 100.00% | 0.00% | $3.848\times 10^{15}$ | $-2.120\times 10^{14}$ | $7.616\times 10^{14}$ | $7.905\times 10^{14}$ | 0 |

*Exact baselines (`Exact_16x16`, `Exact_32x32`):* Every error metric is identically `0` (`error_rate = 0.00%`, `exact_pct = 100.00%`) across all `1,000,000` samples.

---

## 2. Error vs. Approximation Parameter $F$ (16×16 & 32×32 Separated)
![Error vs F](figures/err_vs_F_16_and_32.png)

- Every +2 increment in $F$ roughly **quadruples** `MED`, $\sigma_e$, `RMSE`, and `max_abs` (exponential $2^F$ scaling once $F \ge 16$ in 16×16).
- Notice $\sigma_e \approx 1.23\text{--}1.39 \times \text{MED}$, indicating a moderately heavy-tailed distribution driven by multi-row error overlap and `0001`/`1110` truncation spikes.

---

## 3. Error vs. Operand Sign Quadrant
![Error vs Sign Quadrant](figures/err_vs_sign_quadrant.png)

- At `16×16 F14`, bias is strongly sign-asymmetric (`+/+` = `+6,730`, `−/−` = `−17,538`).
- By `16×16 F20`, `App_radix8` negative bias dominates all four quadrants (`−159k` to `−190k`).
- This explains why a single constant `+C` fails to eliminate quadrant-level errors and inflates `MRED` by `+22% to +38%`.

---

## 4. Error vs. Operand Magnitude
![Error vs Magnitude](figures/err_vs_magnitude.png)

- Small-magnitude inputs (`0–25%` of full scale, only `~5.6%–6.7%` of uniform pairs) dominate **`MRED`**:
  - `16×16 F20`: **`MRED = 15.83%`** at `0–25%` vs. **`0.40%`** at `75–100%`.
  - `32×32 F50`: **`MRED = 7.88%`** at `0–25%` vs. much smaller relative error at full scale.
- Conversely, large-magnitude inputs dominate `MED` and `max_abs`.

---

## 5. Error vs. Radix-8 Booth Encoding Window (`b[3i+2 : 3i-1]`)
![Error vs Booth Code](figures/err_vs_booth_code.png)

- **Key Root-Cause Discovery:** Of all 16 possible Radix-8 Booth encoding patterns, **only two codes (`0001` and `1110`) generate systematic negative bias**:
  - `0001`: mean = **`−0.4976 × 2^k`**, MAE = `0.4976 × 2^k` (`100%` negative!).
  - `1110`: mean = **`−0.4924 × 2^k`**, MAE = `0.4924 × 2^k` (`100%` negative!).
  - All other 14 codes have mean error ≈ `0`.
- Total row bias = `(-0.5 - 0.5) / 16 = -0.0625 × 2^k` (observed: `−0.0631 × 2^k`), accounting for **~98%** of `App_radix8` bias and **~36%** of `App_radix8` MAE.

---

## 6. Error Histograms & V2 Held-Out Test Comparison
- Full V1 error histograms: [v1_error_histograms.png](../v1_baseline/RESULTS/error_analysis/v1_error_histograms.png).
- V1 bit-accurate ablation chart: [abm16_ablation_med.png](../v1_baseline/RESULTS/error_analysis/abm16_ablation_med.png).
- **BC-FABM Full 1,000,000-Pair Head-to-Head Verification (Identical V1 Stimulus, `0` X/Z):**
  Source: [head_to_head_1M_V1_vs_V2C.csv](../v2/RESULTS/full_1M_validation/head_to_head_1M_V1_vs_V2C.csv).

  | Design (1M Pairs) | MED | NMED ($2^{31}$) | $\sigma_e$ | Bias | MRED (%) | PRED $\le 2\%$ | Max `\|Error\|` |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | `V1_F20` | 530,094 | $2.468\times 10^{-4}$ | 654,300 | −175,398 | 1.7027% | 91.7008% | 3,716,880 |
  | **`V2C_18_20_C8`** | **231,563 (−56.3%)** | **$1.078\times 10^{-4}$** | **311,434 (−52.4%)** | **−5,006 (−97.1%)** | **0.8413% (−50.6%)** | **95.8561% (+4.16 pp)** | **1,673,520 (−55.0%)** |
  | `V1_F18` | 132,851 | $6.186\times 10^{-5}$ | 163,600 | −43,177 | 0.4533% | 97.6634% | 879,696 |
  | **`BC-FABM`** (`V2C_16_18_C8`) | **60,864 (−54.2%)** | **$2.834\times 10^{-5}$** | **80,733 (−50.7%)** | **−1,533 (−96.4%)** | **0.2488% (−45.1%)** | **98.7293% (+1.07 pp)** | **435,875 (−50.5%)** |
  | `V1_F16` | 38,249 | $1.781\times 10^{-5}$ | 46,820 | −12,392 | 0.1309% | 99.2230% | 262,472 |

- **Independent 100k Held-Out Test Split** ([v2_trackB_train_val_test.csv](../v2/accuracy_optimization/v2_trackB_train_val_test.csv)) confirms the identical reduction trend across independent RNG seeds (zero overfitting).
