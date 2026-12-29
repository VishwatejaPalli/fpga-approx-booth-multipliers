#!/usr/bin/env python3
"""Full 40th-order (41-tap) FIR comparison with BOTH operand orientations (a=x,b=h) vs (a=h,b=x)
across Exact_16x16, V1 F14..F20, and V2 decoupled (F_r8 = F - 2, F_ppa = F).
"""
from pathlib import Path
import csv, math, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
sys.path.insert(0, str(ROOT / 'v2'))
import run_app_benchmarks as app_v1
from run_v2_app_benchmarks import model_abm16_decoupled

OUT = ROOT / 'v2' / 'RESULTS' / 'app_benchmarks'
OUT.mkdir(parents=True, exist_ok=True)


def mult_orient(x_arr, h_arr, spec, swap):
    if spec is None:
        return x_arr * h_arr
    a_s, b_s = (h_arr, x_arr) if swap else (x_arr, h_arr)
    return model_abm16_decoupled(a_s.ravel() & 0xFFFF, b_s.ravel() & 0xFFFF, *spec).reshape(x_arr.shape)


def main():
    fs, fp, fstop, NUM_TAPS = 44100.0, 4000.0, 8000.0, 41
    h_q15 = np.clip(np.rint(app_v1.design_kaiser_lpf_40th_order(fs, fp, fstop, NUM_TAPS, 5.0) * 32767.0), -32768, 32767).astype(np.int64)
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
    x_q = np.clip(np.rint(x_in * scale_x), -32768, 32767).astype(np.int64)
    sig_q = np.clip(np.rint(sig_in * scale_x), -32768, 32767).astype(np.int64)
    snr_in_lin = float(np.mean(sig_q**2) / np.mean((x_q - sig_q)**2))
    snr_in_db = 10.0 * math.log10(snr_in_lin)

    def run_conv(arr, spec, swap):
        wins = np.lib.stride_tricks.sliding_window_view(arr, NUM_TAPS)[:, ::-1]
        prods = mult_orient(wins, np.broadcast_to(h_q15[None, :], wins.shape), spec, swap)
        return np.sum(prods, axis=1) / 32767.0

    y_clean = run_conv(sig_q, None, False)
    y_ex = run_conv(x_q, None, False)
    test_freqs = np.array([200, 1000, 2500, 4000, 6000, 8000, 12000, 16000], dtype=np.float64)
    stop_mask = test_freqs >= fstop

    cfgs = [
        ('Exact_16x16', None, False),
        ('V1_F14', (14, 14, 14), False),
        ('V1_F14', (14, 14, 14), True),
        ('V1_F16', (16, 16, 16), False),
        ('V1_F16', (16, 16, 16), True),
        ('V1_F18', (18, 18, 18), False),
        ('V1_F18', (18, 18, 18), True),
        ('V1_F20', (20, 20, 20), False),
        ('V1_F20', (20, 20, 20), True),
        ('V2_Fr8=14_Fp=16', (14, 16, 16), False),
        ('V2_Fr8=14_Fp=16', (14, 16, 16), True),
        ('V2_Fr8=16_Fp=18', (16, 18, 18), False),
        ('V2_Fr8=16_Fp=18', (16, 18, 18), True),
        ('V2_Fr8=18_Fp=20', (18, 20, 20), False),
        ('V2_Fr8=18_Fp=20', (18, 20, 20), True),
    ]

    rows = []
    gains_plot = {}
    for cname, spec, swap in cfgs:
        orient = 'a=h,b=x' if swap else 'a=x,b=h'
        yo = run_conv(x_q, spec, swap)
        snr_out_lin = float(np.mean(y_clean**2) / max(np.mean((yo - y_clean)**2), 1e-12))
        snr_out_db = 10.0 * math.log10(snr_out_lin)
        gains_db, gains_ex = [], []
        for f0 in test_freqs:
            tn = np.arange(512) / fs
            tone = np.rint(0.6 * 32767.0 * np.sin(2*np.pi*f0*tn)).astype(np.int64)
            yt = run_conv(tone, spec, swap)
            ye = run_conv(tone, None, False)
            rms_in = np.sqrt(np.mean(tone[NUM_TAPS:]**2))
            gains_db.append(20.0 * math.log10(max(np.sqrt(np.mean(yt**2)) / rms_in, 1e-9)))
            gains_ex.append(20.0 * math.log10(max(np.sqrt(np.mean(ye**2)) / rms_in, 1e-9)))
        ga, ge = np.array(gains_db), np.array(gains_ex)
        key = f'{cname} ({orient})' if spec is not None else cname
        gains_plot[key] = ga
        row = {
            'config': cname, 'orientation': 'exact' if spec is None else orient,
            'SNR_in_dB': round(snr_in_db, 3),
            'SNR_out_dB': round(snr_out_db, 3),
            'Delta_SNR_dB': round(snr_out_db - snr_in_db, 3),
            'G_SNR_linear': round(snr_out_lin / snr_in_lin, 3),
            'output_MSE_vs_exact': round(float(np.mean((yo - y_ex)**2)), 2),
            'output_MAE_vs_exact': round(float(np.mean(np.abs(yo - y_ex))), 2),
            'stopband_min_atten_dB': round(float(-np.max(ga[stop_mask])), 2),
            'stopband_floor_rise_dB': round(float(np.max(ga[stop_mask] - ge[stop_mask])), 2),
        }
        rows.append(row)
        print(f"  {key:28s} | SNR_out={row['SNR_out_dB']:5.2f}dB | MSE={row['output_MSE_vs_exact']:8.1f} | SB_atten={row['stopband_min_atten_dB']:5.2f}dB (rise {row['stopband_floor_rise_dB']:+5.2f}dB)")

    out_csv = OUT / 'v2_fir_operand_orientation.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)

    fig, ax = plt.subplots(figsize=(9.0, 5.0))
    for key in ['Exact_16x16', 'V1_F18 (a=x,b=h)', 'V2_Fr8=16_Fp=18 (a=h,b=x)', 'V1_F20 (a=x,b=h)', 'V2_Fr8=18_Fp=20 (a=h,b=x)', 'V2_Fr8=14_Fp=16 (a=h,b=x)']:
        ls = '--' if 'V2' in key else '-'
        ax.plot(test_freqs / 1000.0, gains_plot[key], marker='o', linestyle=ls, label=key)
    ax.axvline(4.0, color='gray', linestyle='--', linewidth=0.8)
    ax.axvline(8.0, color='black', linestyle=':', linewidth=0.8)
    ax.set_xlabel('Frequency (kHz)')
    ax.set_ylabel('Magnitude Response (dB)')
    ax.set_title('40th-Order (41-Tap) FIR: V1 Best vs V2 + Zero-Cost Operand Swap (a=h, b=x)')
    ax.grid(True, alpha=0.3); ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(OUT / 'v2_fir_operand_swap_response.png', dpi=160)
    plt.close()
    print(f'Saved {out_csv} and v2_fir_operand_swap_response.png')


if __name__ == '__main__':
    main()
