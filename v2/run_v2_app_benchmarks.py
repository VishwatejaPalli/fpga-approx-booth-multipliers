#!/usr/bin/env python3
"""Phase 4 Application-Level Benchmarking: Exact vs V1 ABM_16x16 vs V2 Decoupled (F_r8, F_s1, F_s2).
Identical 3 JPEG test images (Q50, Q1.14) and 40th-order (41-tap) Kaiser low-pass FIR filter (Q1.15)
as v1_baseline/SCRIPTS/run_app_benchmarks.py, plus explicit stopband attenuation measurement.
"""
from pathlib import Path
import csv
import math
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
from analyze_v1_errors import signed_arr, bit, lut6_vec, carry4_vec
import run_app_benchmarks as app_v1

OUT = ROOT / 'v2' / 'RESULTS' / 'app_benchmarks'
OUT.mkdir(parents=True, exist_ok=True)

INIT_APP = 0x0E4C2A6816543270
INIT_X = 0x0180018006600660
INIT_ACC0 = 0x001E601818067800
INIT_ACC1 = 0xDFCFDDCCFEFCEECC
INIT_S0 = 0xF18FF18F0E700E70
INIT_S1 = 0xFF0180FFFF0180FF
INIT_PROP_STAR = 0x1FF8F81FF81F1FF8
INIT_PROP_EX = 0x17E8E817E81717E8
INIT_GEN_EX = 0xE80000E800E8E800
INIT_TYPEB_LO = 0x7887877880080880
INIT_TYPEB_HI = 0xE81717E800E8E800


def sbit(v, k):
    return np.where(k >= 0, (v >> k) & 1, 0)


def model_abm16_decoupled(a_u, b_u, fr8, fs1, fs2):
    N = len(a_u)
    z = np.zeros(N, dtype=np.int64)
    o = np.ones(N, dtype=np.int64)
    a_s = signed_arr(a_u, 16)
    tri_a_val = 3 * a_s
    mult_a_s = a_s << 2

    PP0 = [lut6_vec(INIT_APP, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), z, z, z)]
    for i in range(1, 18):
        PP0.append(lut6_vec(INIT_APP, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), sbit(mult_a_s, i + 1), sbit(mult_a_s, i), sbit(tri_a_val, i - 1)))
    s0_o6 = lut6_vec(INIT_S0, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), bit(a_u, 15), o, o)
    s0_o5 = lut6_vec(INIT_S0, bit(b_u, 1), bit(b_u, 2), bit(b_u, 3), bit(a_u, 15), o, z)
    PP0.extend([s0_o5, s0_o5, s0_o5, s0_o6])

    def build_r8(idx_set, lo_b, off):
        x4 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, o)
        x3 = lut6_vec(INIT_X, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), o, z)
        PP = []
        for i in range(17):
            use_exact = not ((i < fr8 - off) and (fr8 > off))
            if use_exact:
                s1 = lut6_vec(INIT_ACC0, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1))
                PP.append(lut6_vec(INIT_ACC1, sbit(tri_a_val, i), s1, sbit(mult_a_s, i), x3, x4, bit(b_u, lo_b + 2)))
            else:
                PP.append(lut6_vec(INIT_APP, bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), sbit(mult_a_s, i + 2), sbit(mult_a_s, i + 1), sbit(tri_a_val, i)))
        s17 = lut6_vec(INIT_S1, bit(b_u, lo_b - 1), bit(b_u, lo_b), bit(b_u, lo_b + 1), bit(b_u, lo_b + 2), bit(a_u, 15), o)
        PP.append(s17)
        PP.extend([o, o] if idx_set < 4 else [o])
        return PP

    PP1 = build_r8(1, 4, 4)
    PP2 = build_r8(2, 7, 7)
    PP3 = build_r8(3, 10, 10)
    PP4 = build_r8(4, 13, 13)

    prop0, gen0 = {}, {}
    for i in range(4, 8):
        if i >= fs1:
            i0 = z if i == 4 else PP1[i - 5]; i1 = z if i == 4 else PP0[i - 1]; i2 = PP2[0] if i == 7 else z
            prop0[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP1[i - 4], PP0[i], o)
            gen0[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP1[i - 4], PP0[i], z)
        else:
            i1 = z if i == 4 else PP1[i - 5]; i2 = z if i == 4 else PP0[i - 1]; i3 = PP2[0] if i == 7 else z
            prop0[i] = lut6_vec(INIT_PROP_STAR, z, i1, i2, i3, PP1[i - 4], PP0[i])
            gen0[i] = z if i == 4 else PP0[i - 1]
    for i in range(8, 22):
        if i >= fs1:
            prop0[i] = lut6_vec(INIT_PROP_EX, PP2[i - 8], PP1[i - 5], PP0[i - 1], PP2[i - 7], PP1[i - 4], PP0[i])
            gen0[i] = lut6_vec(INIT_GEN_EX, PP2[i - 8], PP1[i - 5], PP0[i - 1], PP2[i - 7], PP1[i - 4], PP0[i])
        else:
            prop0[i] = lut6_vec(INIT_PROP_STAR, PP2[i - 8], PP1[i - 5], PP0[i - 1], PP2[i - 7], PP1[i - 4], PP0[i])
            gen0[i] = PP0[i - 1]
    prop0[22] = lut6_vec(INIT_TYPEB_HI, PP2[14], PP1[17], PP0[21], PP2[15], o, o)
    gen0[22] = lut6_vec(INIT_TYPEB_HI, PP2[14], PP1[17], PP0[21], PP2[15], o, z)
    prop0[23] = lut6_vec(INIT_TYPEB_HI, PP2[15], o, z, PP2[16], o, o)
    gen0[23] = lut6_vec(INIT_TYPEB_HI, PP2[15], o, z, PP2[16], o, z)
    prop0[24] = lut6_vec(INIT_TYPEB_HI, PP2[16], o, z, PP2[17], z, o)
    gen0[24] = lut6_vec(INIT_TYPEB_HI, PP2[16], o, z, PP2[17], z, z)
    prop0[25] = o; gen0[25] = z; prop0[26] = o; gen0[26] = z

    S = {}
    c = z
    for base in range(4, 28, 4):
        c, outs = carry4_vec(gen0[base], gen0[base+1], gen0[base+2], gen0[base+3] if base+3 <= 26 else z,
                             prop0[base], prop0[base+1], prop0[base+2], prop0[base+3] if base+3 <= 26 else z, c)
        for k in range(4): S[base + k] = outs[k]

    prop1, gen1 = {}, {}
    for i in range(10, 14):
        if i >= fs2:
            i0 = z if i == 10 else PP3[i - 11]; i1 = z if i == 10 else S[i - 1]; i2 = PP4[0] if i == 13 else z
            prop1[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP3[i - 10], S[i], o)
            gen1[i] = lut6_vec(INIT_TYPEB_LO, i0, i1, i2, PP3[i - 10], S[i], z)
        else:
            i1 = z if i == 10 else PP3[i - 11]; i2 = z if i == 10 else S[i - 1]; i3 = PP4[0] if i == 13 else z
            prop1[i] = lut6_vec(INIT_PROP_STAR, z, i1, i2, i3, PP3[i - 10], S[i])
            gen1[i] = z if i == 10 else S[i - 1]
    for i in range(14, 28):
        if i >= fs2:
            prop1[i] = lut6_vec(INIT_PROP_EX, PP4[i - 14], PP3[i - 11], S[i - 1], PP4[i - 13], PP3[i - 10], S[i])
            gen1[i] = lut6_vec(INIT_GEN_EX, PP4[i - 14], PP3[i - 11], S[i - 1], PP4[i - 13], PP3[i - 10], S[i])
        else:
            prop1[i] = lut6_vec(INIT_PROP_STAR, PP4[i - 14], PP3[i - 11], S[i - 1], PP4[i - 13], PP3[i - 10], S[i])
            gen1[i] = S[i - 1]
    prop1[28] = lut6_vec(INIT_TYPEB_HI, PP4[14], PP3[17], S[27], PP4[15], PP3[18], o)
    gen1[28] = lut6_vec(INIT_TYPEB_HI, PP4[14], PP3[17], S[27], PP4[15], PP3[18], z)
    prop1[29] = lut6_vec(INIT_TYPEB_HI, PP4[15], PP3[18], z, PP4[16], PP3[19], o)
    gen1[29] = lut6_vec(INIT_TYPEB_HI, PP4[15], PP3[18], z, PP4[16], PP3[19], z)
    prop1[30] = lut6_vec(INIT_TYPEB_HI, PP4[16], PP3[19], z, PP4[17], z, o)
    gen1[30] = lut6_vec(INIT_TYPEB_HI, PP4[16], PP3[19], z, PP4[17], z, z)
    prop1[31] = o; gen1[31] = z

    P = {}
    for k in range(4): P[k] = PP0[k]
    for k in range(4, 10): P[k] = S[k]
    c = z
    for base in range(10, 34, 4):
        c, outs = carry4_vec(gen1[base], gen1[base+1], gen1[base+2] if base+2 <= 31 else z, gen1[base+3] if base+3 <= 31 else z,
                             prop1[base], prop1[base+1], prop1[base+2] if base+2 <= 31 else z, prop1[base+3] if base+3 <= 31 else z, c)
        for k in range(4):
            if base + k < 32: P[base + k] = outs[k]
    p_u = np.zeros(N, dtype=np.int64)
    for k in range(32): p_u += (P[k] << k)
    return signed_arr(p_u, 32)


def mult_wrap(a_s, b_s, spec):
    a_i = np.clip(np.rint(a_s), -32768, 32767).astype(np.int64)
    b_i = np.clip(np.rint(b_s), -32768, 32767).astype(np.int64)
    if spec is None:
        return a_i * b_i
    shape = a_i.shape
    return model_abm16_decoupled(a_i.ravel() & 0xFFFF, b_i.ravel() & 0xFFFF, *spec).reshape(shape)


CONFIGS = [
    ('Exact_16x16', None),
    ('V1_F14', (14, 14, 14)),
    ('V1_F16', (16, 16, 16)),
    ('V1_F18', (18, 18, 18)),
    ('V1_F20', (20, 20, 20)),
    ('V2_Fr8=14_Fp=16', (14, 16, 16)),
    ('V2_Fr8=15_Fp=17', (15, 17, 17)),
    ('V2_Fr8=16_Fp=18', (16, 18, 18)),
    ('V2_Fr8=18_Fp=20', (18, 20, 20)),
]


def dct_fixed(blk, C_q14, spec):
    SHIFT_IN = 6
    x_q = np.clip(np.rint(blk * (1 << SHIFT_IN)), -32768, 32767)
    p1 = mult_wrap(np.broadcast_to(C_q14[:, :, None], (8, 8, 8)), np.broadcast_to(x_q[None, :, :], (8, 8, 8)), spec)
    T_q = np.clip(np.rint(np.sum(p1, axis=1) / float(1 << 14)), -32768, 32767)
    CT = C_q14.T
    p2 = mult_wrap(np.broadcast_to(T_q[:, :, None], (8, 8, 8)), np.broadcast_to(CT[None, :, :], (8, 8, 8)), spec)
    return np.sum(p2, axis=1) / float(1 << (14 + SHIFT_IN))


def main():
    C = app_v1.make_dct_matrix(8)
    C_q14 = np.clip(np.rint(C * (1 << 14)), -32768, 32767)
    images = app_v1.make_test_images(128)
    jrows = []
    # Figure highlighting V1_F18 vs V2_Fr8=16_Fp=18 and V1_F20 vs V2_Fr8=18_Fp=20
    show_cfgs = ['Exact_16x16', 'V1_F18', 'V2_Fr8=16_Fp=18', 'V1_F20', 'V2_Fr8=18_Fp=20']
    fig, axes = plt.subplots(len(images), len(show_cfgs) + 1, figsize=(15, 7.5))

    for im_idx, (im_name, img) in enumerate(images):
        h, w = img.shape
        rec_ex_noq = np.zeros_like(img)
        rec_ex_q = np.zeros_like(img)
        for r in range(0, h, 8):
            for c in range(0, w, 8):
                Y_ex = dct_fixed(img[r:r+8, c:c+8] - 128.0, C_q14, None)
                rec_ex_noq[r:r+8, c:c+8] = np.clip(app_v1.idct_2d_float(Y_ex, C) + 128.0, 0, 255)
                Yq = np.rint(Y_ex / app_v1.JPEG_Q50) * app_v1.JPEG_Q50
                rec_ex_q[r:r+8, c:c+8] = np.clip(app_v1.idct_2d_float(Yq, C) + 128.0, 0, 255)
        axes[im_idx, 0].imshow(img, cmap='gray', vmin=0, vmax=255)
        axes[im_idx, 0].set_title(f'{im_name}\nOriginal', fontsize=8)
        axes[im_idx, 0].axis('off')
        sc_idx = 1
        for cname, spec in CONFIGS:
            rec_noq = np.zeros_like(img)
            rec_q = np.zeros_like(img)
            for r in range(0, h, 8):
                for c in range(0, w, 8):
                    Y = dct_fixed(img[r:r+8, c:c+8] - 128.0, C_q14, spec)
                    rec_noq[r:r+8, c:c+8] = np.clip(app_v1.idct_2d_float(Y, C) + 128.0, 0, 255)
                    Yq = np.rint(Y / app_v1.JPEG_Q50) * app_v1.JPEG_Q50
                    rec_q[r:r+8, c:c+8] = np.clip(app_v1.idct_2d_float(Yq, C) + 128.0, 0, 255)
            m_oq = app_v1.img_metrics(img, rec_q)
            m_mult = app_v1.img_metrics(rec_ex_noq, rec_noq)
            m_qinc = app_v1.img_metrics(rec_ex_q, rec_q)
            jrows.append({
                'image': im_name, 'config': cname, **m_oq,
                'PSNR_vs_Exact_noq_dB': m_mult['PSNR_dB'],
                'PSNR_vs_Exact_q_dB': m_qinc['PSNR_dB'],
            })
            if cname in show_cfgs:
                axes[im_idx, sc_idx].imshow(rec_q, cmap='gray', vmin=0, vmax=255)
                axes[im_idx, sc_idx].set_title(f"{cname}\n{m_oq['PSNR_dB']:.2f} dB / {m_oq['SSIM']:.3f}", fontsize=8)
                axes[im_idx, sc_idx].axis('off')
                sc_idx += 1
    plt.tight_layout()
    plt.savefig(OUT / 'v2_jpeg_dct_comparison.png', dpi=150)
    plt.close()
    with (OUT / 'v2_jpeg_dct_results.csv').open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(jrows[0].keys()))
        wr.writeheader(); wr.writerows(jrows)
    print('=== JPEG 8x8 2-D DCT (V1 vs V2, 3 images, Q50) ===')
    for r in jrows:
        print(f"  {r['image']:18s} {r['config']:18s} PSNR={r['PSNR_dB']:7} dB  SSIM={r['SSIM']:.5f}  mult_only={r['PSNR_vs_Exact_noq_dB']}")

    # 40th-order (41-tap) FIR
    fs, fp, fstop, NUM_TAPS = 44100.0, 4000.0, 8000.0, 41
    h_f = app_v1.design_kaiser_lpf_40th_order(fs, fp, fstop, NUM_TAPS, beta=5.0)
    h_q15 = np.clip(np.rint(h_f * 32767.0), -32768, 32767)
    rng = np.random.default_rng(20261222)
    N_SAMP = 4096
    t = np.arange(N_SAMP) / fs
    sig_in = np.sin(2*np.pi*200*t) + np.sin(2*np.pi*1000*t) + np.sin(2*np.pi*3000*t) + 0.7*np.sin(2*np.pi*4000*t)
    noise_tones = 0.9*np.sin(2*np.pi*8000*t) + 0.9*np.sin(2*np.pi*12000*t)
    p_sig = np.mean(sig_in**2)
    target_noise = p_sig / (10.0**(2.96/10.0))
    awgn_pwr = max(target_noise - np.mean(noise_tones**2), 1e-6)
    x_in = sig_in + noise_tones + rng.normal(0.0, math.sqrt(awgn_pwr), N_SAMP)
    scale_x = 0.8 * 32767.0 / np.max(np.abs(x_in))
    x_q = np.clip(np.rint(x_in * scale_x), -32768, 32767)
    sig_q = np.clip(np.rint(sig_in * scale_x), -32768, 32767)
    snr_in_lin = float(np.mean(sig_q**2) / np.mean((x_q - sig_q)**2))
    snr_in_db = 10.0 * math.log10(snr_in_lin)

    def run_conv(arr, spec):
        wins = np.lib.stride_tricks.sliding_window_view(arr, NUM_TAPS)[:, ::-1]
        prods = mult_wrap(wins, np.broadcast_to(h_q15[None, :], wins.shape), spec)
        return np.sum(prods, axis=1) / 32767.0

    y_clean = run_conv(sig_q, None)
    y_ex = run_conv(x_q, None)
    test_freqs = np.array([200, 1000, 2500, 4000, 6000, 8000, 12000, 16000], dtype=np.float64)
    stop_mask = test_freqs >= fstop

    frows = []
    gains_map = {}
    for cname, spec in CONFIGS:
        yo = run_conv(x_q, spec)
        snr_out_lin = float(np.mean(y_clean**2) / max(np.mean((yo - y_clean)**2), 1e-12))
        snr_out_db = 10.0 * math.log10(snr_out_lin)
        gains_db, gains_ex_db = [], []
        for f0 in test_freqs:
            tn = np.arange(512) / fs
            tone = np.rint(0.6 * 32767.0 * np.sin(2*np.pi*f0*tn))
            yt = run_conv(tone, spec)
            ye = run_conv(tone, None)
            rms_in = np.sqrt(np.mean(tone[NUM_TAPS:]**2))
            gains_db.append(20.0 * math.log10(max(np.sqrt(np.mean(yt**2)) / rms_in, 1e-9)))
            gains_ex_db.append(20.0 * math.log10(max(np.sqrt(np.mean(ye**2)) / rms_in, 1e-9)))
        ga = np.array(gains_db); ge = np.array(gains_ex_db)
        gains_map[cname] = ga
        sb_atten_min = float(-np.max(ga[stop_mask]))
        sb_shift_db = float(np.max(ga[stop_mask] - ge[stop_mask]))
        frows.append({
            'config': cname, 'SNR_in_dB': round(snr_in_db, 3),
            'SNR_out_dB': round(snr_out_db, 3),
            'Delta_SNR_dB': round(snr_out_db - snr_in_db, 3),
            'G_SNR_linear': round(snr_out_lin / snr_in_lin, 3),
            'output_MSE_vs_exact': round(float(np.mean((yo - y_ex)**2)), 2),
            'stopband_min_atten_dB': round(sb_atten_min, 2),
            'stopband_floor_rise_dB': round(sb_shift_db, 2),
            'max_fr_dev_dB': round(float(np.max(np.abs(ga - ge))), 2),
        })

    with (OUT / 'v2_fir_40th_order_results.csv').open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(frows[0].keys()))
        wr.writeheader(); wr.writerows(frows)

    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    for cname in ['Exact_16x16', 'V1_F18', 'V2_Fr8=16_Fp=18', 'V1_F20', 'V2_Fr8=18_Fp=20', 'V1_F16', 'V2_Fr8=14_Fp=16']:
        ls = '--' if cname.startswith('V2') else '-'
        ax.plot(test_freqs / 1000.0, gains_map[cname], marker='o', linestyle=ls, label=cname)
    ax.axvline(4.0, color='gray', linestyle='--', linewidth=0.8)
    ax.axvline(8.0, color='black', linestyle=':', linewidth=0.8)
    ax.set_xlabel('Frequency (kHz)')
    ax.set_ylabel('Magnitude Response (dB)')
    ax.set_title('40th-Order (41-Tap) FIR Filter: V1 vs V2 Decoupled Tone-Sweep Response')
    ax.grid(True, alpha=0.3); ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(OUT / 'v2_fir_freq_response.png', dpi=160)
    plt.close()

    print('\n=== 40th-ORDER (41-TAP) FIR FILTER (V1 vs V2) ===')
    for r in frows:
        print(f"  {r['config']:18s} SNR_out={r['SNR_out_dB']:.2f}dB  dSNR={r['Delta_SNR_dB']:+.2f}dB  MSE={r['output_MSE_vs_exact']:8.1f}  SB_atten={r['stopband_min_atten_dB']:5.2f}dB (rise {r['stopband_floor_rise_dB']:+5.2f}dB)")


if __name__ == '__main__':
    main()
