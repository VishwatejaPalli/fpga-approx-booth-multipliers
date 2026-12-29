#!/usr/bin/env python3
"""Phase 2 Application-Level Benchmarking (V1 Baseline):
1) JPEG 8x8 2-D DCT across 3 deterministic grayscale test images (isolating quantization vs multiplier error)
2) 40th-order (41-coefficient / 41-tap) low-pass FIR filter with corrected SNR metrics
Uses the bit-accurate 0-mismatch model_abm16() verified against Vivado XSim.
"""
from pathlib import Path
import csv
import math
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_v1_errors import model_abm16

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'v1_baseline' / 'RESULTS' / 'app_benchmarks'
OUT.mkdir(parents=True, exist_ok=True)

# Standard JPEG luminance quantization matrix (Q=50)
JPEG_Q50 = np.array([
    [16, 11, 10, 16, 24, 40, 51, 61],
    [12, 12, 14, 19, 26, 58, 60, 55],
    [14, 13, 16, 24, 40, 57, 69, 56],
    [14, 17, 22, 29, 51, 87, 80, 62],
    [18, 22, 37, 56, 68, 109, 103, 77],
    [24, 35, 55, 64, 81, 104, 113, 92],
    [49, 64, 78, 87, 103, 121, 120, 101],
    [72, 92, 95, 98, 112, 100, 103, 99],
], dtype=np.float64)


def make_dct_matrix(N=8):
    C = np.zeros((N, N), dtype=np.float64)
    for i in range(N):
        alpha = math.sqrt(1.0 / N) if i == 0 else math.sqrt(2.0 / N)
        for j in range(N):
            C[i, j] = alpha * math.cos((2 * j + 1) * i * math.pi / (2.0 * N))
    return C


def make_test_images(size=128):
    """Create 3 distinct deterministic grayscale test images (0..255)."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float64)
    # 1. Architectural-like edges & blocks (similar to paper house scene)
    img_blocks = np.full((size, size), 185.0)
    img_blocks[20:105, 18:95] = 110.0
    img_blocks[38:65, 32:54] = 45.0
    img_blocks[38:65, 64:84] = 225.0
    img_blocks[74:105, 48:66] = 65.0
    img_blocks += 0.35 * (x - size / 2)
    img_blocks = np.clip(img_blocks, 0, 255)

    # 2. Smooth gradient + circles (tests small-magnitude / smooth regions)
    r1 = np.sqrt((x - 42)**2 + (y - 48)**2)
    r2 = np.sqrt((x - 90)**2 + (y - 84)**2)
    img_smooth = 128.0 + 70.0 * np.sin(2 * math.pi * x / size) * np.cos(2 * math.pi * y / size)
    img_smooth[r1 < 22] = 230.0
    img_smooth[r2 < 18] = 30.0
    img_smooth = np.clip(img_smooth, 0, 255)

    # 3. High-frequency zoneplate / texture
    rr = ((x - size / 2)**2 + (y - size / 2)**2) / (size * 1.4)
    img_tex = 127.5 + 115.0 * np.cos(rr)
    img_tex = np.clip(img_tex, 0, 255)

    return [
        ('geometric_edges', img_blocks),
        ('smooth_gradients', img_smooth),
        ('zoneplate_texture', img_tex),
    ]


def mult_16_wrapper(a_s, b_s, F):
    """Signed 16x16 multiply -> signed 32-bit result (exact if F is None)."""
    a_i = np.clip(np.rint(a_s), -32768, 32767).astype(np.int64)
    b_i = np.clip(np.rint(b_s), -32768, 32767).astype(np.int64)
    if F is None:
        return a_i * b_i
    shape = a_i.shape
    a_u = (a_i.ravel() & 0xFFFF)
    b_u = (b_i.ravel() & 0xFFFF)
    return model_abm16(a_u, b_u, F).reshape(shape)


def dct_2d_fixed(block_centered, C_q14, F):
    """8x8 2-D DCT using fixed-point 16-bit Q1.14 coefficients & signed 16x16 multiplier.
    Input block_centered is in [-128, 127], scaled by 2^6 so operands fill 14 bits cleanly (typical 16-bit DSP scaling).
    """
    SHIFT_IN = 6
    x_q = np.clip(np.rint(block_centered * (1 << SHIFT_IN)), -32768, 32767)
    # Stage 1: T = C * x  (shape 8x8)
    # Broadcast (8,8,8): C[i,k] * x[k,j]
    p1 = mult_16_wrapper(
        np.broadcast_to(C_q14[:, :, None], (8, 8, 8)),
        np.broadcast_to(x_q[None, :, :], (8, 8, 8)),
        F,
    )
    T = np.sum(p1, axis=1) / float(1 << 14)
    T_q = np.clip(np.rint(T), -32768, 32767)
    # Stage 2: Y = T * C^T
    CT = C_q14.T
    p2 = mult_16_wrapper(
        np.broadcast_to(T_q[:, :, None], (8, 8, 8)),
        np.broadcast_to(CT[None, :, :], (8, 8, 8)),
        F,
    )
    Y = np.sum(p2, axis=1) / float(1 << (14 + SHIFT_IN))
    return Y


def idct_2d_float(Y, C):
    return C.T @ Y @ C


def ssim_simple(img1, img2):
    """Block-based SSIM (8x8 uniform window, L=255, C1=(0.01*L)^2, C2=(0.03*L)^2)."""
    C1 = (0.01 * 255.0) ** 2
    C2 = (0.03 * 255.0) ** 2
    h, w = img1.shape
    vals = []
    for r in range(0, h, 8):
        for c in range(0, w, 8):
            x = img1[r:r+8, c:c+8]
            y = img2[r:r+8, c:c+8]
            mx, my = np.mean(x), np.mean(y)
            vx, vy = np.var(x), np.var(y)
            cxy = np.mean((x - mx) * (y - my))
            num = (2 * mx * my + C1) * (2 * cxy + C2)
            den = (mx**2 + my**2 + C1) * (vx + vy + C2)
            vals.append(num / den)
    return float(np.mean(vals))


def img_metrics(ref, rec):
    diff = rec - ref
    mse = float(np.mean(diff ** 2))
    mae = float(np.mean(np.abs(diff)))
    rmse = math.sqrt(mse)
    psnr = float('inf') if mse == 0 else 10.0 * math.log10((255.0 ** 2) / mse)
    ssim = ssim_simple(ref, rec)
    return {'MSE': round(mse, 4), 'MAE': round(mae, 4), 'RMSE': round(rmse, 4), 'PSNR_dB': round(psnr, 3), 'SSIM': round(ssim, 5)}


def run_jpeg_benchmark():
    C = make_dct_matrix(8)
    C_q14 = np.clip(np.rint(C * (1 << 14)), -32768, 32767)
    images = make_test_images(128)
    configs = [('Exact_16x16', None), ('ABM_16x16_F14', 14), ('ABM_16x16_F16', 16), ('ABM_16x16_F18', 18), ('ABM_16x16_F20', 20)]

    rows = []
    fig, axes = plt.subplots(len(images), len(configs) + 1, figsize=(15, 7.5))

    for im_idx, (im_name, img) in enumerate(images):
        h, w = img.shape
        # Exact reference without quantization (measures fixed-point rounding alone)
        rec_exact_noq = np.zeros_like(img)
        rec_exact_q = np.zeros_like(img)
        for r in range(0, h, 8):
            for c in range(0, w, 8):
                blk = img[r:r+8, c:c+8] - 128.0
                Y_ex = dct_2d_fixed(blk, C_q14, None)
                rec_exact_noq[r:r+8, c:c+8] = np.clip(idct_2d_float(Y_ex, C) + 128.0, 0, 255)
                Yq = np.rint(Y_ex / JPEG_Q50) * JPEG_Q50
                rec_exact_q[r:r+8, c:c+8] = np.clip(idct_2d_float(Yq, C) + 128.0, 0, 255)

        axes[im_idx, 0].imshow(img, cmap='gray', vmin=0, vmax=255)
        axes[im_idx, 0].set_title(f'{im_name}\nOriginal', fontsize=8)
        axes[im_idx, 0].axis('off')

        # Baseline quantization loss row
        mq = img_metrics(rec_exact_noq, rec_exact_q)
        rows.append({'image': im_name, 'config': 'Quant_Loss_Only(Exact_q_vs_noq)', **mq,
                     'PSNR_vs_Exact_noq_dB': mq['PSNR_dB'], 'PSNR_vs_Exact_q_dB': float('inf')})

        for c_idx, (cname, F) in enumerate(configs):
            rec_noq = np.zeros_like(img)
            rec_q = np.zeros_like(img)
            for r in range(0, h, 8):
                for c in range(0, w, 8):
                    blk = img[r:r+8, c:c+8] - 128.0
                    Y = dct_2d_fixed(blk, C_q14, F)
                    rec_noq[r:r+8, c:c+8] = np.clip(idct_2d_float(Y, C) + 128.0, 0, 255)
                    Yq = np.rint(Y / JPEG_Q50) * JPEG_Q50
                    rec_q[r:r+8, c:c+8] = np.clip(idct_2d_float(Yq, C) + 128.0, 0, 255)

            m_orig_q = img_metrics(img, rec_q)
            m_noq_mult = img_metrics(rec_exact_noq, rec_noq)  # pure multiplier error (no quant!)
            m_q_mult = img_metrics(rec_exact_q, rec_q)        # incremental error after quant
            rows.append({
                'image': im_name, 'config': cname,
                **m_orig_q,
                'PSNR_vs_Exact_noq_dB': m_noq_mult['PSNR_dB'],
                'PSNR_vs_Exact_q_dB': m_q_mult['PSNR_dB'],
            })
            axes[im_idx, c_idx + 1].imshow(rec_q, cmap='gray', vmin=0, vmax=255)
            axes[im_idx, c_idx + 1].set_title(f"{cname.replace('ABM_16x16_','')}\nPSNR={m_orig_q['PSNR_dB']:.2f}dB", fontsize=8)
            axes[im_idx, c_idx + 1].axis('off')

    plt.tight_layout()
    plt.savefig(OUT / 'jpeg_dct_reconstructions.png', dpi=150)
    plt.close()

    with (OUT / 'jpeg_dct_results.csv').open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

    print('=== JPEG 8x8 2-D DCT (Q50, 3 images, Q1.14 coeffs) ===')
    for r in rows:
        print(f"  {r['image']:18s} {r['config']:32s} PSNR_orig={r['PSNR_dB']:7} dB  SSIM={r['SSIM']:.5f}  mult_only_PSNR={r['PSNR_vs_Exact_noq_dB']}")


def design_kaiser_lpf_40th_order(fs=44100.0, fp=4000.0, fstop=8000.0, num_taps=41, beta=5.0):
    """40th-order (41-coefficient / 41-tap) low-pass FIR filter using Kaiser window."""
    fc = 0.5 * (fp + fstop) / fs  # normalized cutoff (cycles/sample)
    M = num_taps - 1
    n = np.arange(num_taps) - M / 2.0
    h_ideal = 2.0 * fc * np.sinc(2.0 * fc * n)
    w = np.kaiser(num_taps, beta)
    h = h_ideal * w
    h /= np.sum(h)  # unity DC gain
    return h


def measure_freq_response(h, fs=44100.0, fp=4000.0, fstop=8000.0, nfft=4096):
    H = np.fft.rfft(h, nfft)
    freqs = np.fft.rfftfreq(nfft, 1.0 / fs)
    mag_db = 20.0 * np.log10(np.maximum(np.abs(H), 1e-12))
    pb = freqs <= fp
    sb = freqs >= fstop
    pb_ripple = float(np.max(mag_db[pb]) - np.min(mag_db[pb]))
    sb_atten = float(-np.max(mag_db[sb]))
    return freqs, mag_db, pb_ripple, sb_atten


def run_fir_benchmark():
    fs = 44100.0
    fp, fstop = 4000.0, 8000.0
    N_ORDER = 40
    NUM_TAPS = N_ORDER + 1  # 40th-order FIR = 41 coefficients (41 taps)
    h_f = design_kaiser_lpf_40th_order(fs, fp, fstop, NUM_TAPS, beta=5.0)
    # 16-bit signed fixed-point Q1.15 quantization for filter coefficients
    h_q15 = np.clip(np.rint(h_f * 32767.0), -32768, 32767)
    _, h_q_db, pb_rip, sb_att = measure_freq_response(h_q15 / 32767.0, fs, fp, fstop)

    # Multi-tone signal matching paper Eq. (30) + AWGN targeting SNR_in ≈ 2.96 dB
    rng = np.random.default_rng(20261222)
    N_SAMP = 4096
    n = np.arange(N_SAMP)
    t = n / fs
    sig_in = (
        np.sin(2 * np.pi * 200 * t)
        + np.sin(2 * np.pi * 1000 * t)
        + np.sin(2 * np.pi * 3000 * t)
        + 0.7 * np.sin(2 * np.pi * 4000 * t)
    )
    noise_tones = 0.9 * np.sin(2 * np.pi * 8000 * t) + 0.9 * np.sin(2 * np.pi * 12000 * t)
    # Add AWGN so SNR_in = 2.96 dB
    p_sig = np.mean(sig_in ** 2)
    target_noise_pwr = p_sig / (10.0 ** (2.96 / 10.0))
    awgn_pwr = max(target_noise_pwr - np.mean(noise_tones ** 2), 1e-6)
    noise_in = noise_tones + rng.normal(0.0, math.sqrt(awgn_pwr), N_SAMP)
    x_in = sig_in + noise_in

    # Scale x_in and sig_in identically into 16-bit signed integers (80% full scale)
    scale_x = 0.8 * 32767.0 / np.max(np.abs(x_in))
    x_q = np.clip(np.rint(x_in * scale_x), -32768, 32767)
    sig_q = np.clip(np.rint(sig_in * scale_x), -32768, 32767)
    noise_q = x_q - sig_q
    snr_in_lin = float(np.mean(sig_q ** 2) / np.mean(noise_q ** 2))
    snr_in_db = 10.0 * math.log10(snr_in_lin)

    # Ideal filtered signal (exact fixed-point reference output for clean passband signal)
    def run_conv(sig_arr, F):
        # Vectorized sliding window convolution using signed 16x16 multiplier
        # Shape: (N_OUT, NUM_TAPS)
        wins = np.lib.stride_tricks.sliding_window_view(sig_arr, NUM_TAPS)[:, ::-1]
        prods = mult_16_wrapper(wins, np.broadcast_to(h_q15[None, :], wins.shape), F)
        return np.sum(prods, axis=1) / 32767.0

    y_clean_exact = run_conv(sig_q, None)
    y_exact = run_conv(x_q, None)

    configs = [('Exact_16x16', None), ('ABM_16x16_F14', 14), ('ABM_16x16_F16', 16), ('ABM_16x16_F18', 18), ('ABM_16x16_F20', 20)]
    rows = []
    # Also measure frequency-response deviation using single-tone impulse/sine sweep
    test_freqs = np.array([200, 1000, 2500, 4000, 6000, 8000, 12000, 16000], dtype=np.float64)
    freq_dev_by_cfg = {}

    for cname, F in configs:
        y_out = run_conv(x_q, F)
        # Output noise relative to ideal exact clean filtered output
        out_noise = y_out - y_clean_exact
        snr_out_lin = float(np.mean(y_clean_exact ** 2) / max(np.mean(out_noise ** 2), 1e-12))
        snr_out_db = 10.0 * math.log10(snr_out_lin)
        delta_snr_db = snr_out_db - snr_in_db
        g_snr_lin = snr_out_lin / snr_in_lin
        mse_vs_exact = float(np.mean((y_out - y_exact) ** 2))
        mae_vs_exact = float(np.mean(np.abs(y_out - y_exact)))

        # Frequency-response gain error at representative tones (amplitude 0.6*32767)
        gains_db = []
        gains_ex_db = []
        for f0 in test_freqs:
            tn = np.arange(512) / fs
            tone = np.rint(0.6 * 32767.0 * np.sin(2 * np.pi * f0 * tn))
            yo = run_conv(tone, F)
            ye = run_conv(tone, None)
            gains_db.append(20.0 * math.log10(max(np.sqrt(np.mean(yo**2)) / np.sqrt(np.mean(tone[NUM_TAPS:]**2)), 1e-9)))
            gains_ex_db.append(20.0 * math.log10(max(np.sqrt(np.mean(ye**2)) / np.sqrt(np.mean(tone[NUM_TAPS:]**2)), 1e-9)))
        max_fr_dev_db = float(np.max(np.abs(np.array(gains_db) - np.array(gains_ex_db))))
        freq_dev_by_cfg[cname] = gains_db

        rows.append({
            'config': cname,
            'filter_spec': '40th-order (41 taps), Kaiser beta=5.0, Q1.15',
            'passband_ripple_dB_coeff': round(pb_rip, 4),
            'stopband_atten_dB_coeff': round(sb_att, 2),
            'SNR_in_dB': round(snr_in_db, 3),
            'SNR_out_dB': round(snr_out_db, 3),
            'Delta_SNR_dB': round(delta_snr_db, 3),
            'G_SNR_linear': round(g_snr_lin, 3),
            'output_MSE_vs_exact': round(mse_vs_exact, 4),
            'output_MAE_vs_exact': round(mae_vs_exact, 4),
            'max_freq_resp_dev_dB': round(max_fr_dev_db, 4),
        })

    with (OUT / 'fir_40th_order_results.csv').open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

    # Plot FIR frequency response deviation
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    for cname, gains in freq_dev_by_cfg.items():
        ax.plot(test_freqs / 1000.0, gains, marker='o', label=cname)
    ax.axvline(4.0, color='gray', linestyle='--', linewidth=0.8, label='fp = 4 kHz')
    ax.axvline(8.0, color='black', linestyle=':', linewidth=0.8, label='fstop = 8 kHz')
    ax.set_xlabel('Frequency (kHz)')
    ax.set_ylabel('Magnitude Response (dB)')
    ax.set_title('40th-Order (41-Tap) FIR Filter: Tone-Sweep Response (Q1.15)')
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(OUT / 'fir_freq_response_comparison.png', dpi=160)
    plt.close()

    print('\n=== 40th-ORDER (41-TAP) LOW-PASS FIR FILTER ===')
    for r in rows:
        print(f"  {r['config']:14s} SNR_in={r['SNR_in_dB']:.2f}dB  SNR_out={r['SNR_out_dB']:.2f}dB  dSNR={r['Delta_SNR_dB']:+.2f}dB  G_SNR={r['G_SNR_linear']:.2f}x  MSE={r['output_MSE_vs_exact']:.1f}  FR_dev={r['max_freq_resp_dev_dB']:.3f}dB")


if __name__ == '__main__':
    run_jpeg_benchmark()
    run_fir_benchmark()
    print(f'\nSaved Phase 2 application benchmarks to {OUT}')
