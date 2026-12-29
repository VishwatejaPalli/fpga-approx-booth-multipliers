# Final Experimental Report: V1 Fair Baseline Audit, Application Benchmarking & V2 Optimization

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

**Platform:** AMD Vivado `2026.1` (win64) | **FPGA:** `xcvu065-ffvc1517-3-e` (Virtex UltraScale) | **All Hardware Measurements:** Out-of-context (`OOC`) routed netlists, **100.0% SAIF net match (`fb = 0` fallback nets)**, 20,000 independent uniform signed pairs at `100 MHz` (`0.1 mW` resolution via exact `DURATION/10` scaling; zero-delay `funcsim` — excludes combinational glitching).

---

## 1. V1 Baseline (9/9 Validated, `v1_baseline/`)
Raw V1 reports are preserved untouched. Fixing the `xsim` escaped-identifier SAIF wrapper (`\\name\ ` → `name`) lifted SAIF matching from `5%–8%` (`Exact_*`) and `88%–91%` (`ABM_*`) to **`100.0% (fb=0)` on every design**, revealing that the raw V1 `−86.7% to −92.3%` power savings were measurement artifacts.

| Project | LUT | CARRY8 | OOC Delay (ns) | Dyn Power (mW) | PDP (pJ) | vs Exact (LUT / Delay / Dyn / PDP) | SAIF Match |
|---|---:|---:|---:|---:|---:|---|---|
| `Exact_16x16` | 264 | 25 | 3.821 | 3.4 | 12.99 | baseline | 100.0% (564/564) |
| `ABM_16x16_F14` | 218 | 8 | 3.710 | 3.9 | 14.47 | −17.4% / −2.9% / +14.7% / +11.4% | 100.0% (346/346) |
| `ABM_16x16_F16` | 206 | 8 | 3.414 | 3.6 | 12.29 | −22.0% / −10.7% / +5.9% / −5.4% | 100.0% (334/334) |
| `ABM_16x16_F18` | 194 | 8 | 3.553 | 3.6 | 12.79 | −26.5% / −7.0% / +5.9% / −1.5% | 100.0% (322/322) |
| `ABM_16x16_F20` | 183 | 8 | 3.315 | 3.3 | 10.94 | −30.7% / −13.2% / −2.9% / −15.8% | 100.0% (310/310) |
| `Exact_32x32` | 1,032 | 82 | 5.123 | 15.1 | 77.36 | baseline | 100.0% (2,122/2,122) |
| `ABM_32x32_F30` | 818 | 31 | 5.860 | 17.0 | 99.62 | −20.7% / +14.4% / +12.6% / +28.8% | 100.0% (1,262/1,262) |
| `ABM_32x32_F40` | 698 | 31 | 4.822 | 14.8 | 71.37 | −32.4% / −5.9% / −2.0% / −7.7% | 100.0% (1,142/1,142) |
| `ABM_32x32_F50` | 604 | 31 | 4.635 | 13.2 | 61.18 | −41.5% / −9.5% / −12.6% / −20.9% | 100.0% (1,042/1,042) |

- **Corner-case XSim verification (`v1_baseline/RESULTS/corner_cases/`):** All **10/10** configs (`Exact_*`, `ABM_*`, plus `32×32 F=49` boundary) passed with `0` X/Z states.
- **Root-cause ablation (`v1_baseline/RESULTS/error_analysis/`):** `App_radix8` drives **40%–62%** of `16×16` MED at `F=16..20`, specifically via `b[+2:-1] ∈ {0001, 1110}` producing `−0.5 × 2^k` negative truncation bias each.

---

## 2. V2 Isolated Track Results (`16×16`, 100.0% SAIF, `fb = 0`, `xz = 0`)

| Design | Arch / Track | LUT | FF | CARRY8 | Delay (ns) | Dyn (mW) | PDP (pJ) | MED (20k) | MRED % | Outcome |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `Exact_16x16` | Ref. | 264 | 0 | 25 | 3.821 | 3.4 | 12.99 | 0 | 0.000% | Baseline |
| `V1_F18` (`A1`) | V1 `CARRY4` | 194 | 0 | 8 | 3.553 | 3.6 | 12.79 | 131,543 | 0.804% | V1 ref |
| `A2_16x16_F18_CARRY8` | Track A (`CARRY8`) | 194 | 0 | 8 | 3.553 | 3.5 | 12.44 | 131,543 | 0.804% | −0.1 mW vs `A1` |
| `A3_16x16_F18_INFERRED` | Track A (behavioral `+`) | 219 | 0 | 9 | 4.598 | 4.3 | 19.77 | 131,543 | 0.804% | **Rejected** (+29.4% delay) |
| `A4_16x16_F18_PIPE2` | Track A (2-stage pipe)* | 192 | 127 | 8 | 2.456 | 17.4 @333MHz | — | 131,543* | 0.804%* | Separate arch (−30.9% stage delay, 5.2 mW @100 eq.) |
| `D1_16x16_F18_ISO_FREE` | Track D (operand iso.) | 338 | 0 | 8 | 3.849 | 6.0 | 23.09 | 131,543 | 0.804% | **Rejected** (+66.7% power, +74.2% LUT) |
| `D2_16x16_F18_ISO_KEEP` | Track D (iso. kept) | 288 | 0 | 8 | 3.829 | 6.1 | 23.36 | 131,543 | 0.804% | **Rejected** (+69.4% power, +48.5% LUT) |
| `V2_16x16_Fr8_18_Fp_20` | Track B (`CARRY4`) | 191 | 0 | 8 | 3.425 | 3.4 | 11.65 | 231,228 | 1.129% | **Win** (−55.8% MED vs `V1_F20`) |
| **`V2C_16x16_Fr8_18_Fp_20_C8`** | **Combined (B + `CARRY8`)** | **191** | **0** | **8** | **3.425** | **3.3** | **11.30** | **231,228** | **1.129%** | **Best PDP & Power (−13.0% PDP vs Exact, beats F18 on LUT/delay/pwr/PDP)** |
| `V2_16x16_Fr8_16_Fp_18` | Track B (`CARRY4`) | 202 | 0 | 8 | 3.465 | 3.6 | 12.47 | 60,796 | 0.397% | **Win** (−53.8% MED vs `V1_F18`) |
| **`V2C_16x16_Fr8_16_Fp_18_C8`** | **Combined (B + `CARRY8`)** | **202** | **0** | **8** | **3.465** | **3.5** | **12.13** | **60,796** | **0.397%** | **Best Accuracy/LUT (4 fewer LUTs than F16)** |

*\*`A4` is clocked at `3.0 ns` (`333 MHz`, latency = 3 cycles incl. I/O regs); post-GSR `19,969/19,969` samples match `A2` identically.*

- **Full 1,000,000-pair BC-FABM validation (`v2/RESULTS/full_1M_validation/`):** Both winning `BC-FABM` designs + `A2_CARRY8` passed full 1M-pair XSim RTL (`V1` stimulus, `0` X/Z), `7,921` directed signed corner cases (`0` X/Z), `A2_CARRY8 ≡ V1_F18` (`1,000,000/1,000,000`, `0` mismatches), and `model_abm16_decoupled ≡ routed funcsim (20k) ≡ RTL (90,910)` (`0` mismatches):
  - `V2C_18_20_C8` vs `V1_F20` (1M): `MED −56.3%` (`231,563` vs `530,094`), `bias −97.1%` (`−5,006`), `MRED −50.6%` (`0.8413%` vs `1.7027%`), `PRED ≤ 2%: 95.86%` (from `91.70%`), `max_abs −55.0%` (`1.67M` vs `3.72M`), corner `max_abs −35.4%`.
  - `V2C_16_18_C8` vs `V1_F18` (1M): `MED −54.2%` (`60,864` vs `132,851`), `bias −96.4%` (`−1,533`), `MRED −45.1%` (`0.2488%` vs `0.4533%`), `PRED ≤ 2%: 98.73%` (from `97.66%`), `max_abs −50.5%` (`435.9k` vs `879.7k`), corner `max_abs −38.2%`.
- **Held-out 100k test split (`v2/accuracy_optimization/v2_trackB_train_val_test.csv`):** Zero overfitting across independent train/val/test seeds.
- **Native `CARRY8` consistency:** Saved `0.1 mW` in 3/3 paired comparisons (`A1→A2`, `V2_18_20→BC-FABM`, `V2_16_18→BC-FABM`).

---

## 3. Application Benchmarks (`v2/RESULTS/app_benchmarks/`)
- **JPEG 8×8 2-D DCT (Q50, 3 images):** `V2_Fr8=18_Fp=20` rescues `V1_F20` by **+5.68 dB** (`geometric_edges`: `34.82 → 40.50 dB`, `SSIM 0.873 → 0.991`), **+1.43 dB** (`smooth_gradients`), and **+3.26 dB** (`zoneplate_texture`: `32.88 → 36.15 dB`, beating `V1_F18`'s `36.09 dB`). `V2_Fr8=16_Fp=18` matches `V1_F16` within `0.004 dB` with 4 fewer LUTs.
- **40th-Order (41-Tap) Kaiser FIR Filter (`SNR_in = 2.98 dB`, `Exact` `SB_atten = 57.55 dB`):** Pairing V2 decoupled with **zero-cost operand placement** (smaller coefficients `h_q15` on `a`, signal `x_q` on `b`):
  - `V2_Fr8=16_Fp=18 (a=h, b=x)` vs `V1_F18 (a=x, b=h)`: `MSE 1,411 → 211` (**6.7× lower**), `SB_atten 49.88 → 55.42 dB` (**+5.54 dB**).
  - `V2_Fr8=18_Fp=20 (a=h, b=x)` vs `V1_F20 (a=x, b=h)`: `MSE 32,282 → 3,054` (**10.6× lower**), `SB_atten 39.03 → 46.69 dB` (**+7.66 dB**), `SNR_out 19.71 → 19.93 dB`.

---

## 4. Negative Results & Important Limitations
1. **Constant bias compensation (`+C`)** worsens `MRED` by `+22% to +38%` on `16×16` (`+7.3%` on `32×32 F50`) because small products shift disproportionately.
2. **0-LUT `App_radix8` `000 → +1A` flip** eliminates mean bias but explodes `MRED` nearly **10×** (`2.40% → 23.12%`).
3. **`Type-A*` `INIT_PROP_STAR` (`0x1FF8F81FF81F1FF8`)** is already 0-bit optimal for `gen* = I2` (`56/64` exact, zero local bias).
4. **Per-row Booth operand isolation (Track D)** hurts FPGA LUTs (`+49% to +74%`), delay (`+7.8% to +8.3%`), and dynamic power (`+67% to +69%`).
5. **Inferred behavioral `+` carry RTL (`A3`)** breaks single-stage `LUT6 → CARRY8` packing (`+29.4%` delay, `+19.4%` power).
6. **Zero-delay `funcsim` caveat:** Combinational glitching is excluded; post-route `timesim` power is optional future work. Published Guo et al. (IEEE TVLSI 2026) used Vivado `2018.2` on `xcvu065-ffvc1517` (unspecified speed/temp grade), so hardware figures are reported separately in `v2/RESULTS/final_comparison/final_v1_v2_comparison.xlsx`.
7. **Track C (Dynamic `F` selection)** and **32×32 V2 port** remain clean follow-on items once a literature review confirms novelty scope.

---

## 5. Key Artifacts & Outputs
- Unified V1 baseline: `v1_baseline/RESULTS/all_configurations_summary.{csv,xlsx}`
- Final comparison & Pareto plots: `v2/RESULTS/final_comparison/{final_v1_v2_comparison.xlsx, final_16x16_v1_vs_v2.csv, pareto_16x16_nmed_vs_lut.png, pareto_16x16_nmed_vs_delay.png, pareto_16x16_nmed_vs_pdp.png}`
- V2 raw results: `v2/RESULTS/v2_experiments_summary.csv`
- App benchmarks: `v2/RESULTS/app_benchmarks/{v2_jpeg_dct_results.csv, v2_jpeg_dct_comparison.png, v2_fir_operand_orientation.csv, v2_fir_operand_swap_response.png}`
- Presentation: `report/ppt/ALR_Major_Project_Presentation.tex` (compiled to 50-slide PDF)
- Follow-on deliverables completed: **USC-SIPI House `4.1.05.tiff` JPEG DCT** (`BC-FABM 18/20`: `+1.11 dB` gray / `+1.59 dB` RGB over `FABM F=20`, `+9.05` / `+11.03 dB` pure mult. fidelity; `docs/13 §1.4`), **Phase C `R4_BOOTH` + 6 paper designs** (`docs/15`), **Native Vivado deep sign-off** (`docs/16`), **Standalone Formal (`69` runs + `6/6` `V3`)**, and **`V3` `ZERO_A` gating study** (`docs/17`).
