# 17 — V3 `ZERO_A` Hardware Gating Study (`16×16`, Formal + SDF Glitch Analysis)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

**Objective:** Test whether adding hardware `ZERO_A` (`a == 0 ⇒ product == 0`) gating on top of locked `V2C_16x16_Fr8_18_Fp_20_C8` is worthwhile compared to the zero-cost architectural rule of routing zero-prone/sparse operands to port **`b`** (where `ZERO_B` is already formally proven `6/6 PASS`).

**Verification Method:** 100% software-verified — **no physical FPGA board required**.
- **Formal:** YosysHQ OSS CAD Suite `2026-12-26` (`SBY v0.72` + `Bitwuzla 0.9.1`), exhaustive over all `2³² = 4,294,967,296` signed input pairs.
- **Simulation:** Vivado `2026.1` XSim (`1,000,000` random pairs + `7,921` directed corners with explicit `a=0` & `b=0` checks).
- **Hardware:** `xcvu065-ffvc1517-3-e`, Vivado `2026.1` OOC (`-max_dsp 0`), `100.0%` SAIF (`fb = 0`), **both** zero-delay `funcsim` (`20k @ 100 MHz`) **and** slow-corner SDF `timesim` (`5k @ 100 MHz` post-`110 ns` GSR, `INFO: [XSIM 43-3452]` verified in `xelab.log`, High confidence, static floor `0.648 W`).

Raw CSVs: [v3_formal_summary.csv](../v3/RESULTS/v3_formal_summary.csv) and [v3_zero_a_summary.csv](../v3/RESULTS/v3_zero_a_summary.csv).

---

## 1. Tested Variants (Isolated in `v3/`)

Both designs preserve `Approxi_Multi #(.F_R8(18), .F_S1(20), .F_S2(20))` untouched and add minimal `a_nz = |a;` gating:
- **`V3A_16x16_OUT_GATE`** ([top.v](../v3/V3A_16x16_OUT_GATE/rtl/top.v)): `assign product = a_nz ? p_raw : 32'd0;` (32-bit output zero-masking).
- **`V3B_16x16_B_GATE`** ([top.v](../v3/V3B_16x16_B_GATE/rtl/top.v)): `wire [15:0] b_eff = a_nz ? b : 16'd0;` (16-bit input gating exploiting our formally proven `ZERO_B` theorem).

---

## 2. Formal Verification Results (6/6 Exhaustive `PASS`, `24.67 s` Total)

| Design | `ZERO_A` (`a=0 ⇒ P=0`) | `ZERO_B` (`b=0 ⇒ P=0`) | `NZ_EQUIV_V2C` (`a≠0 ⇒ P=P_V2C`) | Scope |
|---|---|---|---|---|
| `BC-FABM (18/20)` *(baseline)* | **FAIL** (`−1,152`) | **PASS** | Ref | `formal_equiv/` |
| **`V3A_16x16_OUT_GATE`** | **PASS** (`4.52 s`) | **PASS** (`3.92 s`) | **PASS** (`5.55 s`) | All `2³²` pairs |
| **`V3B_16x16_B_GATE`** | **PASS** (`4.02 s`) | **PASS** (`3.49 s`) | **PASS** (`3.17 s`) | All `2³²` pairs |

Functional checks confirm **bit-exact** preservation on `1,000,000` pairs (`MED = 231,563.27`, `MRED = 0.8413%`, `PRED = 95.8561%`, `bias = −5,005.87`, `xz = 0`) and `7,921` corners (`a=0`: `89/89` exact `0`; `b=0`: `89/89` exact `0`).

---

## 3. Hardware Cost — `BC-FABM-OG` & `BC-FABM-BG` vs. `BC-FABM (18/20)` & `Exact_16x16`

| Design | `LUT` | `C8` | Delay (ns) | Logic / Route | `LL` | `fs` Dyn (mW) | **`ts` SDF Dyn (mW)** | **`ts` PDP (pJ)** | `ts` `TC` (5k) | SAIF (`fb`) | `ZERO_A` |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---|
| `Exact_16x16` (`a*b`) | 264 | 25 | 3.821 | 1.896 / 1.925 | 12 | 3.4 | **6.1** | **23.31** | — | `100.0%` (`0`) | PASS |
| **`BC-FABM (18/20)` (port-`b` rule)** | **191** | **8** | **3.425** | 1.577 / 1.848 | **9** | **3.3** | **5.1** | **17.47** | — | `100.0%` (`0`) | Rule* |
| `V3A_16x16_OUT_GATE` | 227 (`+18.8%`) | 8 | 3.542 (`+3.4%`) | 1.741 / 1.801 | 11 | 3.9 (`+18.2%`) | **7.1 (`+39.2%`)** | **25.15 (`+44.0%`)** | 5,727,395 | `100.0%` (`0`, `352/352`) | **PASS** |
| `V3B_16x16_B_GATE` | 210 (`+9.9%`) | 8 | 3.758 (`+9.7%`) | 1.510 / 2.248 | 10 | 5.2 (`+57.6%`) | **8.0 (`+56.9%`)** | **30.06 (`+72.1%`)** | 7,195,087 | `100.0%` (`0`, `335/335`) | **PASS** |

*Percentages in parentheses are relative to `BC-FABM (18/20)` (`191 LUT, 3.425 ns, 3.3 fs / 5.1 ts mW, 17.47 pJ`).*  
*\*`BC-FABM` guarantees exact zero output with zero added hardware whenever the zero-prone operand is connected to port `b`.*

---

## 4. Root-Cause Diagnosis (Why Hardware `ZERO_A` Gating Hurts So Much)

Zero-delay `funcsim` toggle-count inspection proves the power increase is **genuine physical switching, not a measurement artifact** (all `100.0%` SAIF, `fb = 0`, `SDF = True`):
- `BC-FABM (18/20)` (`funcsim`): `945` nets, `sum_TC = 10,390,414`, `avg_TC = 10,995`
- `V3A_OUT_GATE` (`funcsim`): `1,010` nets (`+65`), `sum_TC = 11,216,399` (`+7.9%`), adds `+36` LUTs and `+2` logic levels (`9 → 11`) at the output, lifting SDF glitching from `5.1 → 7.1 mW` (**`25.15 pJ`**, worse than `Exact_16x16`'s `23.31 pJ`).
- `V3B_B_GATE` (`funcsim`): `1,014` nets (`+69`), `sum_TC = 12,184,336` (**`+17.3%`**), `avg_TC = 12,016` (`+9.3%` per net). Reading `V3B_16x16_B_GATE_ooc_timing.rpt` reveals why: Vivado absorbed `|a` across the `radix8_encode*` boundary, dissolving the clean `Triple_A_Generation` carry structure and creating a **32-fanout `LUT5` (`0.527 ns` route)** at the front of `radix8_encode2` — driving route delay to `2.248 ns` (`+21.6%`), `fs` power to `5.2 mW` (`+57.6%`), and SDF `ts` PDP to **`30.06 pJ`** (`+29.0%` worse than `Exact_16x16`).

---

## 5. Engineering Verdict & Conference-Paper Takeaway

**Reject hardware `ZERO_A` gating (`BC-FABM-OG` and `BC-FABM-BG`) for default UltraScale deployment; retain `BC-FABM` + the zero-cost port-`b` operand rule.**
- If an external interface **can** route zero-prone/sparse operands (audio silence, pruned NN weights, FIR taps/zero-padded streams) to port **`b`**, `BC-FABM (18/20)` delivers exact zero outputs **for free** (`−36` to `−19` LUT, `−2.0` to `−2.9 mW` SDF, **`−30.5%` to `−41.9%` SDF PDP** vs. `V3A`/`BC-FABM-BG`).
- Only if a fixed bus cannot swap ports *and* strictly requires `a=0 ⇒ P=0`, **`V3A_OUT_GATE`** is the preferred fallback over `BC-FABM-BG` (`−0.216 ns`, `−0.9 mW` SDF, `−16.3%` SDF PDP vs. `BC-FABM-BG`) — clearly documenting that naive `ZERO_A` gating erases `BC-FABM`'s glitch-aware power advantage over `Exact_16x16` (a strong, non-obvious negative result for the conference paper!).

*(Note: A future `V3C` experiment with `(* DONT_TOUCH = "yes" *)` on `ABM` or targeted `App_radix8/16`-only zero masking could test whether protecting `Tri_a` avoids `BC-FABM-BG`'s dissolution overhead.)*
