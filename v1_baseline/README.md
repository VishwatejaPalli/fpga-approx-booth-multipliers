# V1 Baseline Archive (Read-Only Snapshot + Verified Fair OOC Baseline)

- **Tool:** AMD Vivado Design Suite `2026.1` (win64)
- **FPGA Part:** `xcvu065-ffvc1517-3-e` (Virtex UltraScale, speed `-3`, temp `E`)
- **Projects (9 total):** `Exact_16x16`, `ABM_16x16_F14/16/18/20`, `Exact_32x32`, `ABM_32x32_F30/40/50`
- **Raw V1 Reports:** Original project folders (`Exact_*`, `ABM_*`) and copied `REPORTS/{TIMING,POWER,UTILIZATION}/` remain untouched. Large `sim_results.csv` files stay in `<project>/sim/`.

## Critical V1 Audit Findings (Resolved in `RESULTS/fair_baseline/`)
1. **Invalid Raw V1 Power Comparison:** Raw V1 reports matched only `8%` (`Exact_16x16`) and `5%` (`Exact_32x32`) of nets in SAIF vs `88%–91%` in `ABM_*`, causing unmatched nets to fall back to `default_toggle_rate 12.5` (`signal rate = 12500`, ~250× real switching rate), and `tb_top.v` held `mul_A` constant for 1,000 cycles (`1000:1` `a`/`b` toggle asymmetry). **Do not quote the raw V1 −86.7% to −92.3% power savings.**
2. **SAIF Escaped-Identifier Fix:** `xsim` wraps escaped `funcsim` net names as `\\name\ `, which Vivado `read_saif` rejects. Stripping that wrapper yields **100.0% SAIF net matching (`fb=0` fallback nets)** on **all 9 of 9** projects.
3. **Unconstrained I/O Pad Delay:** 60%–68% of raw V1 `16×16` delay was unconstrained pin routing. Fair `OOC` routed measurements isolate internal fabric delay.

## Verified Fair OOC + 100%-SAIF Baseline (20k Independent Pairs, 100 MHz, 0.1 mW Resolution)
| Project | LUT | CARRY8 | OOC Delay (ns) | Dyn Power (mW) | PDP (pJ) | SAIF Match | vs Exact (LUT / Delay / Dyn / PDP) |
|---|---:|---:|---:|---:|---:|---:|---|
| `Exact_16x16` | 264 | 25 | 3.821 | 3.4 | 12.99 | 100.0% (564/564) | baseline |
| `ABM_16x16_F14` | 218 | 8 | 3.710 | 3.9 | 14.47 | 100.0% (346/346) | −17.4% / −2.9% / +14.7% / +11.4% |
| `ABM_16x16_F16` | 206 | 8 | 3.414 | 3.6 | 12.29 | 100.0% (334/334) | −22.0% / −10.7% / +5.9% / −5.4% |
| `ABM_16x16_F18` | 194 | 8 | 3.553 | 3.6 | 12.79 | 100.0% (322/322) | −26.5% / −7.0% / +5.9% / −1.5% |
| `ABM_16x16_F20` | 183 | 8 | 3.315 | 3.3 | 10.94 | 100.0% (310/310) | −30.7% / −13.2% / −2.9% / −15.8% |
| `Exact_32x32` | 1,032 | 82 | 5.123 | 15.1 | 77.36 | 100.0% (2,122/2,122) | baseline |
| `ABM_32x32_F30` | 818 | 31 | 5.860 | 17.0 | 99.62 | 100.0% (1,262/1,262) | −20.7% / +14.4% / +12.6% / +28.8% |
| `ABM_32x32_F40` | 698 | 31 | 4.822 | 14.8 | 71.37 | 100.0% (1,142/1,142) | −32.4% / −5.9% / −2.0% / −7.7% |
| `ABM_32x32_F50` | 604 | 31 | 4.635 | 13.2 | 61.18 | 100.0% (1,042/1,042) | −41.5% / −9.5% / −12.6% / −20.9% |

*Power caveat:* Zero-delay `funcsim` SAIF excludes combinational glitching; `100 MHz` resolution (`0.1 mW`) is obtained via `DURATION/10` (`10×`) scaling preserving identical static probabilities and transition counts.

## Key Verified Deliverables
- `RESULTS/all_configurations_summary.{csv,xlsx}` — unified 9-config raw + fair OOC summary
- `RESULTS/corner_cases/` — all 10 configs (`Exact_*`, `ABM_*`, plus `32×32 F=49`) PASS, 0 X/Z
- `RESULTS/error_analysis/` — full 1M-sample characterization + 0-mismatch Python ablation
- `RESULTS/app_benchmarks/` — JPEG 2-D DCT (3 images, Q50) + 40th-order (41-tap) Kaiser FIR filter
- `TESTBENCH/fair_stimuli/` — 20k independent SAIF vectors + train/val/test 100k RNG splits

## Reproduction Commands
```powershell
python v1_baseline/SCRIPTS/build_v1_archive_and_summary.py
python v1_baseline/SCRIPTS/create_fair_stimuli.py
python v1_baseline/SCRIPTS/run_fair_baseline.py
python v1_baseline/SCRIPTS/merge_fair_baseline_into_summary.py
python v1_baseline/SCRIPTS/run_corner_cases.py
python v1_baseline/SCRIPTS/analyze_v1_errors.py
python v1_baseline/SCRIPTS/run_app_benchmarks.py
```
