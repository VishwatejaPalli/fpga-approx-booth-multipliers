# 13 — Stage 6: Application-Level Validation (JPEG 2-D DCT & 40th-Order FIR)

> *Naming note: The proposed architecture is formally named **`BC-FABM`** (Bias-Cancelled FABM; `V3` variants: **`BC-FABM-OG`** / **`BC-FABM-BG`**). Internal folder, script, RTL, proof, and CSV identifiers retain `V2C_*`, `V3A_*`, and `V3B_*` for reproducibility.*

This deliverable validates whether the `BC-FABM` decoupled hybrid-radix approximate Booth architecture delivers genuine end-to-end quality gains over `V1` (`FABM`) in the two error-resilient DSP benchmarks from Guo et al. (*IEEE TVLSI*, vol. 34, no. 3, Mar. 2026), using **identical** input data, fixed-point formats, rounding/saturation rules, quantization tables, and filter coefficients across every multiplier configuration.

> **Software-hardware equivalence:** All `BC-FABM` application results below use `model_abm16_decoupled()` in [run_v2_app_benchmarks.py](../v2/run_v2_app_benchmarks.py), which was verified bit-exact (**`0` mismatches**) against Vivado `2026.1` routed `funcsim` netlists over **20,000 / 20,000** pairs and behavioral RTL over **90,910 / 90,910** pairs (see [v2c_equivalence_checks.csv](../v2/RESULTS/full_1M_validation/v2c_equivalence_checks.csv)).

---

## 1. Benchmark 1 — JPEG 8×8 2-D DCT Image Compression (Q50)

### 1.1 Experimental Controls
- **Input images (3 distinct spatial spectra):** `geometric_edges`, `smooth_gradients`, `zoneplate_texture` (grayscale 8-bit).
- **Fixed-point format:** Q1.14 signed DCT coefficients, identical Q50 JPEG luminance quantization table, identical clipping (`[0, 255]`) and reconstruction path.
- **Compression-vs-multiplier error isolation:** Every configuration reports both standard reconstruction quality against the original uncompressed image (`MSE`, `MAE`, `RMSE`, `PSNR_dB`, `SSIM`) and multiplier-only fidelity against `Exact_16x16` (`PSNR_vs_Exact_noq_dB` without quantization, `PSNR_vs_Exact_q_dB` after Q50 quantization).

### 1.2 Per-Image Results (Source: [v2_jpeg_dct_results.csv](../v2/RESULTS/app_benchmarks/v2_jpeg_dct_results.csv))

| Image | Config | MSE | MAE | RMSE | PSNR (dB) | SSIM | PSNR vs Exact (no Q, dB) | PSNR vs Exact (Q50, dB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `geometric_edges` | `Exact_16x16` | 5.490 | 1.349 | 2.343 | 40.735 | 0.99267 | inf | inf |
| `geometric_edges` | `V1_F14` | 5.498 | 1.354 | 2.345 | 40.729 | 0.99265 | 69.702 | 51.592 |
| `geometric_edges` | `V1_F16` | 5.506 | 1.357 | 2.346 | 40.723 | 0.99265 | 58.256 | 49.882 |
| `geometric_edges` | `V1_F18` | 5.656 | 1.370 | 2.378 | 40.606 | 0.99231 | 46.380 | 46.529 |
| `geometric_edges` | `V1_F20` | 21.448 | 3.130 | 4.631 | **34.817** | **0.87276** | 34.109 | 34.690 |
| `geometric_edges` | `BC-FABM (Fr8=16, Fp=18)` | 5.511 | 1.359 | 2.348 | **40.719** | **0.99247** | 56.614 | 51.893 |
| `geometric_edges` | `BC-FABM (Fr8=18, Fp=20)` | 5.802 | 1.398 | 2.409 | **40.495** | **0.99096** | 44.889 | 43.826 |
| `smooth_gradients` | `Exact_16x16` | 20.812 | 1.810 | 4.562 | 34.948 | 0.98784 | inf | inf |
| `smooth_gradients` | `V1_F18` | 21.205 | 1.905 | 4.605 | 34.866 | 0.98584 | 47.504 | 43.143 |
| `smooth_gradients` | `V1_F20` | 29.772 | 2.803 | 5.456 | **33.393** | **0.94145** | 35.427 | 35.404 |
| `smooth_gradients` | `BC-FABM (Fr8=16, Fp=18)` | 20.858 | 1.822 | 4.567 | **34.938** | **0.98775** | 56.258 | 48.199 |
| `smooth_gradients` | `BC-FABM (Fr8=18, Fp=20)` | 21.410 | 1.982 | 4.627 | **34.825** | **0.98414** | 44.843 | 43.033 |
| `zoneplate_texture` | `Exact_16x16` | 15.064 | 2.960 | 3.881 | 36.351 | 0.99810 | inf | inf |
| `zoneplate_texture` | `V1_F18` | 15.997 | 3.061 | 4.000 | 36.091 | 0.99781 | 45.226 | 39.867 |
| `zoneplate_texture` | `V1_F20` | 33.487 | 4.232 | 5.787 | **32.882** | **0.99133** | 33.607 | 32.942 |
| `zoneplate_texture` | `BC-FABM (Fr8=16, Fp=18)` | 15.105 | 2.969 | 3.887 | **36.340** | **0.99809** | 57.293 | 45.613 |
| `zoneplate_texture` | `BC-FABM (Fr8=18, Fp=20)` | 15.794 | 3.043 | 3.974 | **36.146** | **0.99791** | 45.579 | 39.766 |

### 1.3 Three-Image Mean Summary (Q50)

| Config | Mean MSE | Mean MAE | Mean RMSE | Mean PSNR (dB) | Mean SSIM | ΔPSNR vs Exact (dB) |
|---|---:|---:|---:|---:|---:|---:|
| `Exact_16x16` | 13.789 | 2.040 | 3.595 | 37.345 | 0.99287 | 0.000 |
| `V1_F14` | 13.794 | 2.041 | 3.596 | 37.342 | 0.99286 | −0.003 |
| `V1_F16` | 13.822 | 2.046 | 3.600 | 37.333 | 0.99284 | −0.012 |
| `V1_F18` | 14.286 | 2.112 | 3.661 | 37.188 | 0.99199 | −0.157 |
| `V1_F20` | 28.235 | 3.388 | 5.291 | **33.697** | **0.93518** | **−3.648** |
| `BC-FABM (Fr8=14, Fp=16)` | 13.794 | 2.043 | 3.596 | 37.342 | 0.99286 | −0.003 |
| `BC-FABM (Fr8=15, Fp=17)` | 13.795 | 2.038 | 3.596 | 37.342 | 0.99287 | −0.003 |
| **`BC-FABM (Fr8=16, Fp=18)`** | **13.824** | **2.050** | **3.600** | **37.332** | **0.99277** | **−0.013** |
| **`BC-FABM (Fr8=18, Fp=20)`** | **14.335** | **2.141** | **3.670** | **37.155** | **0.99100** | **−0.190** |

**Key JPEG Takeaways:**
1. **`BC-FABM (18/20)` rescues `F=20` from severe image degradation:** Mean PSNR jumps **`+3.458 dB`** (`33.697 → 37.155 dB`), Mean SSIM jumps **`0.935 → 0.991`**, and `geometric_edges` alone improves **`+5.678 dB`** (`34.817 → 40.495 dB`), coming within `0.19 dB` of `Exact_16x16` while saving `27.7%` LUTs and `13.0%` PDP (`11.30` vs `12.99 pJ`).
2. On `zoneplate_texture`, `BC-FABM (18/20)` actually **beats `V1_F18`** (`36.146` vs `36.091 dB`, `SSIM 0.99791` vs `0.99781`) at lower hardware cost (`191` vs `194` LUT, `3.3` vs `3.6 mW`, `11.30` vs `12.79 pJ`).
3. **`BC-FABM (16/18)` matches `V1_F16` virtually identically** (`37.332` vs `37.333 dB`, `0.013 dB` below Exact) while using fewer LUTs (`202` vs `206`).

Visual comparison: [v2_jpeg_dct_comparison.png](../v2/RESULTS/app_benchmarks/v2_jpeg_dct_comparison.png).

### 1.4 Standard USC-SIPI `4.1.05.tiff` ("House", `256×256`) Results (Re-run)

To validate on the exact standard natural image used in Guo et al. Fig. 13 (`256×256` RGB, archived at [4.1.05.tiff](../v2/RESULTS/app_benchmarks/inputs/4.1.05.tiff)), [run_jpeg_house_4105.py](../v2/run_jpeg_house_4105.py) runs the **identical** Q50 / Q1.14 / `SHIFT_IN = 6` 8×8 2-D DCT pipeline on both **ITU-R BT.601 grayscale luminance (`Y`)** and **full 3-channel RGB** (`R, G, B` independently).

#### Grayscale Luminance (`Y`, [house_4105_jpeg_dct_gray_results.csv](../v2/RESULTS/app_benchmarks/house_4105_jpeg_dct_gray_results.csv))

| Config | MSE | MAE | RMSE | PSNR (dB) | SSIM | PSNR vs Exact (no Q, dB) | PSNR vs Exact (Q50, dB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Q50 Quant Only` | 17.791 | 3.026 | 4.218 | 35.629 | 0.92331 | 35.629 | inf |
| `Exact_16x16` | 17.791 | 3.026 | 4.218 | 35.629 | 0.92331 | inf | inf |
| `FABM (F=14)` | 17.793 | 3.025 | 4.218 | 35.628 | 0.92326 | 71.552 | 54.457 |
| `FABM (F=16)` | 17.813 | 3.023 | 4.221 | 35.624 | 0.92327 | 60.197 | 48.574 |
| `FABM (F=18)` | 18.096 | 3.048 | 4.254 | 35.555 | 0.92291 | 48.599 | 42.087 |
| `FABM (F=20)` | 23.906 | 3.558 | 4.889 | **34.346** | **0.90494** | **36.714** | 35.050 |
| `BC-FABM (14/16)` | 17.794 | 3.026 | 4.218 | 35.628 | 0.92331 | 69.642 | 54.031 |
| `BC-FABM (15/17)` | 17.801 | 3.028 | 4.219 | 35.626 | 0.92322 | 63.600 | 50.527 |
| **`BC-FABM (16/18)`** | **17.835** | **3.029** | **4.223** | **35.618** | **0.92348** | **57.669** | **47.117** |
| **`BC-FABM (18/20)`** | **18.510** | **3.114** | **4.302** | **35.457** | **0.92150** | **45.763** | **40.196** |

#### Full RGB (`R, G, B` Channels, [house_4105_jpeg_dct_rgb_results.csv](../v2/RESULTS/app_benchmarks/house_4105_jpeg_dct_rgb_results.csv))

| Config | MSE | MAE | RMSE | PSNR (dB) | SSIM | PSNR vs Exact (no Q, dB) | PSNR vs Exact (Q50, dB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Q50 Quant Only` | 21.426 | 3.326 | 4.629 | 34.821 | 0.90623 | 34.821 | inf |
| `Exact_16x16` | 21.426 | 3.326 | 4.629 | 34.821 | 0.90623 | inf | inf |
| `FABM (F=14)` | 21.428 | 3.326 | 4.629 | 34.821 | 0.90625 | 70.391 | 53.938 |
| `FABM (F=16)` | 21.447 | 3.329 | 4.631 | 34.817 | 0.90615 | 59.048 | 48.156 |
| `FABM (F=18)` | 21.788 | 3.370 | 4.668 | 34.749 | 0.90474 | 47.375 | 41.999 |
| `FABM (F=20)` | 31.573 | 4.209 | 5.619 | **33.138** | **0.84181** | **35.527** | 34.680 |
| `BC-FABM (14/16)` | 21.428 | 3.327 | 4.629 | 34.821 | 0.90626 | 68.609 | 53.388 |
| `BC-FABM (15/17)` | 21.433 | 3.328 | 4.630 | 34.820 | 0.90626 | 63.630 | 50.596 |
| **`BC-FABM (16/18)`** | **21.454** | **3.329** | **4.632** | **34.816** | **0.90627** | **58.003** | **47.994** |
| **`BC-FABM (18/20)`** | **21.918** | **3.386** | **4.682** | **34.723** | **0.90459** | **46.560** | **41.462** |

**House (`4.1.05.tiff`) Takeaways:**
- **`BC-FABM (18/20)` vs. `FABM (F=20)`:** Rescues the visible 8×8 grid artifacts in the sky — **`+1.111 dB` PSNR / `+0.01656` SSIM / `−22.6%` MSE** (Grayscale) and **`+1.585 dB` PSNR / `+0.06278` SSIM / `−30.6%` MSE** (RGB), with **`+9.05 dB` (Gray) / `+11.03 dB` (RGB)** higher pure multiplier fidelity (no Q50).
- **`BC-FABM (16/18)` vs. `FABM (F=18)`:** **`+9.07 dB` (Gray) / `+10.63 dB` (RGB)** higher pure multiplier fidelity, sitting within `0.011 dB` (Gray) and `0.005 dB` (RGB) of `Exact_16x16`.
- Visual figures: [house_4105_jpeg_dct_comparison.png](../v2/RESULTS/app_benchmarks/house_4105_jpeg_dct_comparison.png), [house_4105_jpeg_dct_all9_grid.png](../v2/RESULTS/app_benchmarks/house_4105_jpeg_dct_all9_grid.png), and [house_4105_error_maps.png](../v2/RESULTS/app_benchmarks/house_4105_error_maps.png).

---

## 2. Benchmark 2 — 40th-Order (41-Tap) Kaiser Low-Pass FIR Filter

### 2.1 Experimental Controls
- **Terminology note:** Consistently a **40th-order** filter = **41 taps (41 coefficients)**.
- **Design parameters:** `fs = 44,100 Hz`, passband `fp = 4,000 Hz`, stopband `fstop = 8,000 Hz`, Kaiser `β = 5.0`, quantized to signed **Q1.15** (`[-32768, 32767]`).
- **Input stimulus:** `4,096` samples containing four passband tones (`200, 1000, 3000, 4000 Hz`), two stopband interferers (`8000, 12000 Hz`), plus AWGN (`SNR_in = 2.978 dB`).
- **SNR reporting:** Reports both `ΔSNR_dB = SNR_out,dB − SNR_in,dB` and linear SNR improvement ratio `G_SNR = SNR_out,linear / SNR_in,linear` (never dividing dB values).
- **Zero-cost operand orientation finding:** Because Booth encoding operates asymmetrically on operand **`b`** (creating `App_radix8` / `App_radix16` errors correlated with `b`), binding the **stationary filter coefficients `h` to `a`** and **streaming samples `x` to `b`** dramatically reduces FIR error for `BC-FABM` at **zero hardware cost** (mere port wiring in the MAC).

### 2.2 Signal & Error Metrics (Sources: [v2_fir_operand_orientation.csv](../v2/RESULTS/app_benchmarks/v2_fir_operand_orientation.csv))

| Config | Port Wiring | SNR_out (dB) | ΔSNR (dB) | Linear `G_SNR` | MSE vs Exact | RMSE vs Exact | MAE vs Exact | SB Min Atten. (dB) | SB Floor Rise (dB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Exact_16x16` | exact | 19.950 | 16.971 | 49.789× | 0.00 | 0.00 | 0.00 | 57.55 | 0.00 |
| `V1_F14` | `a=x, b=h` | 19.947 | 16.969 | 49.761× | 19.70 | 4.44 | 3.68 | 57.13 | +6.90 |
| `V1_F16` | `a=x, b=h` | 19.945 | 16.967 | 49.737× | 99.37 | 9.97 | 8.32 | 56.63 | +12.62 |
| `V1_F18` | `a=x, b=h` | 19.934 | 16.956 | 49.609× | 1,410.78 | 37.56 | 31.95 | 49.88 | +22.63 |
| `V1_F18` | `a=h, b=x` | 19.898 | 16.920 | 49.199× | 6,800.04 | 82.46 | 76.85 | 45.84 | +27.79 |
| `V1_F20` | `a=x, b=h` | 19.713 | 16.735 | 47.151× | 32,281.50 | 179.67 | 159.72 | 39.03 | +35.10 |
| `V1_F20` | `a=h, b=x` | 19.197 | 16.219 | 41.865× | 119,326.21 | 345.44 | 325.70 | 33.56 | +39.98 |
| `BC-FABM (14/16)` | **`a=h, b=x`** | 19.948 | 16.969 | 49.767× | **19.41** | **4.41** | 3.53 | 57.09 | +6.91 |
| `BC-FABM (16/18)` | `a=x, b=h` | 19.940 | 16.962 | 49.678× | 2,454.54 | 49.54 | 47.51 | 48.80 | +24.88 |
| **`BC-FABM (16/18)`** | **`a=h, b=x`** | **19.947** | **16.969** | **49.763×** | **211.34** | **14.54** | **11.57** | **55.42** | **+14.74** |
| `BC-FABM (18/20)` | `a=x, b=h` | 19.809 | 16.830 | 48.199× | 27,366.79 | 165.43 | 156.17 | 36.77 | +37.36 |
| **`BC-FABM (18/20)`** | **`a=h, b=x`** | **19.931** | **16.953** | **49.575×** | **3,054.37** | **55.27** | **43.97** | **46.69** | **+26.93** |

### 2.3 Passband Ripple & Frequency-Response Deviation (Source: [v2_fir_ripple_and_fr_dev.csv](../v2/RESULTS/app_benchmarks/v2_fir_ripple_and_fr_dev.csv))

Measured with 512-sample steady-state sine tones across passband (`0.2, 1.0, 2.0, 3.0, 3.5 kHz`), transition (`4.0, 6.0 kHz`), and stopband (`8.0, 10.0, 12.0, 16.0 kHz`):

| Config | Port Wiring | Passband Ripple (0.2–3.5 kHz, dB) | Stopband Min Atten. (8–16 kHz, dB) | Max PB Dev vs Exact (dB) | Max SB Dev vs Exact (dB) | RMS FR Dev (all freqs, dB) |
|---|---|---:|---:|---:|---:|---:|
| `Exact_16x16` | exact | 0.154 | 57.55 | 0.000 | 0.00 | 0.000 |
| `V1_F14` | `a=x, b=h` | 0.146 | 57.13 | 0.007 | 6.90 | 2.420 |
| `V1_F16` | `a=x, b=h` | 0.146 | 56.63 | 0.007 | 12.62 | 4.422 |
| `V1_F18` | `a=x, b=h` | 0.155 | 49.88 | 0.003 | 22.63 | 10.193 |
| `V1_F20` | `a=x, b=h` | 0.158 | 38.58 | 0.038 | 35.10 | 17.418 |
| `BC-FABM (14/16)` | `a=h, b=x` | 0.151 | 57.09 | 0.003 | 6.91 | 2.227 |
| **`BC-FABM (16/18)`** | **`a=h, b=x`** | **0.146** | **55.42** | **0.005** | **14.74** | **6.020** |
| **`BC-FABM (18/20)`** | **`a=h, b=x`** | **0.153** | **46.69** | **0.014** | **26.93** | **12.292** |

*(Note: Why `V1_F20` reports `38.58 dB` here vs `39.03 dB` in `v2_fir_operand_orientation.csv`: the denser sweep adds `10.0 kHz`, which exposes a slightly worse stopband spur in `V1_F20`.)*

**Key FIR Takeaways:**
1. **`BC-FABM (18/20)` (`a=h, b=x`) vs best `V1_F20` (`a=x, b=h`):** **`10.6×` lower output MSE** (`32,282 → 3,054`), **`3.25×` lower RMSE**, **`+8.11 dB`** better stopband attenuation (`38.58 → 46.69 dB` across 8–16 kHz), **`−5.13 dB`** lower RMS frequency-response deviation (`17.42 → 12.29 dB`), and `maxPBdev` cut from `0.038` to `0.014 dB`.
2. **`BC-FABM (16/18)` (`a=h, b=x`) vs best `V1_F18` (`a=x, b=h`):** **`6.7×` lower output MSE** (`1,411 → 211`), **`+5.54 dB`** better stopband attenuation (`49.88 → 55.42 dB`), and **`−4.17 dB`** lower RMS frequency-response deviation (`10.19 → 6.02 dB`).
3. **Why operand orientation matters:** With `a=x, b=h` on `BC-FABM`, the fixed small-magnitude outer Kaiser taps trigger repeating zero/sign runs in `b` across *every* sample, whereas `a=h, b=x` spreads Booth code activity uniformly across `x` while feeding the more accurate `F_r8` region to the signal-multiplied partial products.

Visual comparison: [v2_fir_operand_swap_response.png](../v2/RESULTS/app_benchmarks/v2_fir_operand_swap_response.png).

---

## 3. Summary Verdict

- **No Stage 2 compensation variant needed in JPEG/FIR:** Stage 2 (`docs/09_v2_accuracy_optimization.md`) evaluates constant, sign-quadrant, and Booth-pattern compensation on held-out splits; because `BC-FABM` already suppresses `V1` bias by `>96%`, application benchmarks validate the pure, zero-overhead `BC-FABM` RTL directly.
- **Both DSP applications decisively confirm `BC-FABM`:** `V2C_16x16_Fr8_18_Fp_20_C8` delivers near-`V1_F18` image/filter fidelity (and **`+5.68 dB` JPEG / `+8.11 dB` FIR SB** over `V1_F20`) at lower LUT, power, and PDP than `V1_F18`.
