#!/usr/bin/env python3
"""Compute passband ripple, stopband attenuation, and frequency-response deviation (vs Exact)
for the 40th-order (41-tap) Kaiser low-pass FIR filter across Exact, V1 F14..F20, and V2C configurations.
"""
from pathlib import Path
import csv, math, sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
sys.path.insert(0, str(ROOT / 'v2'))
import run_app_benchmarks as app_v1
from run_v2_app_benchmarks import model_abm16_decoupled

OUT = ROOT / 'v2' / 'RESULTS' / 'app_benchmarks'


def mult_orient(x_arr, h_arr, spec, swap):
    if spec is None:
        return x_arr * h_arr
    a_s, b_s = (h_arr, x_arr) if swap else (x_arr, h_arr)
    return model_abm16_decoupled(a_s.ravel() & 0xFFFF, b_s.ravel() & 0xFFFF, *spec).reshape(x_arr.shape)


def main():
    fs, fp, fstop, NUM_TAPS = 44100.0, 4000.0, 8000.0, 41
    h_q15 = np.clip(np.rint(app_v1.design_kaiser_lpf_40th_order(fs, fp, fstop, NUM_TAPS, 5.0) * 32767.0), -32768, 32767).astype(np.int64)
    pb_freqs = np.array([200, 1000, 2000, 3000, 3500], dtype=np.float64)
    sb_freqs = np.array([8000, 10000, 12000, 16000], dtype=np.float64)
    all_freqs = np.concatenate([pb_freqs, [4000.0, 6000.0], sb_freqs])
    tn = np.arange(512) / fs
    tones = {f0: np.rint(0.6 * 32767.0 * np.sin(2*np.pi*f0*tn)).astype(np.int64) for f0 in all_freqs}

    def eval_gain(spec, swap):
        gs = []
        for f0 in all_freqs:
            tone = tones[f0]
            wins = np.lib.stride_tricks.sliding_window_view(tone, NUM_TAPS)[:, ::-1]
            yt = np.sum(mult_orient(wins, np.broadcast_to(h_q15[None, :], wins.shape), spec, swap), axis=1) / 32767.0
            rms_in = np.sqrt(np.mean(tone[NUM_TAPS:]**2))
            gs.append(20.0 * math.log10(max(np.sqrt(np.mean(yt**2)) / rms_in, 1e-9)))
        return np.array(gs)

    g_ex = eval_gain(None, False)
    pb_mask = all_freqs <= 3500.0
    sb_mask = all_freqs >= 8000.0
    rows = []
    for cname, spec, swap in [
        ('Exact_16x16', None, False),
        ('V1_F14', (14, 14, 14), False),
        ('V1_F16', (16, 16, 16), False),
        ('V1_F18', (18, 18, 18), False),
        ('V1_F20', (20, 20, 20), False),
        ('V2_Fr8=14_Fp=16', (14, 16, 16), True),
        ('V2_Fr8=16_Fp=18', (16, 18, 18), True),
        ('V2_Fr8=18_Fp=20', (18, 20, 20), True),
    ]:
        g = eval_gain(spec, swap)
        pb_ripple = float(np.max(g[pb_mask]) - np.min(g[pb_mask]))
        sb_atten = float(-np.max(g[sb_mask]))
        max_pb_dev = float(np.max(np.abs(g[pb_mask] - g_ex[pb_mask])))
        max_sb_dev = float(np.max(np.abs(g[sb_mask] - g_ex[sb_mask])))
        rms_fr_dev = float(np.sqrt(np.mean((g - g_ex) ** 2)))
        orient = 'exact' if spec is None else ('a=h,b=x' if swap else 'a=x,b=h')
        print(f'  {cname:16s} ({orient:7s}) | PB_rip={pb_ripple:.3f}dB | SB_atten={sb_atten:5.2f}dB | maxPBdev={max_pb_dev:.3f}dB | maxSBdev={max_sb_dev:5.2f}dB | RMS_FR_dev={rms_fr_dev:.3f}dB')
        rows.append({
            'config': cname, 'orientation': orient,
            'passband_ripple_dB_0.2_3.5kHz': round(pb_ripple, 4),
            'stopband_min_atten_dB_8_16kHz': round(sb_atten, 2),
            'max_PB_dev_vs_exact_dB': round(max_pb_dev, 4),
            'max_SB_dev_vs_exact_dB': round(max_sb_dev, 2),
            'RMS_FR_dev_all_dB': round(rms_fr_dev, 4),
        })
    out_csv = OUT / 'v2_fir_ripple_and_fr_dev.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    print(f'Wrote {out_csv}')


if __name__ == '__main__':
    main()
