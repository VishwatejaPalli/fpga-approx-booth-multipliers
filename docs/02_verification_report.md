# Deliverable 2: Verification Report (Exhaustive Sub-Blocks, Directed Corners, Randomized & Gate-Level)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

**Scope:** All 9 V1 baseline designs (`Exact_16x16`, `Exact_32x32`, `ABM_16x16_F14/16/18/20`, `ABM_32x32_F30/40/50`), the `32×32 F=49` boundary configuration, and all 9 V2 hardware variants.

> **Important Verification Distinction:** Approximate multipliers are **not** expected to match exact products on every input. Exact functional equivalence applies only to `Exact_16x16`, `Exact_32x32`, and exact sub-blocks (`Triple_A_Generation`, `Acc_Radix8`, `Type-A`, `Type-B`, `Sign_LUT*`). For approximate designs, verification checks: (1) zero unexpected `X`/`Z` values, (2) correct signed two's-complement bit widths (32-bit for 16×16, 64-bit for 32×32), (3) `0` mismatches against the verified reference model, and (4) reproducible error metrics.

---

## 1. Exhaustive Sub-Block Verification (0 Mismatches)
Source: [exhaustive_subblock_verification.csv](../docs/data/exhaustive_subblock_verification.csv) (`v1_baseline/SCRIPTS/run_exhaustive_subblocks_and_stats.py`).

| Sub-Block / Primitive | Exhaustive Domain | Cases Tested | Mismatches | Status |
|---|---|---:|---:|---|
| `Triple_A_Generation` (16-bit, V1 `CARRY4`/`CARRY8`) | ALL 16-bit signed `a` (`-32768..32767`) | **65,536** | 0 | **PASS** |
| `Triple_A_Generation` (V2 `A3` `{a[15],a}+{a,1'b0}`) | ALL 16-bit signed `a` (`-32768..32767`) | **65,536** | 0 | **PASS** |
| `Acc_Radix8` (`radix8_encode` + `LUT0` + `LUT2`) | ALL `(b[3:0], a[i:i-2], tri_a[i])` | **256** | 0 | **PASS** |
| `Type-A` exact PPA (`Prop`/`Gen` `LUT6` pair) | ALL 6-input truth table entries | **64** | 0 | **PASS** |
| `Type-A*` approx PPA (Tables V & VI bounds) | ALL `(6-input × cin)` entries | **128** | 0 | **PASS** (`max\|e\|=1`, err=12.5%, bias=0) |
| `App_radix8` / `App_radix16` `LUT6` (Tables II & III) | ALL 6-input truth table entries | **64** | 0 | **PASS** |
| `Sign_LUT0` (`PP0` Baugh-Wooley sign extension) | ALL `(b[3:1], a[15])` combos | **16** | 0 | **PASS** |
| `Sign_LUT1..3` (`PP1..PP4` Baugh-Wooley sign ext.) | ALL `(b[+2:-1], a[15])` combos | **32** | 0 | **PASS** |
| `Carry_Chains` algebraic eq. (`A=p\|g`, `B=~p&g`) | ALL `(prop, gen, cin)` combos | **8** | 0 | **PASS** |

*Note on full 16×16 exhaustive testing:* $2^{32} = 4.29\times 10^9$ pairs is impractical in Vivado XSim (~hours–days per config). Exhaustive verification of every building block **plus** full directed/randomized/gate-level verification below gives strong structural coverage.

---

## 2. Directed Signed Corner-Case Verification (XSim RTL, 10/10 PASS)
Source: [corner_case_summary.csv](../v1_baseline/RESULTS/corner_cases/corner_case_summary.csv) and [corner_case_key_pairs.csv](../v1_baseline/RESULTS/corner_cases/corner_case_key_pairs.csv).

Test vectors include `0 × 0`, `0 × ±max`, `1 × -1`, `-1 × -1`, `max_pos × -1`, `min_neg × 1`, `min_neg × -1` (signed overflow boundary check), `max_pos × max_pos`, `min_neg × min_neg`, `max_pos × min_neg`, alternating patterns (`0x5555`/`0xAAAA`, `0x55555555`/`0xAAAAAAAA`), values around powers of two (`2^k - 1, 2^k, 2^k + 1` and negatives), long runs of `0`s and `1`s, and explicit **`32×32 F=49` generate-loop boundary verification**.

| Design | Width | Vectors | `X`/`Z` Errors | Exact Matches | Exact (%) | Max `\|Error\|` | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| `Exact_16x16` | 16 | 7,921 | 0 | 7,921 | **100.00%** | **0** | **PASS** |
| `ABM_16x16_F14` | 16 | 7,921 | 0 | 1,023 | 12.92% | 73,726 | **PASS** |
| `ABM_16x16_F16` | 16 | 7,921 | 0 | 998 | 12.60% | 109,205 | **PASS** |
| `ABM_16x16_F18` | 16 | 7,921 | 0 | 923 | 11.65% | 371,349 | **PASS** |
| `ABM_16x16_F20` | 16 | 7,921 | 0 | 863 | 10.90% | 1,419,925 | **PASS** |
| `Exact_32x32` | 32 | 34,225 | 0 | 34,225 | **100.00%** | **0** | **PASS** |
| `ABM_32x32_F30` | 32 | 34,225 | 0 | 3,837 | 11.21% | 68,719,476,976 | **PASS** |
| `ABM_32x32_F40` | 32 | 34,225 | 0 | 3,263 | 9.53% | 1,770,509,368,997 | **PASS** |
| `ABM_32x32_F49` *(boundary)* | 32 | 34,225 | 0 | 2,747 | 8.03% | 771,466,048,420,938 | **PASS** |
| `ABM_32x32_F50` | 32 | 34,225 | 0 | 2,708 | 7.91% | 1,501,201,306,047,829 | **PASS** |

*Notable documented corner-case behaviors:*
- `0 × -32768 = -8192` in `ABM_16x16`: caused by discarded `Neg` term of `PP4` (`b[15:12] = 1000`, weight $2^{13} = 8192$).
- `±max × ±1 = 0` in `ABM_16x16`: caused by `b = 0xFFFF` / `0x0001` mapping to `0` in `App_radix16` / `App_radix8`.

---

## 3. Randomized RTL Verification (1,000,000 Pairs per V1 Project)
- All **9/9** V1 projects (`Exact_16x16`, `Exact_32x32`, `ABM_16x16_F14/16/18/20`, `ABM_32x32_F30/40/50`) verified `samples = 1,000,000`, `simulation_status = PASS`, `0` malformed/`X`/`Z` rows.
- `Exact_16x16` and `Exact_32x32`: **`1,000,000 / 1,000,000` (100.0%) exact matches**, `max_abs = 0`.
- Bit-accurate Python model `model_abm16()` achieved **0 mismatches / 9,901 coprime XSim samples** across all four `F = 14, 16, 18, 20`.

---

## 4. Post-Route Gate-Level (`funcsim`) Verification (All 9 V2 Variants)
Every V2 variant was simulated **after place-and-route** using `write_verilog -mode funcsim` on 20,000 independent uniform random signed pairs (`fair_saif_16bit_20k.txt`):
- **`A2_16x16_F18_CARRY8`**, **`A3_16x16_F18_INFERRED`**, **`D1_16x16_F18_ISO_FREE`**, **`D2_16x16_F18_ISO_KEEP`:** ALL matched `V1_F18` identically (`MED = 131,542.68`, `MRED = 0.8039%`, `xz = 0`).
  - *Note:* Initial `A3` run caught a real sign-extension bug (`{1'b0, a}` instead of `{a[15], a}` producing `MRED = 105.3%`), which was fixed and re-verified bit-exact (`0` mismatches).
- **`A4_16x16_F18_PIPE2`:** First 31 samples are `0` during `glbl.v` GSR reset (`100 ns`); post-GSR **`19,969 / 19,969` (100.0%) bit-identical** to `A2`, `xz = 0`.
- **`V2_16x16_Fr8_18_Fp_20`** & **`V2C_16x16_Fr8_18_Fp_20_C8`:** Bit-identical (`MED = 231,228.24`, `MRED = 1.1291%`, `xz = 0`).
- **`V2_16x16_Fr8_16_Fp_18`** & **`V2C_16x16_Fr8_16_Fp_18_C8`:** Bit-identical (`MED = 60,795.94`, `MRED = 0.3972%`, `xz = 0`).
- Independent `100k` train/val/test RNG split verification passed for Track B ([v2_trackB_train_val_test.csv](../v2/accuracy_optimization/v2_trackB_train_val_test.csv)).

---

## 5. Full 1,000,000-Pair, Corner-Case & Cross-Layer Equivalence Validation (Winning BC-FABM + A2)
Sources: [head_to_head_1M_V1_vs_V2C.csv](../v2/RESULTS/full_1M_validation/head_to_head_1M_V1_vs_V2C.csv), [v2c_corner_cases_7921.csv](../v2/RESULTS/full_1M_validation/v2c_corner_cases_7921.csv), [v2c_equivalence_checks.csv](../v2/RESULTS/full_1M_validation/v2c_equivalence_checks.csv).

| Check | Vectors | Mismatches / X-Z | Status |
|---|---:|---:|---|
| `V2C_16x16_Fr8_18_Fp_20_C8` 1M XSim RTL (`V1` stimulus) | 1,000,000 | `0` X/Z | **PASS** (`MED=231,563`, `MRED=0.8413%`, `PRED=95.86%`) |
| `V2C_16x16_Fr8_16_Fp_18_C8` 1M XSim RTL (`V1` stimulus) | 1,000,000 | `0` X/Z | **PASS** (`MED=60,864`, `MRED=0.2488%`, `PRED=98.73%`) |
| `A2_16x16_F18_CARRY8` 1M XSim RTL (`V1` stimulus) | 1,000,000 | `0` X/Z | **PASS** (`MED=132,851`, `MRED=0.4533%`, `PRED=97.66%`) |
| **`A2_16x16_F18_CARRY8` RTL ≡ `V1 ABM_16x16_F18` RTL** | **1,000,000** | **0** | **PASS (100% identical)** |
| `V2C_18_20_C8` directed corner cases | 7,921 | `0` X/Z | **PASS** (`exact=11.12%`, `max=917,503`, −35.4% vs `V1_F20`) |
| `V2C_16_18_C8` directed corner cases | 7,921 | `0` X/Z | **PASS** (`exact=11.88%`, `max=229,375`, −38.2% vs `V1_F18`) |
| `A2_16x16_F18_CARRY8` directed corner cases | 7,921 | `0` X/Z | **PASS** (`exact=11.65%`, `max=371,349`, matches `V1_F18`) |
| `model_abm16_decoupled` ≡ `V2C_18_20_C8` routed `funcsim` / RTL | 20,000 / 90,910 | **0 / 0** | **PASS** (proves JPEG/FIR model = routed hardware) |
| `model_abm16_decoupled` ≡ `V2C_16_18_C8` routed `funcsim` / RTL | 20,000 / 90,910 | **0 / 0** | **PASS** (proves JPEG/FIR model = routed hardware) |
| `model_abm16_decoupled` ≡ `A2_CARRY8` routed `funcsim` / RTL | 20,000 / 90,910 | **0 / 0** | **PASS** |

## 6. Formal Verification Status (Tool Availability Check)
Checked host environment for standalone formal/SAT tools: `yosys`, `sby`, `verilator`, `z3`, and `symbiyosys` are **NOT_FOUND** on this Windows host, and Vivado `2026.1` does not include standalone formal property verification for arbitrary `LUT6`/`CARRY8` netlists. Therefore, external formal equivalence remains an open follow-on item (recommended: `Yosys`/`SymbiYosys` SAT equivalence on `Exact_16x16`, `A1 ≡ A2 ≡ A3 ≡ D1 ≡ D2`, and exact sub-blocks).
