# 09 — Stage 2: Deep Accuracy Analysis & Error Compensation Investigation

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

This report investigates the root causes of error in `V1` (`FABM`) and `BC-FABM` (`16×16`) multipliers over the full **1,000,000-pair** outer-product dataset (`random_signed_16bit_numbers.txt`, `1,000 × 1,000`), and evaluates constant, sign-quadrant, and Booth-pattern compensation with **strict train/validation/test isolation** (weights fit exclusively on `v2_train_16bit_100k.txt`, evaluated on `v2_val_16bit_100k.txt`, `v2_test_16bit_100k.txt`, and the full `1,000,000`-pair reference set).

Supporting datasets:
- [stage2_error_decomposition_1M.csv](../docs/data/stage2_error_decomposition_1M.csv)
- [stage2_compensation_results.csv](../docs/data/stage2_compensation_results.csv) (`val` / `test` 100k splits)
- [stage2_compensation_eval_1M.csv](../docs/data/stage2_compensation_eval_1M.csv) (zero-leakage evaluation on full 1M)
- [stage2_booth_code_v2c_18_20.csv](../docs/data/stage2_booth_code_v2c_18_20.csv)

---

## 1. Component Error Decomposition (1,000,000 Pairs)

By decoupling `(F_r8, F_s1, F_s2)` in the bit-exact model (`model_abm16_decoupled`, `0` mismatches vs routed `funcsim`), we isolate the exact error contribution of **PPG (`App_radix16` & `App_radix8`)** versus **PPA (`Type-A*` Step 1 & Step 2)**:

| Configuration | `(F_r8, F_s1, F_s2)` | MED | NMED (`2³¹`) | `σ_e` | Mean Signed Bias | MRED (%) | PRED ≤2% (%) | Max `|e|` |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `App_radix16` only | `(0, 0, 0)` | 17,586.2 | `8.19e-6` | 23,451.9 | −4,041.4 | 0.0272 | 99.87 | 74,895 |
| PPG only (`F_r8=16`) | `(16, 0, 0)` | 38,562.8 | `1.80e-5` | 45,299.1 | **−19,671.4** | 0.1139 | 99.28 | 262,472 |
| PPG only (`F_r8=18`) | `(18, 0, 0)` | 131,400.4 | `6.12e-5` | 156,879.3 | **−68,466.7** | 0.3850 | 97.78 | 896,064 |
| PPG only (`F_r8=20`) | `(20, 0, 0)` | 516,668.6 | `2.41e-4` | 624,076.7 | **−263,720.7** | 1.4486 | 92.26 | 3,773,575 |
| PPA only (`F_ppa=18`) | `(0, 18, 18)` | 54,955.0 | `2.56e-5` | 76,197.5 | **+6,732.7** | 0.2302 | 98.83 | 396,370 |
| PPA only (`F_ppa=20`) | `(0, 20, 20)` | 201,368.1 | `9.38e-5` | 294,054.1 | **+30,849.2** | 0.7670 | 96.24 | 1,404,241 |
| Step 1 PPA only | `(18, 20, 0)` | 187,745.2 | `8.74e-5` | 250,431.4 | −55,481.6 | 0.5273 | 96.71 | 1,360,752 |
| Step 2 PPA only | `(18, 0, 20)` | 182,887.3 | `8.52e-5` | 246,257.6 | −22,419.1 | 0.7264 | 96.76 | 1,302,416 |
| `V1_F18` | `(18, 18, 18)` | 132,850.8 | `6.19e-5` | 163,551.3 | **−43,177.2** | 0.4533 | 97.66 | 879,696 |
| `V1_F20` | `(20, 20, 20)` | 530,094.2 | `2.47e-4` | 654,334.7 | **−175,398.2** | 1.7027 | 91.70 | 3,716,880 |
| **`V2C_16_18_C8`** | **`(16, 18, 18)`** | **60,864.4** | **`2.83e-5`** | **80,732.7** | **−1,533.0** | **0.2488** | **98.73** | **435,875** |
| **`V2C_18_20_C8`** | **`(18, 20, 20)`** | **231,563.3** | **`1.08e-4`** | **311,433.6** | **−5,005.9** | **0.8413** | **95.86** | **1,673,520** |

### Key Physical Discovery — Zero-Gate Error Cancellation in `BC-FABM`
1. **`App_radix8` (PPG) dominates `V1` magnitude and carries a strong NEGATIVE bias** (`−68.5k` at `F_r8=18`, `−263.7k` at `F_r8=20`). Comparing `PPG only (18,0,0)` (`MED = 131,400`) to `V1_F18` (`MED = 132,851`) reveals that **`98.9%`** of `V1_F18`'s MED comes from the approximate radix-8 PPG, while `Type-A*` PPA contributes negligible extra MED!
2. **`Type-A*` (PPA) carries an opposite, POSITIVE mean bias** (`+6.7k` at `F_ppa=18`, `+30.8k` at `F_ppa=20`), whereas `App_radix8` is negative.
3. By setting **`F_r8 = F_ppa − 2`**, `BC-FABM` shrinks the dominant PPG error by ~`4×` *and* causes the residual negative `App_radix8` bias to cancel naturally against the positive `Type-A*` bias — collapsing total signed bias by **`−96.4%`** (`V2C_16_18` vs `V1_F18`) and **`−97.1%`** (`V2C_18_20` vs `V1_F20`) with **zero extra correction gates**.
4. **Why `Step 1` vs `Step 2` behave differently:** `Step 1` (`18,20,0`) has higher bias (`−55.5k`) and lower `MRED` (`0.527%`) while `Step 2` (`18,0,20`) drives more `MRED` (`0.726%`) and supplies the stronger positive bias cancellation (`−22.4k` net).

---

## 2. Booth-Pattern Error Profile on `V2C_18_20` (1M Pairs)

Mean signed error partitioned by each 4-bit radix-8 Booth window `{b[off+2], b[off+1], b[off], b[off-1]}` across `PP1`–`PP4` (full 64-row table in [stage2_booth_code_v2c_18_20.csv](../docs/data/stage2_booth_code_v2c_18_20.csv)):

| Booth Window | `PP1` (`off=4`) | `PP2` (`off=7`) | `PP3` (`off=10`) | `PP4` (`off=13`) | Interpretation |
|---|---:|---:|---:|---:|---|
| `0000` | +90,475 | +73,380 | +111,336 | **+132,200** | Positive `Type-A*` residual (`App_radix8` outputs exact `0`) |
| `0001` | **−93,349** | **−76,068** | **−80,175** | **−63,350** | Negative `App_radix8` error (`−0.5 × 2^18` missing LSB addend) |
| `1110` | **−100,569** | **−78,084** | **−78,354** | **−80,902** | Negative `App_radix8` error (symmetric complement of `0001`) |
| `1111` | +118,561 | +103,182 | +109,309 | **+114,232** | Positive `Type-A*` residual (`App_radix8` outputs exact `0`) |
| All other 12 codes | `−27.6k` to `+9.6k` | `−31.5k` to `+1.2k` | `−29.1k` to `+5.0k` | `−39.5k` to `+8.1k` | Near-balanced minor carry/rounding interactions |

> Notice how cleanly `0000`/`1111` (`≈ +100k` to `+132k`, ~`12.5%` occurrence) balance `0001`/`1110` (`≈ −63k` to `−101k`, ~`12.5%` occurrence) across every partial-product row in `V2C_18_20`!

---

## 3. Compensation Experiments (Zero-Leakage Train → Val/Test/1M)

All compensation constants were fit **exclusively** on `v2_train_16bit_100k.txt` (`100,000` independent uniform random pairs):
- **Exp A1 (Constant mean):** `P_new = P_approx + C_mean`
- **Exp A2 (Constant median):** `P_new = P_approx + C_median` *(evaluated on `val`/`test`)*
- **Exp B (Sign-quadrant):** `P_new = P_approx + C(sign_A, sign_B)` (4-entry sign LUT)
- **Exp C1 (Booth shared scalar):** `P_new = P_approx + round(w_shared × cnt_0001_1110)` where `cnt` counts active `0001`/`1110` windows with `F_r8 > off`
- **Exp C2/C3 (Per-row OLS / `|x|≥8192` gated):** *(evaluated on `val`/`test` in [stage2_compensation_results.csv](../docs/data/stage2_compensation_results.csv))*
- **Exp D1 (Exact half-weight):** `P_new = P_approx + 0.5 × 2^{F_r8} × cnt_0001_1110`

### 3.1 Full 1,000,000-Pair Evaluation (Weights Fit Only on `100k` Train)

| Architecture | Method | Train Params | MED | `σ_e` | Mean Bias | MRED (%) | PRED ≤2% (%) | Max `|e|` | Decision |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `V1_F18` | Baseline | — | 132,851 | 163,551 | −43,177 | 0.4533 | 97.66 | 879,696 | Ref |
| `V1_F18` | Exp A1 (`+C`) | `+44,224` | 129,598 | 163,551 | +1,047 | **0.5286 (+16.6%)** | 97.63 | 835,472 | **REJECT** (hurts MRED) |
| `V1_F18` | Exp B (`C(sA,sB)`) | 4 consts | 129,324 | 163,243 | +704 | **0.5293 (+16.8%)** | 97.63 | 833,082 | **REJECT** (hurts MRED) |
| `V1_F18` | **Exp C1 (`w*cnt`)** | **`+99,219`** | **116,442 (−12.4%)** | **147,520** | **+6,135** | **0.3921 (−13.5%)** | **98.00 (+0.34 pp)** | **693,239 (−21.2%)** | **Helps V1** (not BC-FABM) |
| `V1_F18` | Exp D1 (`0.5·2^F·cnt`) | `+131,072` | 118,393 | 148,570 | +21,966 | 0.3973 | 97.95 | 752,715 | Suboptimal vs C1 |
| `V1_F20` | Baseline | — | 530,094 | 654,335 | −175,398 | 1.7027 | 91.70 | 3,716,880 | Ref |
| `V1_F20` | Exp A1 (`+C`) | `+179,286` | 517,616 | 654,335 | +3,888 | **2.0207 (+18.7%)** | 91.77 | 3,537,594 | **REJECT** (hurts MRED) |
| `V1_F20` | Exp B (`C(sA,sB)`) | 4 consts | 517,460 | 654,226 | +3,496 | **2.0210 (+18.7%)** | 91.78 | 3,554,799 | **REJECT** (hurts MRED) |
| `V1_F20` | **Exp C1 (`w*cnt`)** | **`+409,604`** | **460,127 (−13.2%)** | **583,706** | **+28,175** | **1.4321 (−15.9%)** | **92.97 (+1.27 pp)** | **3,061,111 (−17.6%)** | **Helps V1** (not BC-FABM) |
| `V1_F20` | Exp D1 (`0.5·2^F·cnt`) | `+524,288` | 466,179 | 586,317 | +85,173 | 1.4432 | 92.89 | 3,061,111 | Bias overshoot |
| `V2C_16_18_C8` | Baseline | — | 60,864 | 80,733 | **−1,533** | 0.2488 | 98.73 | 435,875 | **KEEP (best tradeoff)** |
| `V2C_16_18_C8` | Exp A1 (`+C`) | `+1,549` | 60,833 | 80,733 | +16 | 0.2516 (+1.1%) | 98.73 | 434,326 | **REJECT** (hurts MRED) |
| `V2C_16_18_C8` | Exp B (`C(sA,sB)`) | 4 consts | 60,248 | 80,119 | −337 | 0.2566 (+3.1%) | 98.72 | 433,530 | **REJECT** (hurts MRED) |
| `V2C_16_18_C8` | Exp C1 (`w*cnt`) | `+14,466` | 59,903 (−1.6%) | 79,689 | **+5,657 (3.7× worse)** | 0.2457 (−1.2%) | 98.74 (+0.01 pp) | 427,458 (−1.9%) | **REJECT** (HW cost > gain) |
| `V2C_16_18_C8` | Exp D1 (`0.5·2^F·cnt`) | `+32,768` | 61,215 | 80,081 | +14,753 | 0.2530 (+1.7%) | 98.69 | 427,458 | **REJECT** (worse overall) |
| `V2C_18_20_C8` | Baseline | — | 231,563 | 311,434 | **−5,006** | 0.8413 | 95.86 | 1,673,520 | **KEEP (best tradeoff)** |
| `V2C_18_20_C8` | Exp A1 (`+C`) | `+5,891` | 231,459 | 311,434 | +885 | 0.8527 (+1.4%) | 95.84 | 1,667,629 | **REJECT** (hurts MRED) |
| `V2C_18_20_C8` | Exp B (`C(sA,sB)`) | 4 consts | 231,254 | 311,239 | +492 | 0.8570 (+1.9%) | 95.84 | 1,670,077 | **REJECT** (hurts MRED) |
| `V2C_18_20_C8` | Exp C1 (`w*cnt`) | `+59,957` | 227,459 (−1.8%) | 306,769 | **+24,792 (5.0× worse)** | 0.8313 (−1.2%) | 95.90 (+0.04 pp) | 1,540,377 (−8.0%) | **REJECT** (HW cost > gain) |
| `V2C_18_20_C8` | Exp D1 (`0.5·2^F·cnt`) | `+131,072` | 233,004 | 308,150 | +60,137 | 0.8569 (+1.9%) | 95.77 | 1,521,743 | **REJECT** (worse overall) |

### 3.2 Validation vs Test Split Sensitivity Note
On the smaller `100k` held-out `val` and `test` splits ([stage2_compensation_results.csv](../docs/data/stage2_compensation_results.csv)), `Exp C1` slightly *worsened* `MRED` on `val` (e.g., `V2C_18_20`: `1.212% → 1.287%`) while slightly improving it on `test` (`1.093% → 1.088%`), because rare near-zero exact products amplify relative-error variance on smaller samples. Evaluating the train-fit weights on the full `1,000,000`-pair dataset resolves this variance cleanly and confirms `Exp C1` yields only `−1.2%` relative `MRED` improvement on `BC-FABM` while worsening mean bias by `3.7×–5.0×`. *(Note: `Exp C2` per-row OLS matched `Exp C1` within `0.1%` MED on `val`/`test`, confirming a single shared scalar captures essentially all linear `0001`/`1110` correlation.)*

---

## 4. Stage 2 Decision

**Do NOT add post-adder compensation hardware to `BC-FABM`.**
1. **Why:** Decoupling `F_r8 = F_ppa − 2` already removes `96.4%–97.1%` of `V1` mean signed bias organically via error cancellation (`App_radix8` negative bias vs `Type-A*` positive bias) and cuts `MED` by **`54%–56%`** at **zero correction-adder cost**.
2. **Hardware sanity check:** Adding 4-window Booth `0001`/`1110` detection + 3-bit popcount + constant shift-add into the final ~14-bit MSB sum would add LUTs, routing, dynamic power, and critical-path carry delay on top of `BC-FABM`'s 9–10 logic levels — completely unjustified for `<1.8%` MED / `−1.2%` MRED when mean bias simultaneously worsens by `3.7×–5.0×`.
3. **Standalone contribution if targeting `V1`:** If someone must keep `F_r8 = F_ppa` (`V1 FABM`), `Exp C1` (`w × cnt_0001_1110`) delivers a genuine `12.4%–13.2%` MED, `13.5%–15.9%` MRED, and `17.6%–21.2%` max-error reduction. However, simply switching to `BC-FABM` beats `V1 + Exp C1` decisively on **every** accuracy metric (`V2C_18_20`: `MED 231.6k` vs `V1_F20+C1 460.1k`, `MRED 0.841%` vs `1.432%`, `PRED 95.86%` vs `92.97%`, `bias −5.0k` vs `+28.2k`) with **no compensation adder**.
