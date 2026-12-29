# Detailed Implementation Plan: V1 Baseline Audit, Application Benchmarking & V2 Optimization

> **Execution Status (Updated Dec 2026):** **ALL Phases 1–4 + Stages 1–7 + Stage 4B (`32×32` SDF `timesim`) + Phase C (`7/10` independent competitors, incl. `R4_BOOTH`) + Standalone Formal Verification (`69` runs + `6/6` `V3` proofs) + `V3` `ZERO_A` Hardware Gating Study + `33` IEEE TVLSI-style charts are COMPLETE.** The proposed architecture is formally named **`BC-FABM`** (*Bias-Cancelled FABM*; internal CSV/folder IDs remain `V2C_*`). See [docs/README.md](docs/README.md) (`01`–`17`) and the **50-slide presentation** (report/ppt/ALR_Major_Project_Presentation.pdf *(excluded from repo)*).
>
> | Plan Item | Status | Evidence |
> |---|---|---|
> | Phase 1: V1 consolidation, `100.0%` SAIF OOC, `1M` + corners, `9/9` sub-blocks | **DONE** | `v1_baseline/RESULTS/`, `docs/01`–`04`, `06` |
> | Phase 2: JPEG 2-D DCT (3 imgs, Q50) & 40th-order (41-tap) FIR | **DONE** | `docs/13_v2_application_validation.md` |
> | Phase 3 — Track B (`B1`/`B2`/`B3`): Stage 2 error decomp, zero-gate `F_R8=F_PPA-2` (**`BC-FABM`**), rejected `Exp A1/B/C1` | **DONE** | `docs/09_v2_accuracy_optimization.md` |
> | Phase 3 — Track A (`A1`/`A2`/`A3`, `A4` pipe2, Stage 3 `32×32 F30` timing/fanout) | **DONE** | `docs/05`, `docs/10_v2_timing_optimization.md` |
> | Phase 3 — Track D (`D1`/`D2` iso. rejected) + **Stage 4 (`16×16`) & 4B (`32×32`) SDF `timesim`** | **DONE** | `docs/11_v2_power_optimization.md` |
> | Phase 3 — Stage 5: `32×32` `BC-FABM` (`V2C`) scalability (`3M` RTL + `102,675` corners) | **DONE** | `docs/12_v2_32x32_scalability.md` |
> | Phase 3 — Track C (`V2-F` dynamic `F` selection) | **DEFERRED** | Optional follow-on |
> | Phase 4: Final comparison + **33 IEEE TVLSI-style charts** + **Phase C (`R4_BOOTH` + `6` paper designs)** | **DONE** | `docs/14`, `docs/15`, `COMPARATIVE_MULTIPLIERS/` |
> | Native Vivado `2026.1` Sign-Off (`DRC`, `Meth`, `Carry`, `QoR`, `Hier SDF Power`) | **DONE** | `docs/16_native_vivado_deep_analysis.md` (`13/13` DCPs clean) |
> | Standalone Formal Verification (`Yosys`/`EQY`/`SBY` + `Bitwuzla`) | **DONE** | `formal_equiv/` (`69` runs: `46 PASS, 16 FAIL, 6 TIMEOUT, 1 ERROR`) |
> | `V3` `ZERO_A` Hardware Gating Study (`BC-FABM-OG` / `BC-FABM-BG`) | **DONE** | `v3/`, `docs/17_v3_zero_a_gating_study.md` (`6/6` formal PASS; retain `BC-FABM` port-`b` rule) |
> | Remaining optional items | **OPEN** | `4/10` paywalled PDFs (`[19],[33],[34]`), `F30/F40` `32×32` SDF (`--all`), recompiling PPT with refreshed IEEE-style charts |

This plan strengthens the four-phase roadmap with fair-comparison rules, corrected application metrics, isolated `v2/` experiment branches, and **real diagnostic findings from inspecting the existing V1 Vivado 2026.1 reports and simulation CSVs**.

> **Core Rule:** Analyze existing V1 error data, timing paths, and SAIF switching-activity reports *before* modifying RTL. Let measured bottlenecks—not assumptions—drive V2 architecture choices.

---

## 0. Critical V1 Audit Findings (Discovered Before Starting V2)

Inspecting the actual V1 reports revealed **three measurement/analysis issues** that must be corrected before claiming final V1-vs-Exact or V2-vs-V1 improvements:

### Finding 1 — V1 Power Comparison Is Invalid Due to SAIF Coverage Mismatch & Toggle-Rate Fallback
From `reports/*_post_synth_power_saif.rpt` and `reports/*_post_synth_switching_activity.rpt`:

| Design | SAIF Nets Matched | CLB Logic Power | Signals Power | I/O Power | Total Power |
|---|---:|---:|---:|---:|---:|
| `Exact_16x16` | **8% (64 / 791)** | 0.015 W | 0.008 W | 0.044 W | 0.715 W |
| `ABM_16x16_F14` | **89% (399 / 446)** | 0.002 W | 0.001 W | 0.065 W | 0.717 W |
| `ABM_16x16_F20` | **90% (370 / 410)** | 0.002 W | <0.001 W | 0.065 W | 0.716 W |
| `Exact_32x32` | **5% (128 / 2807)** | 0.091 W | 0.054 W | 0.089 W | 0.885 W |
| `ABM_32x32_F30` | **91% (1324 / 1462)** | 0.009 W | 0.004 W | 0.141 W | 0.804 W |
| `ABM_32x32_F50` | **88% (1099 / 1242)** | 0.007 W | 0.003 W | 0.143 W | 0.803 W |

Three compounding effects caused this:
1. **Unmatched internal nets use a 250× higher fallback rate:** `Exact_*` behavioral simulation only logs ports `a`, `b`, and `product`, so 92%–95% of internal synthesized nets fall back to `set_switching_activity -default_toggle_rate 12.5` (`signal rate = 12500`), whereas SAIF-annotated `b[*]` ports have `signal rate ≈ 48–53`. The reported **−86.7% to −92.3% logic-power savings are therefore invalid** until re-measured with matched netlist simulation SAIF.
2. **Unmatched `a_IBUF[*]_inst/OUT` inflates `ABM_*` I/O power:** Even in `ABM_*`, 9%–12% of nets (including `a_IBUF[*]_inst/OUT`) fell back to `signal rate = 12500`, explaining why `ABM_16x16_F14` (63 I/Os; `b[0]` unused) reported *higher* I/O power (`0.065 W`) than `Exact_16x16` (64 I/Os; `0.044 W`).
3. **Nested-loop stimulus starves operand `A`:** In `tb_top.v`, `mul_A` stays constant for 1,000 cycles while `mul_B` changes every cycle (`#10`), giving `a[*]` `signal rate ≈ 0.05` vs. `b[*]` `signal rate ≈ 50` (**1,000× lower switching on `a`**, artificially suppressing `Triple_A_Generation` power).

**Action:** Do **not** cite the −86.7% to −92.3% logic-power savings in reviews/reports until V1 power is re-measured using **independent shuffled `(A_k, B_k)` pairs** and **post-synthesis/post-route functional netlist SAIF** (or a matched vectorless flow) achieving comparable ≥95% net annotation on both `Exact_*` and `ABM_*`.

### Finding 2 — Post-Route I/O Delay Is Dominated by Unconstrained Pin Placement
Separating `INBUF`+`IBUFCTRL`+input pad net (`pad_in`) and output pad net+`OBUF` (`pad_out`) from internal fabric delay in `reports/*_post_route_io_paths.rpt`:

| Design | Worst Path | Total (ns) | `pad_in` (ns) | **Fabric Only (ns)** | `pad_out` (ns) |
|---|---|---:|---:|---:|---:|
| `Exact_16x16` | `a[10] -> product[24]` | 10.447 | 3.665 | **3.835** | 2.947 |
| `ABM_16x16_F14` | `a[12] -> product[18]` | 10.964 | 4.206 | **3.723** | 3.035 |
| `ABM_16x16_F16` | `a[4]  -> product[31]` | 10.566 | 3.043 | **4.691** | 2.832 |
| `ABM_16x16_F18` | `a[8]  -> product[27]` | 10.507 | 3.259 | **4.300** | 2.948 |
| `ABM_16x16_F20` | `a[3]  -> product[30]` | 9.448 | 2.854 | **3.450** | 3.144 |
| `Exact_32x32` | `a[15] -> product[59]` | 16.119 | 5.162 | **7.517** | 3.440 |
| `ABM_32x32_F30` | `a[13] -> product[53]` | 13.872 | 3.755 | **5.946** | 4.171 |
| `ABM_32x32_F40` | `a[12] -> product[59]` | 13.477 | 3.311 | **5.891** | 4.275 |
| `ABM_32x32_F50` | `a[2]  -> product[59]` | 12.064 | 2.786 | **4.949** | 4.329 |

- **60%–68%** of `16×16` total I/O delay is unconstrained pad placement/routing (`pad_in + pad_out`). Internally, `ABM_16x16_F14` (`3.723 ns`) is actually **0.112 ns faster** than `Exact_16x16` (`3.835 ns`), and `ABM_32x32_F30/F40/F50` cut fabric delay by **20.9% / 21.6% / 34.2%**.
- Every single worst path starts at **`a[*]`** (which feeds `Triple_A_Generation`, the `3A` adder chain).
- **Action:** Add out-of-context (`OOC`) or registered wrapper timing measurements alongside I/O-to-I/O paths in V1/V2 comparisons.

### Finding 3 — Naive Constant Bias Compensation Hurts `MRED`
Preliminary unbiased sampling (90,910 pairs, coprime stride 11 across `1000×1000`) shows why constant compensation `P_corrected = P_approx + C` (with `C = -mean_bias`) is insufficient on its own:

| Design | Pos / Neg / Exact | Orig. Bias | Orig. MED | MED after `+C` | Orig. MRED | MRED after `+C` | Max Abs after `+C` |
|---|---|---:|---:|---:|---:|---:|---:|
| `ABM_16x16_F14` | 42.0% / 57.4% / 0.54% | −4,668 | 19,952 | −1.6% | 0.0508% | **+22.0% worse** | −4.2% |
| `ABM_16x16_F16` | 40.5% / 59.3% / 0.29% | −12,276 | 38,226 | −2.7% | 0.1279% | **+27.0% worse** | −5.0% |
| `ABM_16x16_F18` | 40.5% / 59.3% / 0.15% | −44,203 | 133,508 | −2.5% | 0.4073% | **+36.3% worse** | −5.1% |
| `ABM_16x16_F20` | 40.7% / 59.2% / 0.09% | −172,178 | 529,933 | −2.3% | 1.5363% | **+38.0% worse** | −4.7% |
| `ABM_32x32_F30` | 45.3% / 54.7% / 0.00% | −6.95e8 | 1.65e10 | −0.2% | 0.0000% | +1.7% worse | −1.0% |
| `ABM_32x32_F40` | 31.6% / 68.4% / 0.00% | −4.73e11 | 8.61e11 | −9.8% | 0.0017% | −5.8% | −9.8% |
| `ABM_32x32_F50` | 39.8% / 60.2% / 0.00% | −2.14e14 | 6.18e14 | −2.8% | 0.8266% | **+7.3% worse** | −5.6% |

Adding a fixed `+C` shifts small-magnitude products disproportionately, inflating `MRED` by up to **+38%**. Furthermore, `F14` exhibits strongly sign-dependent quadrant bias (`+/+ = +6,719` vs. `−/− = −17,538`), while `F20` is negative in all four quadrants (`−159k` to `−190k`). This directly motivates **full error characterization + conditional/selective carry correction** over constant bias shifting.

---

## Phase 1: Baseline Consolidation & Verification (`v1` Lock-Down)

### 1.1 Unify All 9 Projects & Expand `all_configurations_summary.csv` / `.xlsx`
Include `Exact_16x16`, `Exact_32x32`, and all 7 `ABM_*` projects without overwriting raw Vivado reports. Add these fields:

| Category | Required Columns |
|---|---|
| Metadata | `fpga_part` (`xcvu065-ffvc1517-3-e`), `vivado_version` (`2026.1`), `clock_constraints`, `width`, `F` (`config_params`), `test_vector_count`, `power_methodology`, `saif_matched_pct` |
| Accuracy | `MED`, `NMED_2_2n_minus_1`, `NMED_2_2n_minus_2`, `MRED_pct`, `PRED_le_2pct`, `PRED_gt_2pct`, `mean_signed_error`, `max_absolute_error`, `error_probability_pct`, `zero_reference_samples` |
| Timing | `logic_delay_ns`, `route_delay_ns`, `total_delay_ns`, `pad_in_ns`, `fabric_only_delay_ns`, `pad_out_ns`, `critical_path_startpoint`, `critical_path_endpoint`, `WNS_ns`, `TNS_ns` |
| Power | `dynamic_power_W`, `static_power_W`, `total_power_W`, `clb_logic_power_W`, `signals_power_W`, `io_power_W` (both post-synth and post-route, flagged if SAIF coverage < 95%) |
| Resources | `LUT`, `FF`, `CARRY8`, `DSP`, `BRAM` |
| Efficiency | `PDP` (`logic_power × delay`, and `dynamic_power × delay` once power is fair-matched), `ADP` (`LUT × delay`) |

### 1.2 Re-Run Fair V1 Power & Fabric-Delay Baseline
1. Build a **shuffled independent `(A_k, B_k)` stimulus** (uniform random seed recorded) so both `a` and `b` toggle at ~50% per cycle instead of `1000:1`.
2. Capture **post-synthesis functional netlist SAIF** (`launch_simulation -mode post-synthesis -type functional`) for both `Exact_*` and `ABM_*` so SAIF annotation is comparable across all 9 projects.
3. Also measure **fabric-only delay** using an `OOC` or registered test wrapper (`reg -> multiplier -> reg` with a valid `create_clock` constraint) so unconstrained I/O pins do not distort delay comparisons.

### 1.3 Expanded Corner-Case & Signed Arithmetic Verification
- **Important distinction:** Approximate multipliers are **not** expected to equal exact products; verification checks output validity (no `X`/`Z`), deterministic signed bit-width behavior, and correct error-metric computation. Exact equivalence applies **only** to `Exact_16x16` and `Exact_32x32`.
- **Directed corner cases** (32-bit uses signed 64-bit reference products):
  - `0 × 0`, `0 × max_pos`, `0 × max_neg`
  - `1 × -1`, `-1 × -1`
  - `32767 × -1`, `-32768 × 1`, `-32768 × -1` (and 32-bit equivalents `2147483647 × -1`, `-2147483648 × 1`, `-2147483648 × -1`)
  - `max_pos × max_pos`, `max_neg × max_neg`, `max_pos × max_neg`
  - Alternating bit patterns (`0x5555`/`0xAAAA`, `0x55555555`/`0xAAAAAAAA`)
  - Values around powers of two (`2^k - 1`, `2^k`, `2^k + 1`, negative equivalents)
  - Long runs of zeros and ones
  - `32×32` with `F=49` (verifies corrected generate-loop boundary)
- **Optional formal check:** Run formal equivalence or SVA property assertions on `Exact_16x16`, `Exact_32x32`, and critical signed-arithmetic sub-blocks (`Triple_A_Generation`, `Acc_Radix8`) if supported by your tool license.

### 1.4 Archive `v1_baseline/`
```text
v1_baseline/
├── RTL/
├── TESTBENCH/
├── CONSTRAINTS/
├── REPORTS/
│   ├── TIMING/
│   ├── POWER/
│   └── UTILIZATION/
├── RESULTS/
├── SCRIPTS/
├── PRESENTATION/
└── README.md        # Exact command sequence, Vivado version, part, RNG seed, and reproduction notes
```
Also compile `REPORT/PPT/ALR_Major_Project_Presentation.tex` (2 `pdflatex` passes) and verify all 19 figures before archiving—and **update or footnote** the power-savings slide after Finding 1 is re-measured.

---

## Phase 2: Application-Level Benchmarking (`v1` Baseline)

### 2.1 JPEG 2-D DCT Image Compression
- Compare `Exact_16x16`, `ABM_16x16_F14`, `F16`, `F18`, and `F20` using **identical**:
  - Multiple standard test images (not a single image)
  - DCT coefficient matrix, fixed-point format, rounding rule, saturation/clipping behavior, quantization tables, and reconstruction procedure
- **Isolate error sources:** Evaluate **two separate outputs** so approximation error is not confused with DCT quantization/JPEG compression error:
  1. `Exact_16x16` DCT (no quantization vs. quantized) → baseline quantization loss
  2. `ABM_*` DCT vs. `Exact_16x16` DCT (and vs. original image) → incremental approximate-multiplier loss
- **Metrics:** `MSE`, `MAE`, `RMSE`, `PSNR (dB)`, `SSIM`.

### 2.2 FIR Filter (Terminology Fixed)
- Choose **one** convention consistently:
  - **40th-order FIR filter = 41 coefficients (41 taps)**, *or* **40-tap FIR filter = 40 coefficients (39th-order)**.
- Document coefficient generation method (e.g., equiripple window/Parks-McClellan parameters, `fp = 4 kHz`, `f_stop = 8 kHz`, `fs = 44.1 kHz`), fixed-point bit width, scaling, and rounding.
- **Corrected SNR Metrics (avoid dividing dB values):**
  $$\Delta \text{SNR}_{\text{dB}} = \text{SNR}_{\text{out,dB}} - \text{SNR}_{\text{in,dB}}, \qquad G_{\text{SNR}} = \frac{\text{SNR}_{\text{out,linear}}}{\text{SNR}_{\text{in,linear}}}$$
- **Additional FIR Metrics:** Passband ripple (dB), stopband attenuation (dB), output `MSE`, output signal error vs. exact fixed-point FIR, and frequency-response deviation.

---

## Phase 3: V2 Architecture Optimization (Isolated Branches)

Keep each optimization on its own independent branch so every improvement is attributable:

```text
v2/
├── accuracy_optimization/
├── speed_optimization/
├── power_optimization/
├── combined_architecture/
└── dynamic_precision/
```

### Track B (Priority 1) — Accuracy Optimization
1. **B1. Full Error Characterization (before RTL edits):**
   - Error histogram/distribution and positive vs. negative error frequency
   - Error vs. operand magnitude, operand sign (`+/+`, `+/−`, `−/+`, `−/−`)
   - Error vs. Booth encoding pattern (`b_{3i+2..3i-1}`, `b_{4i+3..4i-1}`) and accumulation column index
   - Separate contributions of: (a) discarded `Neg` terms, (b) approximate radix-16/radix-8 PPGs, and (c) `Type-A*` approximate PPAs
2. **B2. Bias Compensation (with Train / Validation / Test Split):**
   - Use **independent random seeds** for train, validation, and test sets (never tune and evaluate on the same vectors).
   - Compare constant `P_approx + C` against conditional `P_approx + C(A, B)` (e.g., conditioned on operand sign, magnitude threshold, or active negative Booth digits).
   - Require simultaneous check on `MED`, `NMED`, `MRED`, `max_absolute_error`, and `error_probability_pct` (reject any `C` that reduces mean bias while hurting `MRED`, as seen in Finding 3).
3. **B3. Selective Carry Correction:**
   - Identify the most error-sensitive accumulation columns and restore exact `Type-A` (or partial carry correction) only where accuracy gain per LUT is highest.
   - **Technical constraint:** Correcting column `j` does *not* automatically remove an erroneous carry generated in column `j−1`; the correction logic must explicitly account for incoming carry errors.

### Track A (Priority 2) — Delay & Routing Optimization
Run three controlled post-route experiments on the same part, constraints, and `OOC`/pin-locked setup:

| Experiment | Implementation |
|---|---|
| `A1` | Existing `CARRY4` instantiation (retargeted to `CARRY8` by Vivado) |
| `A2` | Native UltraScale `CARRY8` primitive instantiation |
| `A3` | Clean behavioral/inferred carry RTL |

Record `logic_delay_ns`, `route_delay_ns`, `fabric_only_delay_ns`, `total_delay_ns`, `CARRY8`, `LUT`, critical-path startpoint/endpoint, `WNS`, and `TNS`.
- **Pipelining (Separate Architecture):** Evaluate a 2-stage pipelined multiplier separately with `create_clock`. Report throughput (`Fmax`), latency (cycles & ns), `FF` count, clock-tree power, and total power—never compare a pipelined clock period directly against a combinational I/O delay without explicitly noting the architectural difference.

### Track D (Priority 3) — Switching-Activity / Power Optimization
- **Booth-Digit-Aware Operand Isolation:** Gate switching entering the partial-product generation logic when the corresponding radix-8 or radix-16 Booth digit encodes zero:
  $$A_{\text{isolated},i} = \begin{cases} 0 & \text{if Booth digit}_i = 0 \\ A & \text{otherwise} \end{cases}$$
  - Ensure zero-detection matches the actual radix-8 (`0000`/`1111`) and radix-16 (`00000`/`11111`) encoding.
  - **Verification requirement:** Because Vivado synthesis can restructure or dissolve isolation logic, inspect the **mapped netlist** and measure **post-implementation SAIF-annotated power** (with comparable ≥95% net coverage and independent shuffled stimulus). Track switching activity, dynamic power, total power, LUTs, and critical-path delay.

### Track C (Secondary) — Dynamic `F` Selection
- Defer until Tracks B, A, and D are complete.
- Start with a **simple hardware threshold selector** (e.g., operand magnitude thresholds selecting `F ∈ {14, 16, 18, 20}`) before attempting an ML decision tree.
- Measure selector LUTs, mux overhead, routing delay, power, and accuracy to verify whether dynamic selection actually beats the best fixed `V2` configuration.

---

## Phase 4: Fair Evaluation & Final Comparison

### Comparison Rules
Clearly separate three categories of results:
1. **Reproduced V1 baseline** (`Exact_*`, `ABM_*`)
2. **Improved V2 architectures** (`V2 Accuracy`, `V2 Speed`, `V2 Power`, `V2 Combined`, optional `V2 Dynamic`)
3. **Published paper results** (Guo et al., IEEE TVLSI 2026) — explicitly list differences in FPGA family/device, Vivado version (`2018.2` vs. `2026.1`), clock constraints, power estimation methodology, test vectors, and `F` configuration.

### Final Comparison Table Template

| Design | NMED ($2^{2n-1}$) | MRED (%) | PRED $\le 2\%$ | Fabric Delay (ns) | Dynamic / Logic Power (W) | LUT | CARRY8 | PDP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Exact` | | | | | | | | |
| `FABM F14` | | | | | | | | |
| `FABM F16` | | | | | | | | |
| `FABM F18` | | | | | | | | |
| `FABM F20` | | | | | | | | |
| `V2 Accuracy` | | | | | | | | |
| `V2 Power` | | | | | | | | |
| `V2 Combined` | | | | | | | | |

### Required Pareto Plots
- Accuracy (`NMED` / `MRED`) vs. `LUT`
- Accuracy vs. `Delay`
- Accuracy vs. `PDP` *(key overall hardware-accuracy metric)*

---

## Recommended Execution Sequence

| Priority | Task | Expected Outcome |
|---:|---|---|
| 1 | Freeze V1, fix fair SAIF power + fabric delay measurement, validate corner cases | Trustworthy `v1_baseline/` |
| 2 | Full V1 error-distribution analysis (extending Finding 3) | Pinpoint true error sources by column/Booth pattern/sign |
| 3 | Conditional/magnitude-aware bias compensation (train/val/test) | First validated accuracy gain without MRED regression |
| 4 | Selective carry correction (handling incoming carry errors) | Higher accuracy-per-LUT efficiency |
| 5 | `A1`/`A2`/`A3` carry-chain & routing experiments (`OOC` + routed) | Measured delay & routing optimization |
| 6 | Booth-digit-aware operand isolation (mapped netlist + SAIF) | Verified switching-activity/power gain |
| 7 | Integrate best winning techniques into `v2/combined_architecture/` | Final V2 architecture |
| 8 | Threshold-based dynamic `F` selection *(optional)* | Secondary adaptive-precision experiment |
| 9 | JPEG 2-D DCT & FIR filter evaluation (corrected SNR metrics) | Application-level validation |
| 10 | Final comparative tables & Pareto plots (incl. Accuracy vs. PDP) | Review- and publication-ready results |

---

## Candidate Research Hypothesis *(Not Yet a Confirmed Novelty Claim)*

> **Focus:** A 16-bit hybrid Booth approximate multiplier with selective error correction and activity-aware partial-product generation, optimized for accuracy, delay, and power.
>
> **Central Research Question:** Can selective correction of error-sensitive partial-product accumulation regions, combined with activity-aware partial-product generation, improve the accuracy and power efficiency of an FPGA-based approximate hybrid Booth multiplier without degrading its critical-path performance or significantly increasing hardware resources?

*(A targeted literature review of selective carry correction and Booth operand isolation on FPGAs is required before claiming architectural novelty.)*
