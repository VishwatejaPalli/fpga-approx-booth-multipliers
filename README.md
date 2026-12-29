# BC-FABM: Bias-Cancelled Hybrid Radix-8/Radix-16 FPGA Approximate Booth Multipliers

Reproducible RTL, optimization experiments (`V1` → **`BC-FABM`** → `V3`), glitch-aware slow-corner SDF power analysis, DSP application benchmarks, independent `16×16` competitor evaluation, and standalone `Yosys`/`SymbiYosys` formal verification for **`BC-FABM`** (**B**ias-**C**ancelled **F**PGA **A**pproximate **B**ooth **M**ultiplier) on **AMD Virtex UltraScale (`xcvu065-ffvc1517-3-e`, Vivado `2026.1`, `DSP=0`, OOC)**.

> **Base Paper:** Y. Guo, X. Li, X. Luo, H. Sun, H. Waris, and W. Liu, *"FPGA-Based Low-Power Signed Approximate Multipliers for Diverse Error-Resilient Applications,"* *IEEE Trans. Very Large Scale Integr. (VLSI) Syst.*, vol. 34, no. 3, pp. 1029–1042, Mar. 2026 (`doi:10.1109/TVLSI.2026.3654164`).  
> **Naming Note:** The proposed architecture is formally named **`BC-FABM`** (*Bias-Cancelled FABM*, denoting zero-gate opposite-sign error cancellation between approximate radix-8 PPG and `Type-A*` accumulation). Internal folders, scripts, CSV rows, and formal proof IDs retain the historical identifier **`V2C`** (`V2C_16x16_Fr8_18_Fp_20_C8`, etc.) for full reproducibility.

---

## Key Highlights

- **Zero-Gate Error-Sign Cancellation (`BC-FABM`):** Decoupling approximate radix-8 PPG (`F_R8`) from approximate `Type-A*` accumulation (`F_PPA`) via `F_R8 = F_PPA − 2` with native UltraScale `CARRY8` cancels signed bias by **96.4%–97.1%** (`16×16`) and **58.4%–82.8%** (`32×32`) with zero extra correction adders.
- **Glitch-Aware Slow-Corner SDF `timesim` Power (`100.0%` SAIF, `fb = 0`):** `Exact` amplifies **1.79×** (`16×16`) and **2.01×** (`32×32`) under arrival-skew glitching. **`BC-FABM (18/20)`** cuts SDF PDP by **−25.1%** vs. `Exact_16x16`; **`BC-FABM (48/50)`** cuts **−33.2%** vs. `Exact_32x32`.
- **Independent `16×16` Comparison (`DSP=0`, `1M` pairs):** **`BC-FABM (18/20)`** cuts PDP by **−52.8%** vs. `ABM1`, **−31.4%** vs. `ABM2-C9`, **−27.6%** vs. textbook exact `R4_BOOTH`, **−81.2%** vs. `R16_BOOTH`, and **−23.9%** vs. `ACC_MULT`. *(Paywalled designs `[19]`, `[33]`, `[34]` are kept strictly separate in a literature table — no RTL guessed.)*
- **DSP Applications:** **+5.68 dB** JPEG 2-D DCT edge-PSNR rescue over `V1_F20`; **10.6×** lower 40th-order (41-tap) Kaiser FIR MSE via zero-cost operand orientation (`a=h, b=x`).
- **Formal Verification (`formal_equiv/` + `v3/`):** `69` runs (`46 PASS, 16 FAIL, 6 TIMEOUT, 1 ERROR`) + `6/6` `V3` exhaustive proofs (`2³²` pairs, `24.67 s`), proving `ZERO_B` (`6/6 PASS`), `A4_PIPE2` = 3-cycle latency, deductive exact `R16_BOOTH`/`ACC_MULT`, and uncovering the **`ZERO_A` (`a=0 ⇒ P≠0`) asymmetry**.
- **Documented Negative Results:** Operand isolation (`D1/D2`, `+67%–69%` power), inferred `+` carry (`A3`, `+29.4%` delay), `9× LUT1` fanout splitting (`+12.9%` PDP), post-adder bias compensation (`Exp A1/B/C1`), and `V3` hardware `ZERO_A` gating (`BC-FABM-OG` / `V3A`: `25.15 pJ`, `BC-FABM-BG` / `V3B`: `30.06 pJ` vs. `BC-FABM` port-`b` rule `17.47 pJ`).

![Dashboard A: BC-FABM Improvement Over Paired V1](COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/dash_A_v2c_pct_improvement.png)

![Independent 16x16 FPGA Comparison: MRED vs LUT](COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/comp_1_mred_vs_lut.png)

![Area and Delay Comparison of 16x16 Multipliers (Fig. 11 Style)](COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/fig11_area_delay_16b.png)

---

## Measured Summary (Headline Configurations)

| Width | Design | LUT | C8 | Delay (ns) | `fs` Dyn (mW) | `ts` SDF Dyn (mW) | `ts` PDP (pJ) | `MRED` (%) | `MED` (`1M`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `16×16` | `Exact_16x16` (`a*b`) | 264 | 25 | 3.821 | 3.4 | 6.1 | 23.31 | 0.0000 | 0 |
| `16×16` | `R4_BOOTH` *(exact R4)* | 325 | 4 | 3.000 | 5.2 | — | — | 0.0000 | 0 |
| `16×16` | `V1_F18` | 194 | 8 | 3.553 | 3.6 | 5.6 | 19.90 | 0.4533 | 132,851 |
| `16×16` | `V1_F20` | 183 | 8 | 3.315 | 3.3 | 4.5 | 14.92 | 1.7027 | 530,094 |
| `16×16` | **`BC-FABM (16/18)`** *(`V2C`)* | **202** | **8** | **3.465** | **3.5** | **5.6** | **19.40** | **0.2488** | **60,864** |
| `16×16` | **`BC-FABM (18/20)`** *(`V2C`)* | **191** | **8** | **3.425** | **3.3** | **5.1** | **17.47** | **0.8413** | **231,563** |
| `16×16` | `BC-FABM-OG` *(`V3A`, ZERO_A fix)* | 227 | 8 | 3.542 | 3.9 | 7.1 | 25.15 | 0.8413 | 231,563 |
| `16×16` | `BC-FABM-BG` *(`V3B`, ZERO_A fix)* | 210 | 8 | 3.758 | 5.2 | 8.0 | 30.06 | 0.8413 | 231,563 |
| `32×32` | `Exact_32x32` (`a*b`) | 1032 | 82 | 5.123 | 15.1 | 30.4 | 155.74 | 0.0000 | 0 |
| `32×32` | `V1_F50` | 604 | 31 | 4.635 | 13.2 | 21.3 | 98.73 | 0.7886 | 6.19e14 |
| `32×32` | **`BC-FABM (48/50)`** *(`V2C`)* | **615** | **31** | **4.566** | **12.7** | **22.8** | **104.10** | **0.3713** | **2.68e14** |

> `fs` (zero-delay `funcsim`) and `ts` (slow-corner SDF `timesim`) are measured separately under `100.0%` SAIF (`fb = 0`, `0.648 W` static floor @ `100 MHz`). See [docs/11_v2_power_optimization.md](docs/11_v2_power_optimization.md) and [docs/17_v3_zero_a_gating_study.md](docs/17_v3_zero_a_gating_study.md).

---

## Repository Structure

```text
├── docs/                       # 17 technical reports (01–17), data CSVs, and figures
│   └── README.md               #   Master report index
├── v1_baseline/                # Frozen 9-project V1 baseline RTL, scripts, reports, stimuli, XLSX/CSV
├── v2/                         # V2 optimization branches (V2C, A2/A3/A4, D1/D2), Stage 1–6 & 4B scripts,
│                               #   JPEG DCT / 41-tap FIR benchmarks, deep Vivado sign-off & clean CSVs
├── v3/                         # V3 ZERO_A hardware gating study (V3A, V3B), 6/6 formal PASS, SDF results
├── COMPARATIVE_MULTIPLIERS/    # Independent 16x16 benchmark (R4_BOOTH, R16_BOOTH, ACC_MULT, ABM1,
│                               #   ABM2_C9, TRUNC_14*/16*) + 14 unified IEEE-style charts + CSVs
├── formal_equiv/               # Standalone YosysHQ OSS CAD Suite proofs (F1–F5, 69 runs)
├── IMPROVEMENT_PLAN.md         # Roadmap and completion tracker
└── .gitignore                  # Ignores Vivado/XSim/Yosys build blobs & raw 1M dumps
```

*(Note: Large binary artifacts — `.dcp`, `.saif`, `.sdf`, raw `1M`-row `sim_results.csv` dumps, and copyrighted reference PDFs — are excluded via `.gitignore` to keep the repository lightweight. Presentation and thesis report folders are intentionally excluded.)*

---

## Quick Reproduction

```bash
# Regenerate all 14 unified IEEE TVLSI-style comparison & Fig. 11 charts
python COMPARATIVE_MULTIPLIERS/generate_unified_charts.py

# Regenerate the remaining 19 report, Stage 4/7, error, Pareto, and FIR charts
python v2/revisualize_all_report_charts.py

# Re-parse native Vivado 2026.1 deep sign-off & hierarchical SDF power CSVs
python v2/parse_deep_fpga_analysis.py

# Re-run V3 formal verification (requires YosysHQ OSS CAD Suite at C:\Users\palli\oss-cad-suite)
python v3/run_v3_formal.py

# Re-run comparative benchmark for a single design (requires AMD Vivado 2026.1)
python COMPARATIVE_MULTIPLIERS/run_comparative_benchmark.py --only R4_BOOTH
```

---

## Full Documentation Index

Start at **[docs/README.md](docs/README.md)** for all 17 numbered reports covering reproduction (`01`), verification (`02`), statistics (`03`), hardware (`04`), ablation (`05`), physical analysis (`06`), literature (`07`), `V2C` Stages 1–7 (`08`–`14`), Phase C competitors + `R4_BOOTH` (`15`), native Vivado deep sign-off (`16`), and `V3` `ZERO_A` gating (`17`).

*Team `2023040408` — Department of ECE, Vardhaman College of Engineering, Hyderabad.*
