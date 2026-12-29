# Deliverable 5: V2 Ablation Study & Optimization Analysis (16×16)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

**Objective & Acceptance Criteria (Defined Before Selection):**
> Improve accuracy while maintaining or improving delay and power, without significant hardware-resource overhead, relative to the locked V1 baseline (`xcvu065-ffvc1517-3-e`, Vivado `2026.1`, `OOC`, **100.0% SAIF, `fb = 0`**).

Specifically, each winning V2 variant is checked against:
1. `MED` and `MRED` reduced **without** inflating `bias` or `max_abs` (held-out 100k test split verified).
2. `OOC` delay $\le$ comparable V1 reference.
3. Dynamic power $\le$ comparable V1 reference (100% SAIF).
4. `LUT` overhead minimal (≤ +8 LUTs, and fewer LUTs than stepping `F` down by 2 in V1).

---

## 1. Controlled Ablation Matrix (Common Reference: `B0 = V1_F18`, `F_ppa = 18`)

| ID | Design | Track / Isolated Modification | LUT | ΔLUT vs B0 | Delay (ns) | ΔDelay vs B0 | Dyn (mW) | ΔPwr vs B0 | PDP (pJ) | MED (20k) | MRED % | Bias (20k) | Verdict |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **B0** | `ABM_16x16_F18` (`A1`) | Original FABM (`F_r8=18, F_ppa=18, CARRY4`) | 194 | 0 | 3.553 | 0.0% | 3.6 | 0.0% | 12.79 | 131,543 | 0.804% | −44,196 | Baseline |
| **V2-A** | `V2_16x16_Fr8_16_Fp_18` | **Accuracy only:** decoupled `F_r8=16, F_ppa=18` | 202 | +8 | 3.465 | **−2.5%** | 3.6 | 0.0% | **12.47** | **60,796 (−53.8%)** | **0.397% (−50.6%)** | **−2,495 (−94.4%)** | **PASS (Win)** |
| **V2-B₁** | `D1_16x16_F18_ISO_FREE` | **Power only:** Booth operand isolation (free opt) | 338 | **+144** | 3.849 | +8.3% | 6.0 | **+66.7%** | 23.09 | 131,543 | 0.804% | −44,196 | **FAIL (Pruned)** |
| **V2-B₂** | `D2_16x16_F18_ISO_KEEP` | **Power only:** Booth operand isolation (`keep=true`) | 288 | **+94** | 3.829 | +7.8% | 6.1 | **+69.4%** | 23.36 | 131,543 | 0.804% | −44,196 | **FAIL (Pruned)** |
| **V2-C₁** | `A2_16x16_F18_CARRY8` | **Speed/carry only:** native UltraScale `CARRY8` | 194 | 0 | 3.553 | 0.0% | **3.5** | **−2.8%** | **12.44** | 131,543 | 0.804% | −44,196 | **PASS (−0.1 mW)** |
| **V2-C₂** | `A3_16x16_F18_INFERRED` | **Speed/carry only:** behavioral inferred `+` | 219 | +25 | 4.598 | **+29.4%** | 4.3 | +19.4% | 19.77 | 131,543 | 0.804% | −44,196 | **FAIL (Pruned)** |
| **V2-C₃** | `A4_16x16_F18_PIPE2` | **Pipeline (separate):** 2-stage, `clk=3.0 ns` | 192 (+127 FF) | −2 (+127 FF) | 2.456 *(stage)* | −30.9% *(stage)* | 17.4 @333MHz *(5.2 @100)* | +45% *(E/op)* | — | 131,543* | 0.804%* | −44,196* | Separate arch |
| **V2-D** | *(Acc. + Power `D1`/`D2`)* | **Pruned by ablation** | — | — | — | — | — | — | — | — | — | — | **Omitted** (`V2-B` hurts +67–69% pwr) |
| **V2-E** | **`V2C_16x16_Fr8_16_Fp_18_C8`** | **Acc. + `CARRY8` (`V2-A + V2-C₁`)** | **202** | **+8** | **3.465** | **−2.5%** | **3.5** | **−2.8%** | **12.13 (−5.2%)** | **60,796 (−53.8%)** | **0.397% (−50.6%)** | **−2,495 (−94.4%)** | **PASS (Best Acc/LUT)** |
| **V2-F** | *(Dynamic `F` / Track C)* | Threshold-based runtime `F` selector | — | — | — | — | — | — | — | — | — | — | **Deferred** (future work) |

*\*`A4` post-GSR (`19,969/19,969` samples) matches `A2` identically.*

---

## 2. Second Tier Ablation (`F_ppa = 20`: `V1_F20` → `V2C_16x16_Fr8_18_Fp_20_C8`)

| Design | LUT | Delay (ns) | Dyn (mW) | PDP (pJ) | MED (20k) | MRED % | Bias (20k) | JPEG Edges PSNR | FIR MSE (`a=h,b=x`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `V1_F20` | 183 | 3.315 | 3.3 | 10.94 | ~521k *(100k)* | ~2.31% | −179,655 | 34.82 dB | 32,282 (`a=x,b=h` best V1) |
| `V1_F18` | 194 | 3.553 | 3.6 | 12.79 | 131,543 | 0.804% | −44,196 | 40.61 dB | 1,411 (`a=x,b=h` best V1) |
| `V2_16x16_Fr8_18_Fp_20` *(A only)* | 191 | 3.425 | 3.4 | 11.64 | 231,228 | 1.129% | −7,745 | **40.50 dB** | **3,054** |
| **`V2C_16x16_Fr8_18_Fp_20_C8`** *(A + C8)* | **191** | **3.425** | **3.3** | **11.30** | **231,228** | **1.129%** | **−7,745** | **40.50 dB** | **3,054** |

- **vs. `V1_F18`:** `V2C_18_20_C8` uses **3 fewer LUTs**, is **0.128 ns faster**, consumes **0.3 mW less dynamic power**, achieves **−11.6% lower PDP** (`−13.0%` vs `Exact_16x16`), and beats `V1_F18` on JPEG `zoneplate_texture` (`36.15` vs `36.09 dB`).
- **vs. `V1_F20` (full 1,000,000-pair XSim validation):** Same `3.3 mW` dynamic power for `+8` LUTs while cutting `MED` **−56.3%** (`530,094 → 231,563`), `MRED` **−50.6%** (`1.7027% → 0.8413%`), `bias` **−97.1%** (`−175,398 → −5,006`), `max_abs` **−55.0%** (`3.72M → 1.67M`), `PRED ≤ 2%` **`91.70% → 95.86%`**, rescuing JPEG edges by **+5.68 dB**, and cutting FIR MSE by **10.6×** with zero-cost operand placement.
- **Note on `V2C_16_18_C8` vs. `V1_F18` (full 1,000,000-pair XSim validation):** `MED` **−54.2%** (`132,851 → 60,864`), `MRED` **−45.1%** (`0.4533% → 0.2488%`), `bias` **−96.4%** (`−43,177 → −1,533`), `max_abs` **−50.5%** (`879.7k → 435.9k`), `PRED ≤ 2%` **`97.66% → 98.73%`**.

---

## 3. Why Each Modification Helped or Hurt
1. **Why `V2-A` (Decoupled `F_r8 = F_ppa − 2`) dominates:** Restoring 2 exact Radix-8 bits per row targets the #1 measured bottleneck (`App_radix8` = `40%–62%` of MED) at `+8 LUT6`s total, reducing its negative truncation bias by `4×` so it cancels `Type-A*`'s slight positive bias—improving `MED`, `MRED`, `PRED`, `bias`, and `max_abs` simultaneously.
2. **Why `V2-C₁` (Native `CARRY8`) consistently shaved `0.1 mW` (3/3 pairs):** Identical LUT/delay (`194 / 3.553 ns`, `191 / 3.425 ns`, `202 / 3.465 ns`), while eliminating minor `CARRY4 → CARRY8` retargeting artifacts.
3. **Why `V2-B` (Operand Isolation) failed on FPGA:** Unlike ASICs where a 2-transistor AND gate isolates switching cheaply, FPGAs map row-wise gating (`nz_k ? mult_a : 0`) to `+94 to +144` extra `LUT6` muxes plus interconnect capacitance, swamping the `12.5%–25%` switching reduction.
4. **Why `V2-C₂` (Inferred `+` carry) failed:** Behavioral `A_op + B_op` inserted an extra LUT logic level before `CARRY8`, breaking Vivado's single-stage `LUT6 → CARRY8` direct packing (`+25` LUTs, `+29.4%` delay, `+19.4%` power).
5. **Other Rejected Accuracy Ideas (Software Ablation):**
   - Constant bias shift `P_approx + C`: worsened `MRED` by **`+22% to +38%`** (`16×16`).
   - 0-LUT `App_radix8` `000 → +1A` flip: exploded `MRED` **`2.40% → 23.12%` (~10×)**.
   - Modifying `Type-A*` `INIT_PROP_STAR`: proven already **0-bit globally optimal** for `gen* = I2`.
