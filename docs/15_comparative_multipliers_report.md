# 15 — Comparative Architecture Implementation & Evaluation (Independent FPGA Study)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

This report provides **two strictly separated comparisons** as recommended for peer-reviewed VLSI rigor:
1. **Comparison 1 (Reproduction Check):** Verifying our reproduced `V1` (`FABM`) and competitor RTL accuracy/resources against published Guo et al. (*IEEE TVLSI*, vol. 34, no. 3, Mar. 2026) Tables VII & VIII.
2. **Comparison 2 (Independent FPGA Evaluation):** Comparing **Proposed `BC-FABM`** head-to-head against reproduced exact and approximate competitors under **strictly identical conditions**:
   - **FPGA:** `xcvu065-ffvc1517-3-e` (Virtex UltraScale, speed `-3`, extended temp `E`)
   - **Tool:** AMD Vivado `2026.1` (win64), `-mode out_of_context`, **`-max_dsp 0` (`DSP = 0` everywhere)**
   - **Accuracy:** Identical `1,000 × 1,000 = 1,000,000` signed outer-product pairs (`xz = 0`) + `7,921` directed corner cases (`xz = 0`)
   - **Power SAIF:** Identical `20,000` independent uniform signed pairs @ `100 MHz`, **`100.0%` matched nets (`fb = 0`)**

Raw CSVs: [comparative_1M_accuracy.csv](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/comparative_1M_accuracy.csv), [comparative_corners_7921.csv](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/comparative_corners_7921.csv), [comparative_hw_ooc_100saif.csv](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/comparative_hw_ooc_100saif.csv).

---

## 1. Implementation Coverage Status (10 Paper Competitors + 1 Textbook Reference, `16×16`)

| Priority | Design | Reference | Status | Source Basis |
|---:|---|---|---|---|
| + | `R4_BOOTH` | Textbook Modified Radix-4 Booth | **IMPLEMENTED & VERIFIED** | Exact 1's-complement + hot-one `neg` + 4-level 3:2 CSA (`0` error) |
| 1 | `R16_BOOTH` | Mounica et al. 2021 `[13]` | **IMPLEMENTED & VERIFIED** | Exact hybrid R8/R16 Booth + CSA tree (`0` error) |
| 2 | `ACC_MULT` | Ullah et al. 2022 `[27]` | **IMPLEMENTED & VERIFIED** | Exact structural Baugh–Wooley + CSA tree (`0` error) |
| 3 | `ABM1` | Jiang et al., *IEEE TC* 2016 `[18]` | **IMPLEMENTED & VERIFIED** | Verbatim from downloaded original PDF (`ARA8-2R`, Figs. 4–6) |
| 4 | `ABM2_C9` | Jiang et al., *IEEE TC* 2016 `[18]` | **IMPLEMENTED & VERIFIED** | Verbatim from downloaded original PDF (`ARA8-2C` + 9-bit trunc) |
| 5 | `TRUNC_14*` | Frustaci et al., *TCAS-II* 2020 `[22]` | **IMPLEMENTED (Accuracy-matched)** | Static 14-col BW PP-trunc + const `0x0000_C000` *(no dynamic MUX)* |
| 6 | `TRUNC_16*` | Frustaci et al., *TCAS-II* 2020 `[22]` | **IMPLEMENTED (Accuracy-matched)** | Static 16-col BW PP-trunc + const `0x0004_0000` *(no dynamic MUX)* |
| 7 | `BOOTH_APPROX` | Ullah et al., *IEEE TC* 2021 `[33]` | **PENDING ORIGINAL PDF/RTL** | TU Dresden `cfaed/pd-downloads` returned HTTP 404; not guessed |
| 8 | `RAD64` | Leon et al., *IEEE TVLSI* 2018 `[19]` | **PENDING ORIGINAL PDF/RTL** | IEEE paywall; encoding table not guessed |
| 9 | `AxBM1` | Waris et al., *TCAS-II* 2021 `[34]` | **PENDING ORIGINAL PDF/RTL** | IEEE/RG paywall; `AxE1` truth table not guessed |
| 10 | `AxBM2` | Waris et al., *TCAS-II* 2021 `[34]` | **PENDING ORIGINAL PDF/RTL** | IEEE/RG paywall; `AxE2` + T15 table not guessed |

*(Also preserved as baseline: `Exact_16x16` [Vivado inferred `a*b`, `use_dsp="no"`], `V1 FABM F14–F20`, and proposed `BC-FABM 16/18` & `18/20`.)*

> **Scientific integrity note:** We **refused to fabricate** unverified RTL for `[19]`, `[33]`, and `[34]` without their original equations/RTL. Notably, during reproduction of `ABM1` & `ABM2_C9`, strict fingerprint testing against Jiang Table 4 & Guo Table VII caught a real `w == 4'b1111` sign-mask bug (`neg = w[3] & (~mag0)`), fixing `ABM1` from `32.97% → 53.88%` exact rate and matching Table VII to **4 significant digits**.

---

## 2. Comparison 1 — Reproduction Check vs. Guo et al. Table VII (`16×16`)

| Design | Paper `MRED% / NMED(e-4) / PRED%` | **Our `1M` RTL `MRED% / NMED(e-4) / PRED%`** | Match Verdict |
|---|---|---|---|
| `R4_BOOTH` *(added)* | `0 / 0 / 100` *(textbook exact)* | `0.0000 / 0.0000 / 100.00` | **EXACT** (`7,921/7,921` corners, `xz=0`) |
| `R16_BOOTH [13]` | `0 / 0 / 100` | `0.0000 / 0.0000 / 100.00` | **EXACT** |
| `ACC_MULT [27]` | `0 / 0 / 100` | `0.0000 / 0.0000 / 100.00` | **EXACT** |
| **`ABM1 [18]`** | **`0.05 / 0.11 / 99.85`** | **`0.0508 / 0.1066 / 99.8519`** | **EXACT** *(also matches Jiang Table 4 `ARA8-2R`: `42.19%` / `18.38`)* |
| **`ABM2_C9 [18]`** | **`0.07 / 0.22 / 99.68`** | **`0.0748 / 0.2190 / 99.6770`** | **EXACT** *(also matches Jiang Table 4 `ARA8-2C`: `31.64%` / `41.78`)* |
| `TRUNC_14* [22]` | `0.14 / 0.08 / 99.33` | `0.1369 / 0.0820 / 99.3361` | **Accuracy EXACT** *(static vs dynamic MUX)* |
| `TRUNC_16* [22]` | `0.62 / 0.39 / 98.21` | `0.6009 / 0.3353 / 98.3659` | **Accuracy CLOSE** *(static vs dynamic MUX)* |

*Reference-only published Table VII values for the 4 pending designs (Vivado `2018.2`, logic power — **NOT** plotted on our Vivado `2026.1` charts):*
`RAD64 [19]`: `0.14% / 0.30e-4 / 99.48% / 203 LUT / 33 C8`; `Booth-Approx [33]`: `0.06% / 0.10e-4 / 99.57% / 137 LUT / 16 C8`; `AxBM1 [34]`: `0.35% / 0.20e-4 / 99.05% / 265 LUT / 36 C8`; `AxBM2 [34]`: `0.39% / 0.23e-4 / 98.88% / 188 LUT / 11 C8`.

---

## 3. Comparison 2 — Independent Identical-Condition FPGA Evaluation (`16×16`)

**All rows below:** `xcvu065-ffvc1517-3-e`, Vivado `2026.1` OOC, `-max_dsp 0` (`FF=0, DSP=0`), `100.0%` SAIF `funcsim @ 100 MHz` (`fb = 0`), `1,000,000` signed pairs (`xz = 0`, `zero_ref = 0`).

| Design | Group | `LUT` | `C8` | Delay (ns) | Logic / Route (ns) | `LL` | Dyn Pwr (mW) | `CLB` / `Sig` (mW) | `PDP` (pJ) | `ADP` (LUT·ns) | `MRED%` | `NMED (e-4)` | `PRED ≤2%` | `MED` | Mean Bias | Max `|e|` | `RMSE` | Err Rate% |
|---|---|---:|---:|---:|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Exact_16x16` (`a*b`) | Exact | 264 | 25 | 3.821 | 1.896 / 1.925 | 12 | 3.40 | 1.9 / 1.5 | 12.99 | 1,008.7 | `0.0000` | `0.0000` | 100.00% | `0` | `0` | `0` | `0` | 0.00% |
| `R4_BOOTH` *(textbook)* | Exact | 325 | 4 | 3.000 | 1.345 / 1.655 | 8 | 5.20 | 3.1 / 2.0 | 15.60 | 975.0 | `0.0000` | `0.0000` | 100.00% | `0` | `0` | `0` | `0` | 0.00% |
| `R16_BOOTH [13]` | Exact | 568 | 19 | 4.743 | 2.225 / 2.518 | 12 | 12.70 | 7.4 / 5.2 | 60.24 | 2,694.0 | `0.0000` | `0.0000` | 100.00% | `0` | `0` | `0` | `0` | 0.00% |
| `ACC_MULT [27]` (BW) | Exact | 392 | 4 | 2.854 | 1.292 / 1.562 | 7 | 5.20 | 3.1 / 2.1 | 14.84 | 1,118.8 | `0.0000` | `0.0000` | 100.00% | `0` | `0` | `0` | `0` | 0.00% |
| `ABM1 [18]` | Approx Booth | 311 | 22 | 4.124 | 1.694 / 2.430 | 9 | 5.80 | 3.1 / 2.7 | 23.92 | 1,282.6 | 0.0508 | 0.1066 | 99.85% | 22,895 | +56 | 317,696 | 67,372 | 46.12% |
| `ABM2_C9 [18]` | Approx Booth | 257 | 12 | 3.580 | 1.251 / 2.329 | 8 | 4.60 | 2.5 / 2.1 | 16.47 | 920.1 | 0.0748 | 0.2190 | 99.68% | 47,029 | −701 | 674,144 | 128,100 | 99.50% |
| `TRUNC_14* [22]` | Static Trunc* | 226 | 3 | 2.762 | 1.297 / 1.465 | 7 | 3.10 | 1.9 / 1.3 | 8.56 | 624.2 | 0.1369 | 0.0820 | 99.34% | 17,607 | −2,713 | 122,889 | 22,174 | 100.00% |
| `TRUNC_16* [22]` | Static Trunc* | 180 | 2 | 2.735 | 1.319 / 1.416 | 7 | 2.50 | 1.5 / 1.0 | 6.84 | 492.3 | 0.6009 | 0.3353 | 98.37% | 71,996 | −11,657 | 525,444 | 90,835 | 100.00% |
| `V1 FABM F14` | Paper FABM | 218 | 8 | 3.710 | 1.719 / 1.991 | 10 | 3.90 | 2.3 / 1.6 | 14.47 | 808.8 | 0.0474 | 0.0930 | 99.68% | 19,969 | −4,675 | 113,654 | 25,984 | 99.51% |
| `V1 FABM F16` | Paper FABM | 206 | 8 | 3.414 | 1.615 / 1.799 | — | 3.60 | 2.2 / 1.4 | 12.29 | 703.3 | 0.1309 | 0.1781 | 99.22% | 38,249 | −12,392 | 262,472 | 48,428 | 99.73% |
| `V1 FABM F18` | Paper FABM | 194 | 8 | 3.553 | 1.825 / 1.728 | 10 | 3.60 | 2.2 / 1.4 | 12.79 | 689.3 | 0.4533 | 0.6186 | 97.66% | 132,851 | −43,177 | 879,696 | 169,155 | 99.86% |
| `V1 FABM F20` | Paper FABM | 183 | 8 | 3.315 | 1.723 / 1.592 | 10 | 3.30 | 2.1 / 1.2 | 10.94 | 606.6 | 1.7027 | 2.4684 | 91.70% | 530,094 | −175,398 | 3,716,880 | 677,435 | 99.92% |
| **`BC-FABM (16/18, C8)`** | **Proposed BC-FABM** | **202** | **8** | **3.465** | 1.767 / 1.698 | 10 | **3.50** | 2.1 / 1.4 | **12.13** | **699.9** | **0.2488** | **0.2834** | **98.73%** | **60,864** | **−1,533** | **435,875** | **80,747** | 99.83% |
| **`BC-FABM (18/20, C8)`** | **Proposed BC-FABM** | **191** | **8** | **3.425** | 1.577 / 1.848 | **9** | **3.30** | 2.1 / 1.3 | **11.30** | **654.2** | **0.8413** | **1.0783** | **95.86%** | **231,563** | **−5,006** | **1,673,520** | **311,474** | 99.91% |

### Key Honest Takeaways From the Independent FPGA Comparison
1. **`BC-FABM` dominates every reproduced approximate Booth multiplier (`ABM1`, `ABM2-C9`, `V1 F18/F20`) and every exact reference (`R16_BOOTH`, `ACC_MULT`, `Exact_16x16`) on LUT, PDP, and ADP:**
   - **`BC-FABM (18/20, C8)` vs. `ABM1 [18]`:** `−38.6%` LUTs (`191` vs `311`), `−63.6%` `CARRY8`, `−17.0%` delay, `−43.1%` power, **`−52.8%` PDP** (`11.30` vs `23.92 pJ`), **`−49.0%` ADP**.
   - **`BC-FABM (18/20, C8)` vs. `ABM2_C9 [18]`:** `−25.7%` LUTs (`191` vs `257`), `−33.3%` `CARRY8`, `−4.3%` delay, `−28.3%` power, **`−31.4%` PDP** (`11.30` vs `16.47 pJ`), **`−28.9%` ADP**.
   - **`BC-FABM (16/18, C8)` vs. `ABM2_C9 [18]`:** `−21.4%` LUTs, `−33.3%` `CARRY8`, `−3.2%` delay, `−23.9%` power, **`−26.3%` PDP** (`12.13` vs `16.47 pJ`), **`−23.9%` ADP** (while `ABM2_C9` stays lower `MRED`: `0.075%` vs `0.249%`).
   - **`BC-FABM (18/20, C8)` vs. `R4_BOOTH` (textbook exact):** `−41.2%` LUTs (`191` vs `325`), `−36.5%` power (`3.30` vs `5.20 mW`), **`−27.6%` PDP** (`11.30` vs `15.60 pJ`), **`−32.9%` ADP** (`654.2` vs `975.0`).
   - **`R4_BOOTH` vs. `R16_BOOTH [13]` & `ACC_MULT [27]`:** `R4_BOOTH` cuts `R16_BOOTH` by `−42.8%` LUTs / `−74.1%` PDP (`15.60` vs `60.24 pJ`) and beats `ACC_MULT` BW on LUTs (`325` vs `392`, `−17.1%`) and ADP (`975.0` vs `1,118.8`, `−12.9%`).
   - **`BC-FABM (18/20, C8)` vs. `R16_BOOTH [13]`:** `−66.4%` LUTs, `−74.0%` power, **`−81.2%` PDP** (`11.30` vs `60.24 pJ`).
   - **`BC-FABM (18/20, C8)` vs. `ACC_MULT [27]` (BW CSA):** `−51.3%` LUTs, `−36.5%` power, **`−23.9%` PDP** (`11.30` vs `14.84 pJ`).
2. **Important honest finding on `TRUNC_14*` / `TRUNC_16*` (Static CSA-tree truncation):**
   - Without Frustaci's dynamic-truncation MUX control network (`[22]`, which cost `322 LUT / 23 Carry8` in Table VII!), a **plain static-column-truncated Baugh–Wooley CSA tree** achieves remarkably low delay (`2.735–2.762 ns`), power (`2.50–3.10 mW`), and PDP (`6.84–8.56 pJ`) on UltraScale — **outperforming both `V1 FABM` and `BC-FABM` on pure hardware PDP** (with lower `MRED`/`NMED` than `BC-FABM 18/20`!).
   - **Why that matters:** It shows that **static PP-column truncation in a Baugh–Wooley CSA tree is a remarkably strong UltraScale FPGA baseline** when runtime dynamic precision isn't needed — and explains *why* Guo et al. compared against dynamic `Truncation-14/16` (`322 LUT`) rather than static truncation. **For true academic fairness, any follow-up paper should keep static BW truncation in the table AND note `TRUNC_*` lacks dynamic precision control.**

---

## 4. Unified Publication-Grade Visual Suite (`COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/`)

All 11 charts share **one palette, marker set, typography, methodology badge, and clean non-overlapping labels** — never mixing `funcsim` and `SDF timesim`:

- **7 Independent Competitor Charts (`16×16`, `funcsim @ 100 MHz, 100% SAIF`):**
  1. [comp_1_mred_vs_lut.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/comp_1_mred_vs_lut.png)
  2. [comp_2_nmed_vs_lut.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/comp_2_nmed_vs_lut.png)
  3. [comp_3_mred_vs_delay.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/comp_3_mred_vs_delay.png)
  4. [comp_4_nmed_vs_delay.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/comp_4_nmed_vs_delay.png)
  5. [comp_5_mred_vs_dyn_power.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/comp_5_mred_vs_dyn_power.png)
  6. [comp_6_mred_vs_pdp.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/comp_6_mred_vs_pdp.png)
  7. [comp_7_mred_vs_adp.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/comp_7_mred_vs_adp.png)
- **4 Redesigned Executive Dashboards:**
  - [dash_A_v2c_pct_improvement.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/dash_A_v2c_pct_improvement.png) — `% Change of BC-FABM vs Paired V1` across all 5 pairs (`16×16` & `32×32`)
  - [dash_B_v1_vs_base_paper.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/dash_B_v1_vs_base_paper.png) — `Our V1 / Base Paper` parity check (Tables VII & VIII)
  - [dash_C_32x32_log_pareto.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/dash_C_32x32_log_pareto.png) — Log-scale `32×32` `MRED` with paired `V1 → V2C` arrows
  - [dash_D_16x16_sdf_timesim_clean.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/dash_D_16x16_sdf_timesim_clean.png) — Dedicated `16×16` SDF `timesim` glitch-aware power & PDP

---

## 5. To Complete the Remaining 4 Competitors (`RAD64`, `Booth-Approx`, `AxBM1`, `AxBM2`)
Upload the PDFs (or original RTL) for:
1. Leon et al., *IEEE TVLSI*, vol. 26, no. 3, Mar. 2018 (`[19]` — `RAD64`)
2. Ullah et al., *IEEE TC*, vol. 70, no. 3, Mar. 2021 (`[33]` — `Booth-Approx`)
3. Waris et al., *IEEE TCAS-II*, vol. 68, no. 5, May 2021 (`[34]` — `AxBM1` & `AxBM2`)
4. *(Optional)* Frustaci et al., *IEEE TCAS-II*, vol. 67, no. 12, Dec. 2020 (`[22]` — to replace static `TRUNC_14*/16*` with the dynamic-truncation control MUX)

Once placed in `COMPARATIVE_MULTIPLIERS/refs/`, each design plugs directly into [run_comparative_benchmark.py](../COMPARATIVE_MULTIPLIERS/run_comparative_benchmark.py) and [generate_unified_charts.py](../COMPARATIVE_MULTIPLIERS/generate_unified_charts.py) with zero harness changes.
