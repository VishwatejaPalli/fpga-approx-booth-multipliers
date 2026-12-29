# Complete Research Deliverables Index (`docs/`)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

All **17** thesis/paper-ready deliverables for V1 baseline validation (`01`–`07`), the 7-Stage V2 Analysis & Optimization Plan (`08`–`14`, incl. Stage 4B `32×32` SDF `timesim`), Phase C comparative evaluation (`15`), Native Vivado `2026.1` Deep Sign-Off & Hierarchical Power (`16`), and the `V3` `ZERO_A` Hardware Gating Study (`17`), measured on **`xcvu065-ffvc1517-3-e`** using **AMD Vivado `2026.1` (win64)** with **100.0% SAIF net annotation (`fb = 0`)**:

## Phase A — V1 Baseline & V2 Ablation (`01`–`07`)

| # | Deliverable | Report File | Key Supporting Data / Figures |
|---:|---|---|---|
| **1** | Paper Reproduction & Deviation Report | [01_paper_reproduction_report.md](../docs/01_paper_reproduction_report.md) | Verbatim Tables VII–IX from Guo et al. (*IEEE TVLSI* Mar. 2026) vs. V1 |
| **2** | Verification Report | [02_verification_report.md](../docs/02_verification_report.md) | [exhaustive_subblock_verification.csv](../docs/data/exhaustive_subblock_verification.csv), `corner_cases/`, 1M V1 + 20k V2 `funcsim` |
| **3** | Statistical Error-Analysis Report | [03_statistical_error_analysis_report.md](../docs/03_statistical_error_analysis_report.md) | [v1_full_1M_statistical_metrics.csv](../docs/data/v1_full_1M_statistical_metrics.csv), `figures/err_vs_*.png` |
| **4** | Hardware Performance Report | [04_hardware_performance_report.md](../docs/04_hardware_performance_report.md) | `v1_baseline/RESULTS/all_configurations_summary.{csv,xlsx}`, `v2/RESULTS/v2_experiments_summary.csv` |
| **5** | V2 Ablation Study & Optimization Analysis | [05_v2_ablation_study.md](../docs/05_v2_ablation_study.md) | `B0, V2-A, V2-B, V2-C, V2-D (pruned), V2-E (win), V2-F (deferred)` |
| **6** | FPGA Implementation & Physical Feasibility | [06_fpga_physical_implementation_report.md](../docs/06_fpga_physical_implementation_report.md) | [fpga_physical_metrics_full.csv](../docs/data/fpga_physical_metrics_full.csv), `data/physical_reports/` |
| **7** | Related-Work Comparison & Novelty Justification | [07_literature_and_novelty_report.md](../docs/07_literature_and_novelty_report.md) | Exact Tables VII & VIII baselines + defensible claim boundary |

## Phase B — 7-Stage Improved V2 Optimization Plan (`08`–`14`)

| # | Stage / Deliverable | Report File | Key Supporting Data / Figures |
|---:|---|---|---|
| **8** | Stage 1 — V2 Reference Baseline Comparison | [08_v2_baseline_comparison.md](../docs/08_v2_baseline_comparison.md) | [head_to_head_1M_V1_vs_V2C.csv](../v2/RESULTS/full_1M_validation/head_to_head_1M_V1_vs_V2C.csv) |
| **9** | Stage 2 — Deep Accuracy & Compensation Analysis | [09_v2_accuracy_optimization.md](../docs/09_v2_accuracy_optimization.md) | `data/stage2_{error_decomposition_1M,compensation_results,compensation_eval_1M,booth_code_v2c_18_20}.csv` |
| **10** | Stage 3 — Speed, `CARRY8` & Fanout Timing | [10_v2_timing_optimization.md](../docs/10_v2_timing_optimization.md) | [stage3_true_repl_summary.csv](../v2/RESULTS/stage3_timing_32x32/stage3_true_repl_summary.csv), `F30_BASE_CONSTR` (`−29.4%` delay) |
| **11** | Stage 4 & 4B — Glitch-Aware SDF `timesim` (`16b` & `32b`) | [11_v2_power_optimization.md](../docs/11_v2_power_optimization.md) | `timesim_glitch_power{,_32x32}/`, `figures/stage4_*.png`, `dash_D`, `dash_E` |
| **12** | Stage 5 — `32×32` `BC-FABM` Scalability Validation | [12_v2_32x32_scalability.md](../docs/12_v2_32x32_scalability.md) | `v2/RESULTS/scalability_32x32/v2c_32x32_{hw_summary,1M_accuracy,corners}.csv` |
| **13** | Stage 6 — Application Validation (JPEG & FIR) | [13_v2_application_validation.md](../docs/13_v2_application_validation.md) | `v2/RESULTS/app_benchmarks/v2_{jpeg_dct_results,fir_operand_orientation,fir_ripple_and_fr_dev}.csv, house_4105_*` |
| **14** | Stage 7 — Final Comparative Analysis & Novelty | [14_final_v2_comparative_analysis.md](../docs/14_final_v2_comparative_analysis.md) | All 7 graphs in `docs/figures/stage7/` (`1_mred_vs_lut.png` .. `7_application_quality_comparison.png`) |
| **15** | Phase C — Independent Competitor FPGA Benchmark | [15_comparative_multipliers_report.md](../docs/15_comparative_multipliers_report.md) | `COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/` (`6/10` paper + `R4_BOOTH`, 12 unified charts) |
| **16** | Native Vivado `2026.1` Deep Sign-Off & Hier. SDF Power | [16_native_vivado_deep_analysis.md](../docs/16_native_vivado_deep_analysis.md) | `v2/RESULTS/deep_vivado_analysis/` (`13/13` DCPs: `0` DRC/route/meth errs, `Tri_a`/`CC4` glitch breakdown) |
| **17** | V3 `ZERO_A` Hardware Gating Study (`16×16`) | [17_v3_zero_a_gating_study.md](../docs/17_v3_zero_a_gating_study.md) | `v3/RESULTS/` (`6/6` formal `PASS`, `V3A/V3B` vs port-`b` rule; `SDF=True, 100% SAIF`) |

**Related top-level artifacts:**
- Executive Summary: [v2/FINAL_REPORT.md](../v2/FINAL_REPORT.md)
- Comparison Workbook & Pareto Plots: `v2/RESULTS/final_comparison/`
