# 11 — Stage 4: Glitch-Aware Power Optimization Analysis (SDF Post-Route `timesim`)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

This report evaluates whether `V1` (`FABM`) and `BC-FABM` (`16×16`) genuinely reduce FPGA dynamic power under **realistic signal-arrival skew and glitching**, using **slow-corner SDF back-annotated post-route timing simulation** (`write_verilog -mode timesim` + `write_sdf -process_corner slow`) on **`xcvu065-ffvc1517-3-e`** (Vivado `2026.1`).

---

## 1. Measurement Methodology (Identical Stimulus & 100% SAIF Match)

- **Identical stimulus:** First `5,000` independent uniform signed random pairs from [fair_saif_16bit_20k.txt](../v1_baseline/TESTBENCH/fair_stimuli/fair_saif_16bit_20k.txt), driven at **`100 MHz`** (`#10 ns` per vector, `50 µs` measured window).
- **GSR isolation:** Every simulation executes `run 110ns` *before* `open_saif` so `glbl.v` global set/reset transitions cannot contaminate activity counts.
- **SDF verification:** Every `xelab.log` confirms **`INFO: [XSIM 43-3452] SDF backannotation was successful`** with zero errors/warnings (`TS_SAIF_OK` at `50,110 ns`).
- **Annotation integrity:** After normalizing escaped XSim identifiers (`500` on `Exact_16x16`, `11–24` on `ABM`/`BC-FABM`), **every single run achieved `100.0%` Design Nets Matched with `0` fallback (`12500 (D)`) nets** and **High** power-report confidence.
- **Resolution:** `0.1 mW` dynamic resolution via exact `DURATION/10` (`10×`) SAIF scaling (identical static probabilities and transition counts).

Raw summary: [timesim_glitch_power_summary.csv](../v2/RESULTS/timesim_glitch_power/timesim_glitch_power_summary.csv).

---

## 2. Zero-Delay `funcsim` vs. SDF Glitch-Aware `timesim` Results (`16×16`, 100 MHz)

| Design | Logic Levels | Routed Delay (ns) | `funcsim` Dyn (mW) | **`timesim` Dyn (mW)** | Glitch Mult (`ts/fs`) | Pure Glitch Δ (mW) | `CLB` / `Signals` (`ts`, mW) | Total Power (`W`)* | `timesim` `PDP` (pJ) | Total `TC` (5k pairs) | Nets Matched (`fb=0`) |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| `Exact_16x16` | 12 | 3.821 | 3.4 | **6.10** | **1.79×** | **+2.70** | 3.50 / 2.60 | 0.654 | **23.31** | 3,825,769 | 100.0% (`564/564`) |
| `ABM_16x16_F18` (`V1`) | 10 | 3.553 | 3.6 | **5.60** | 1.56× | +2.00 | 3.30 / 2.30 | 0.653 | **19.90** | 5,884,452 | 100.0% (`322/322`) |
| `ABM_16x16_F20` (`V1`) | 10 | 3.315 | 3.3 | **4.50** | **1.36×** | **+1.20** | 2.80 / 1.70 | 0.652 | **14.92** | 5,213,519 | 100.0% (`310/310`) |
| `V2C_16x16_Fr8_16_Fp_18_C8` | 10 | 3.465 | 3.5 | **5.60** | 1.60× | +2.10 | 3.20 / 2.40 | 0.653 | **19.40** | 6,396,127 | 100.0% (`328/328`) |
| **`V2C_16x16_Fr8_18_Fp_20_C8`** | **9** | **3.425** | **3.3** | **5.10** | **1.55×** | **+1.80** | **3.10 / 2.00** | **0.653** | **17.47** | **5,934,434** | **100.0% (`316/316`)** |

*\*Device static power on `xcvu065-ffvc1517-3-e` is `0.648 W` (`648 mW`) across all five designs; clock power is `0.0 mW` (purely combinational). Dynamic power is `0.7%–0.9%` of total single-multiplier chip power, so dynamic power and PDP are the meaningful architectural comparison metrics.*

*(Note: Why `Exact_16x16` shows fewer raw `TC` counts (`3.83M`) yet higher dynamic power (`6.10 mW`): `Exact_16x16` uses `264 LUTs` and **`25 CARRY8`** primitives (`3.1×` more carry chains and longer higher-capacitance routing nets) than `ABM`/`BC-FABM` (`183–202 LUTs`, `8 CARRY8`), so each transition dissipates substantially more switched capacitance (`C·V²`).)*

---

## 3. Critical Findings & Honest Comparison

1. **Glitching flips the zero-delay ranking in favor of approximate multipliers:**
   - Under zero-delay `funcsim`, `Exact_16x16` (`3.4 mW`) falsely looked *lower power* than `ABM_16x16_F18` (`3.6 mW`) and `V2C_16_18` (`3.5 mW`).
   - Under real slow-corner SDF delays, **`Exact_16x16` suffers the largest glitch amplification (`1.79×`, `+2.70 mW`)**, jumping to `6.10 mW` (`23.31 pJ` PDP).
   - Every approximate design now **genuinely beats `Exact_16x16`**:
     - `ABM_16x16_F18`: **`−8.2%` dynamic power**, **`−14.6%` PDP**
     - `BC-FABM (16/18, C8)`: **`−8.2%` dynamic power**, **`−16.8%` PDP**
     - **`BC-FABM (18/20, C8)`**: **`−16.4%` dynamic power**, **`−25.1%` PDP**
     - `ABM_16x16_F20`: **`−26.2%` dynamic power**, **`−36.0%` PDP**

2. **Did `9` logic levels (`BC-FABM 18/20`) beat `10` logic levels (`V1 F20`) on glitch power?**
   - **No — and measuring it prevented an unsupported claim!**
   - `BC-FABM (18/20, C8)` (`9` LL) consumes **`5.10 mW`** (`+0.60 mW`, `+13.3%` vs `V1_F20`'s `4.50 mW`, `1.55×` vs `1.36×` glitch multiplier), because keeping `F_r8 = 18` instead of `20` retains `8` extra `Acc_Radix8` PPG LUTs that add switching activity (`TC: 5.21M → 5.93M`).
   - **At iso-quality / DSP fidelity**, however, `BC-FABM (18/20, C8)` decisively beats **`V1_F18`** (`5.60 mW`, `19.90 pJ`) by **`−8.9%` glitch-aware dynamic power** and **`−12.2%` glitch-aware PDP** — while also cutting `V1_F18`'s signed bias by **`−88.4%`** (and `V1_F20`'s bias by **`−97.1%`**, rescuing JPEG edges by `+5.68 dB`).

3. **Negative-result reminder (`D1`/`D2` operand isolation):** Previously tested Booth zero-digit operand isolation increased LUTs by `+94 to +144`, delay by `+7.8% to +8.3%`, and zero-delay dynamic power by **`+66.7% to +69.4%`**; it remains excluded from `BC-FABM`.

---

## 4. Power–Accuracy & Zero-Delay vs. Glitch-Aware Plots

- [stage4_funcsim_vs_timesim_power.png](../docs/figures/stage4_funcsim_vs_timesim_power.png) — Zero-delay `funcsim` vs. SDF slow-corner `timesim` dynamic power and glitch multiplier (`1.36×–1.79×`).
- [stage4_mred_vs_dyn_power.png](../docs/figures/stage4_mred_vs_dyn_power.png) — `MRED` vs. glitch-aware dynamic power frontier (`BC-FABM` strictly shifts the frontier left/down versus `V1_F18` and `Exact`).
- [stage4_nmed_vs_total_power.png](../docs/figures/stage4_nmed_vs_total_power.png) — `NMED` vs. total on-chip power (`648 mW` UltraScale static floor).

---

## 5. Stage 4B — `32×32` Slow-Corner SDF Glitch-Aware `timesim` Extension (`100 MHz`, `5,000` Pairs)

Executed via [run_stage4b_timesim_32x32.py](../v2/run_stage4b_timesim_32x32.py) using the **identical** Stage 4 methodology (`INFO: [XSIM 43-3452]`, `0` errors, `110 ns` GSR isolation, `5,000` uniform 32-bit pairs @ `100 MHz`, `10×` SAIF scaling, **`100.0%` matched nets, `fb = 0`**, **High** confidence). Raw CSV: [timesim_glitch_power_32x32_summary.csv](../v2/RESULTS/timesim_glitch_power_32x32/timesim_glitch_power_32x32_summary.csv).

| Design (`32×32`) | `LUT` | `CARRY8` | Routed Delay (ns) | `funcsim` Dyn (mW) | **`timesim` Dyn (mW)** | Glitch Mult (`ts/fs`) | Pure Glitch Δ (mW) | `CLB` / `Sig` (`ts`, mW) | Total Power (`W` @ 100 MHz)* | `timesim` `PDP` (pJ) | Total `TC` (5k pairs) | Nets Matched (`fb=0`) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| `Exact_32x32` | 1,032 | **82** | 5.123 | 15.10 | **30.40** | **2.01×** | **+15.30** | 16.80 / 13.60 | 0.678 | **155.74** | 15,326,924 | 100.0% (`2122/2122`) |
| `ABM_32x32_F50` (`V1`) | 604 | 31 | 4.635 | 13.20 | **21.30** | **1.61×** | +8.10 | 11.80 / 9.60 | 0.669 | **98.73** | 19,878,664 | 100.0% (`1042/1042`) |
| **`V2C_32x32 (48/50, C8)`** | **615** | **31** | **4.566** | **12.70** | **22.80** | **1.80×** | **+10.10** | **12.20 / 10.60** | **0.671** | **104.10** | **21,341,194** | **100.0% (`1035/1035`)** |

*\*`100 MHz` `Device Static` floor = `0.648 W` (`648 mW`) across all three designs (the `0.650–0.651 W` value stored in `ts_static_W` of the initial CSV came from the `10×`-scaled report's slightly higher junction temperature; `run_stage4b_timesim_32x32.py` was patched to read `p1`).*

### Key `32×32` SDF Findings (Same Physics as `16×16`, Even Stronger!)
1. **Glitch savings widen dramatically vs. `Exact_32x32` (`82× CARRY8`):**
   - `Exact_32x32` **doubles** its dynamic power (`15.10 → 30.40 mW`, **`2.01×`**, up from `1.79×` on `16×16`).
   - `ABM_32x32_F50`: **`−29.9%` SDF dynamic power** (`−36.6%` PDP vs. `Exact_32x32`, compared to only `−12.6%` / `−20.9%` in zero-delay `funcsim`!).
   - **`V2C_32x32 (48/50, C8)`:** **`−25.0%` SDF dynamic power** (`−33.2%` PDP vs. `Exact_32x32`, compared to `−15.9%` / `−25.0%` in zero-delay `funcsim`!).
2. **Honest `funcsim → timesim` reversal between `BC-FABM (48/50)` and `V1_F50` (mirrors `16×16` `18/20` vs `F20`):**
   - Zero-delay `funcsim` made `BC-FABM (48/50)` look lower power (`12.7` vs `13.2 mW`, `−3.8%`).
   - Under real slow-corner SDF delays, **`BC-FABM (48/50)` uses `+1.50 mW` (`+7.0%`) more dynamic power and `+5.4%` more PDP than `V1_F50`** (`22.80` vs `21.30 mW`, `104.10` vs `98.73 pJ`, `TC: 21.34M` vs `19.88M`) — the physical switching cost of `11` extra exact Radix-8 LUTs (`F_R8: 50 → 48`, `16` vs `15` LL) in exchange for **`−56.7%` MED, `−52.9%` MRED, `−79.4%` `|bias|`, and `−54.5%` max `|e|`**.
3. **Visual:** [dash_E_32x32_sdf_timesim_clean.png](../COMPARATIVE_MULTIPLIERS/FINAL_COMPARISON/charts/dash_E_32x32_sdf_timesim_clean.png).
