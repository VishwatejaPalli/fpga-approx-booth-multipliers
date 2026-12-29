# Formal Verification Implementation Plan (`formal_equiv/`)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

> **Strict Isolation Rule:** This is an **independent verification track**. Nothing in `v1_baseline/`, `v2/`, `COMPARATIVE_MULTIPLIERS/`, `docs/01–16`, `IMPROVEMENT_PLAN.md`, or `REPORT/PPT/` (47-slide PDF) will be modified. All scripts, proof configurations, logs, counterexamples, and reports live exclusively inside `formal_equiv/`.

> **Evidence Rule:** No design or property is marked `PASS` / proven unless a formal solver finishes with an explicit proof result (`PASS`). Actual solver runtimes are logged rather than assumed. Any `FAIL`, `UNKNOWN`, or `TIMEOUT` is reported verbatim with its counterexample witness (`.vcd` / `.yw`) when available.

---

## 1. Objectives & Verification Taxonomy

We strictly separate **two distinct verification goals**:

1. **Equivalence Verification (`F2`, `F3`, `F4`)** — Designs intended to compute the **exact same function**:
   $$F_{\text{ref}}(A, B) \equiv F_{\text{dut}}(A, B) \quad \forall (A, B) \in [-2^{n-1},\, 2^{n-1}-1]^2$$
   *(For sequential `A4_16x16_F18_PIPE2`, equivalence is checked with 2-cycle latency offset after reset.)*

2. **Property & Invariant Verification (`F5`)** — Approximate multipliers (`V1`, `BC-FABM`) are **intentionally not equal** to `Exact`, so we verify targeted formal properties instead:
   - Zero-operand behavior: $A = 0 \implies P_{\text{approx}} = 0$ and $B = 0 \implies P_{\text{approx}} = 0$ *(Note: if `App_radix8`/`App_radix16`/`Type-A*` introduces a nonzero residual at `0`, report as `FAIL` and save the counterexample witness — recall the `1M` outer-product dataset had `zero_ref = 0`.)*
   - Exact-region invariance: inputs whose active Booth windows and accumulation columns fall strictly above the approximation threshold $F$ satisfy $P_{\text{approx}} = P_{\text{exact}}$.
   - Signed-width / X-propagation invariants: deterministic 2's-complement bit width (`32`-bit / `64`-bit), no unintended `X`/`Z` under legal binary inputs.
   - Structural sanity: e.g., `D1`/`D2` operand-isolation gating does not alter functional output when Booth digit encodes zero (`0000`/`1111` or `00000`/`11111`).

---

## 2. Directory Structure

```text
formal_equiv/
├── IMPLEMENTATION_PLAN.md      # This plan
├── README.md                   # Tool setup, solver versions, reproduce commands
├── rtl/                        # Read-only copies/wrappers & Xilinx primitive shims (if needed)
├── scripts/
│   ├── run_formal_suite.py     # Orchestrates F1–F5 with per-proof timeouts & CSV logging
│   └── verify_primitives.py    # Cross-checks F1 Yosys prims vs. AMD UG574 / Vivado truth tables
├── proofs/
│   ├── F1_primitives/          # CARRY4, CARRY8 (SINGLE_CY8 & DUAL_CY4), LUT6, LUT6_2
│   ├── F2_v1_architectures/    # A1 vs A2, A3, D1, D2, and 2-cycle A4
│   ├── F3_v2c_architectures/   # V2 (CARRY4) vs V2C (CARRY8) vs _INF (16×16 & 32×32)
│   ├── F4_exact_multiplier/    # Sub-blocks (Tri_a, Acc_Radix8, Carry_Chains) + Exact 16b hier.
│   └── F5_approx_properties/   # SymbiYosys (.sby) invariants on V1 & V2C
├── results/
│   ├── logs/                   # Full solver stdout/stderr per proof ID
│   ├── counterexamples/        # .vcd / .yw witnesses for any FAIL
│   └── formal_summary.csv      # Structured proof ledger (schema in Section 5)
└── reports/
    └── formal_verification_report.md
```

**External Toolchain Location (outside repo to avoid ~2 GB bloat):**
- `C:\Users\palli\oss-cad-suite\` — portable **YosysHQ OSS CAD Suite (`windows-x64`)**, no registry/system PATH pollution (activated via `environment.bat` inside runner subprocesses only).
- Tools verified in **F0**: `yosys`, `eqy`, `sby`, `yosys-abc`, `z3`, `bitwuzla`, `kissat` (record exact build date and version strings in `README.md` and report).

---

## 3. Staged Execution Plan (`F0` → `F5`)

### Stage F0 — Portable Toolchain Install & Smoke Test
1. Download the latest official `windows-x64` release of `YosysHQ/oss-cad-suite-build` into `C:\Users\palli\oss-cad-suite\`.
2. Record release tag, archive filename, and SHA-256 hash.
3. Verify each executable responds with version/help (`yosys -V`, `eqy --version`, `sby --version`, `z3 --version`, `bitwuzla --version`, `kissat --version`).
4. Run a 2-bit adder `sby` + `eqy` smoke test (confirm clean `PASS` and deliberate 1-bit bug `FAIL` with `.vcd` witness).

### Stage F1 — Xilinx Primitive Model Verification *(Prerequisite for F2–F5)*
Never blindly trust `techlibs/xilinx/cells_sim.v`. Independently verify every Xilinx primitive instantiated across our RTL:

| Proof ID | Primitive / Mode | Verification Method | Key Checks |
|---|---|---|---|
| `F1_LUT6` | `LUT6` (`INIT[63:0]`) | Exhaustive (`64` inputs) vs. UG574 formula `INIT[{I5..I0}]` | Bit order, exact truth-table mapping |
| `F1_LUT6_2` | `LUT6_2` (`INIT[63:0]`) | Exhaustive (`64` inputs) vs. UG574 (`O5 = INIT[{1'b0,I4..I0}]`, `O6 = INIT[{I5..I0}]`) | Shared `I0..I4`, `I5` split behavior |
| `F1_CARRY4` | `CARRY4` | Formal `sby` + exhaustive corner sweep vs. UG474/UG574 spec (`S[i] ? prev : DI[i]`, `O[i] = S[i] ^ prev`) | `CI`/`CYINIT` priority, `CO[3:0]`, `O[3:0]` |
| `F1_CARRY8_SINGLE` | `CARRY8` (`CARRY_TYPE="SINGLE_CY8"`) | Formal `sby` vs. UG574 (`CI` chain 0→7, `CI_TOP` ignored) | All 8 `O`/`CO` bits, `DI`/`S` mux |
| `F1_CARRY8_DUAL` | `CARRY8` (`CARRY_TYPE="DUAL_CY4"`) | Formal `sby` vs. UG574 (two independent 4-bit chains via `CI` and `CI_TOP`) | Independence of `CO[3]`→bit 4 |

- **Optional cross-check against Vivado:** Compare a small `xsim` simulation of each primitive from Vivado's `unisims_ver` against Yosys's `cells_sim.v` over random + boundary inputs so primitive semantics match Vivado `2026.1` identically.
- **Gate:** If any primitive mismatch appears in `F1`, fix/wrap it in `formal_equiv/rtl/xilinx_formal_prims.v` before proceeding to `F2`.

### Stage F2 — `V1` Cross-Architecture Equivalence (`16×16`)
All targets compare against `v1_baseline/RTL/ABM_16x16_F18/` (`top` with `CARRY4` instantiation):

| Proof ID | Design A (Ref) | Design B (DUT) | Type | Approach / Timeout |
|---|---|---|---|---|
| `F2_A1_vs_V1` | `v1_baseline/RTL/ABM_16x16_F18` | `v2/speed_optimization/A1_16x16_F18_CARRY4` | Comb. Equiv. | `eqy` (partitioned) / `yosys equiv`, `180 s` |
| `F2_A1_vs_A2` | `A1_16x16_F18_CARRY4` | `v2/speed_optimization/A2_16x16_F18_CARRY8` | Comb. Equiv. | `eqy` (`SINGLE_CY8`), `300 s` |
| `F2_A1_vs_A3` | `A1_16x16_F18_CARRY4` | `v2/speed_optimization/A3_16x16_F18_INFERRED` | Comb. Equiv. | `eqy` / `sby` (`abc`, `bitwuzla`, `kissat`), `300 s` |
| `F2_A1_vs_D1` | `A1_16x16_F18_CARRY4` | `v2/power_optimization/D1_16x16_F18_ISO_FREE` | Comb. Equiv. | `eqy` / `sby` (checks `0000`/`1111` gating), `300 s` |
| `F2_A1_vs_D2` | `A1_16x16_F18_CARRY4` | `v2/power_optimization/D2_16x16_F18_ISO_KEEP` | Comb. Equiv. | `eqy` / `sby` (checks `0000`/`1111` gating), `300 s` |
| `F2_A2_vs_A4` | `A2_16x16_F18_CARRY8` (2-cyc pipe ref) | `v2/speed_optimization/A4_16x16_F18_PIPE2` | Seq. Equiv. | `sby` BMC (`depth=8`) + `prove` (k-induction), `300 s` |

*(If `D1`/`D2` match fails on any input, capture the exact `.vcd` witness — remember we already rejected `D1`/`D2` on power, so discovering any subtle edge-case mismatch would be bonus rigor.)*

### Stage F3 — `BC-FABM` Cross-Architecture Equivalence (`16×16` & `32×32`)

| Proof ID | Design A (Ref) | Design B (DUT) | Width | Approach / Timeout |
|---|---|---|---|---|
| `F3_V2_16_18_C4_vs_C8` | `v2/accuracy_optimization/V2_16x16_Fr8_16_Fp_18` | `v2/combined_architecture/V2C_16x16_Fr8_16_Fp_18_C8` | `16×16` | `eqy` (`SINGLE_CY8`), `300 s` |
| `F3_V2_16_18_C8_vs_INF` | `V2C_16x16_Fr8_16_Fp_18_C8` | `v2/combined_architecture/V2C_16x16_Fr8_16_Fp_18_INF` | `16×16` | `eqy` / `sby`, `300 s` |
| `F3_V2_18_20_C4_vs_C8` | `v2/accuracy_optimization/V2_16x16_Fr8_18_Fp_20` | `v2/combined_architecture/V2C_16x16_Fr8_18_Fp_20_C8` | `16×16` | `eqy` (`SINGLE_CY8`), `300 s` |
| `F3_V2_18_20_C8_vs_INF` | `V2C_16x16_Fr8_18_Fp_20_C8` | `v2/combined_architecture/V2C_16x16_Fr8_18_Fp_20_INF` | `16×16` | `eqy` / `sby`, `300 s` |
| `F3_V2C_32_C8_vs_32_REF` | `32×32` decoupled `CARRY4` reference wrapper *(created inside `formal_equiv/rtl/`, same `F_R8/F_PPA`)* | `v2/scalability_32x32/V2C_32x32_Fr8_{28_Fp_30,38_Fp_40,48_Fp_50}_C8` | `32×32` | `eqy` partitioned by `Carry_Chains_1..5` + `Tri_a`, `600 s` |

*(If any `32×32` full-chip proof hits `600 s`, log `TIMEOUT` honestly and decompose into per-module `Tri_a` + `Carry_Chains_1..5` equivalence checks!)*

### Stage F4 — Exact Arithmetic Sub-Blocks & Exact Multiplier Hierarchy

#### F4a — Individual Arithmetic Sub-Blocks (Fast SMT/SAT, `60 s` each)
- `Triple_A_Generation_16` (`16b`, `CARRY4` & `CARRY8`) ≡ `$signed(a) * 3` (check exact output width & sign extension)
- `Triple_A_Generation` (`32b`, `CARRY4` & `CARRY8`) ≡ `$signed(a) * 3`
- `Acc_Radix8_16` & `Acc_Radix8` ≡ exact Booth radix-8 partial-product row function `{0, ±A, ±2A, ±3A, ±4A}` (with exact negation bit!)
- `Carry_Chains_1_16`, `Carry_Chains_2_16` (`CARRY4` & `CARRY8`) ≡ behavioral `prop/gen/cin` ripple/CLA adder equation
- `Carry_Chains_1..5` (`32b`, `CARRY4` & `CARRY8`) ≡ behavioral `prop/gen/cin` adder equation

#### F4b — Full Exact Multiplier Proofs (`16×16` Hierarchical; `32×32` Decomposition Only)
- Reference: independent signed Verilog `$signed(a) * $signed(b)` (`32`-bit / `64`-bit).
- Targets from `COMPARATIVE_MULTIPLIERS/EXACT/`:
  - `R16_BOOTH` (`16×16` hybrid radix-8/16 exact Booth) — first try monolithic (`abc cec` / `bitwuzla` / `kissat`, `600 s`), then **hierarchical** if monolithic times out:
    1. Prove Booth encoder / PPG rows equal exact signed multiples
    2. Prove compressor / CSA tree preserves exact sum
    3. Prove final carry-propagate adder equals `S + C`
  - `ACC_MULT` (`16×16` structural Baugh–Wooley) — same monolithic (`600 s`) → hierarchical fallback (`PP array` → `CSA reduction` → `final CPA`).
  - `32×32` exact monolithic proof: **not expected to close in flat SAT**; only attempt sub-block / row-level verification unless an algebraic/SMT solver handles it within `600 s` (log `TIMEOUT` transparently if so).

### Stage F5 — Approximate Multiplier Property Verification (`SymbiYosys`)
Run on **`V1_F14`, `V1_F18`, `V1_F20`, `V2C_16_18_C8`, `V2C_18_20_C8`** (`16×16`) and **`V2C_32_48_50_C8`** (`32×32`, `300 s` timeout):

| Property ID | Formal Assertion | Expected Outcome / Handling |
|---|---|---|
| `F5_ZERO_A` | `assert (a == 0) -> (product == 0)` | **Test honestly** — save `.vcd` witness if `FAIL` (expected risk due to approx `Type-A*` / `App_radix8`) |
| `F5_ZERO_B` | `assert (b == 0) -> (product == 0)` | **Test honestly** — save `.vcd` witness if `FAIL` |
| `F5_ZERO_BOTH` | `assert (a == 0 && b == 0) -> (product == 0)` | Expected `PASS` or reveals constant offset |
| `F5_EXACT_REGION` | Inputs with `b` restricted so all active approximated bits/windows vanish (`P_approx == P_exact`) | Verifies exact upper MSBs & Booth boundary are bug-free |
| `F5_SIGN_EXT_BOUNDS` | Verify `product` width matches `2n`, no constant-stuck MSB, and sanity-check `max_abs` upper bound if solver closes within `300 s` | Log `PASS` / `FAIL` / `TIMEOUT` verbatim |
| `F5_V2C_F_PARAM` | Verify parameter `F_R8`/`F_PPA` boundary cases (e.g., `32×32` `F=49` generate loop) instantiate cleanly without elaboration warnings or undriven nets (`yosys check -assert`) | Structural proof against undriven/multi-driven nets |

---

## 4. Solver Strategy & Timeouts

1. **Try structural cut-point equivalence first (`eqy`):** Ideal for `F2` and `F3` (`CARRY4 ≡ CARRY8`, `V1 ≡ A3`, `V1 ≡ D1/D2`).
2. **Fallback solver ladder for hard cones (`sby` / `yosys`):**
   - `smtbmc bitwuzla` (often fastest on bit-vector arithmetic)
   - `smtbmc z3`
   - `abc bmc3` / `abc pdr` / `abc cec`
   - `aiger` + `kissat` (strong CDCL SAT for combinational cones)
3. **Hard time budgets:** `60 s` (primitives & sub-blocks), `300 s` (`16×16` full designs & `F5`), `600 s` (`32×32` / hierarchical `F4b`). Record `TIMEOUT` cleanly rather than hanging indefinitely.

---

## 5. Mandatory Result Logging Schema (`formal_equiv/results/formal_summary.csv`)

Every single proof attempt writes one row (never omitting failures or timeouts):

| Column | Description |
|---|---|
| `proof_id` | Unique identifier (e.g., `F2_A1_vs_A2`, `F5_ZERO_A_V2C_18_20`) |
| `stage` | `F1`, `F2`, `F3`, `F4a`, `F4b`, or `F5` |
| `design_a` | Reference module / path / specification |
| `design_b` | DUT module / path |
| `width` | `prim`, `16x16`, or `32x32` |
| `verification_type` | `Equivalence` (comb./seq.), `Property`, or `Structural Check` |
| `tool` | `yosys`, `eqy`, or `sby` (with version) |
| `solver` | Exact backend (`z3`, `bitwuzla`, `abc`, `kissat`, etc.) |
| `result` | `PASS`, `FAIL`, `UNKNOWN`, or `TIMEOUT` |
| `runtime_s` | Measured wall-clock runtime in seconds |
| `counterexample` | Relative path to `.vcd`/`.yw` witness (or `NONE`) |
| `proof_scope` | Exact inputs, latency, constraints, or properties proven |
| `notes` | Any decomposition steps, primitive wrappers, or caveats |

---

## 6. Acceptance Criteria & Final Deliverable

1. **Zero silent edits** outside `formal_equiv/`.
2. **`F1` passes 100%** (or documented wrapper resolves every discrepancy vs. AMD UG574 / Vivado `xsim`) before interpreting `F2`–`F5`.
3. **Every proof in `F2`–`F5`** runs to completion or explicit `TIMEOUT` and is logged in `formal_summary.csv` with solver log saved under `results/logs/`.
4. **Final report:** `formal_equiv/reports/formal_verification_report.md` summarizing:
   - Exact OSS CAD Suite build tag, SHA-256, and solver versions
   - Summary table of all proofs (`PASS` / `FAIL` / `UNKNOWN` / `TIMEOUT` counts + actual runtimes)
   - Detailed analysis of any `FAIL` counterexamples (especially `F5` zero-operand checks or `D1`/`D2` edge cases!)
   - Clear boundary statement distinguishing **proven equivalence**, **verified properties**, **timeouts/decompositions**, and **Vivado simulation evidence** (without conflating approximate multipliers with exact equivalence).

---

## 7. Ready to Execute

When approved (`"yes start"`), execution proceeds strictly in order:
**`F0` (install & verify OSS CAD Suite at `C:\Users\palli\oss-cad-suite`) → `F1` → `F2` → `F3` → `F4a`/`F4b` → `F5` → `formal_verification_report.md`.**
