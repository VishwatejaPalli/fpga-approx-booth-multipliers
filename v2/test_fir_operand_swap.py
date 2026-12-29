#!/usr/bin/env python3
"""Quick test: operand-order asymmetry (x_q as a, h_q15 as b vs swapped h_q15 as a, x_q as b) in 41-tap FIR."""
from pathlib import Path
import math, sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
sys.path.insert(0, str(ROOT / 'v2'))
import run_app_benchmarks as app_v1
from run_v2_app_benchmarks import model_abm16_decoupled

fs, fp, fstop, NUM_TAPS = 44100.0, 4000.0, 8000.0, 41
h_q15 = np.clip(np.rint(app_v1.design_kaiser_lpf_40th_order(fs, fp, fstop, NUM_TAPS, 5.0) * 32767.0), -32768, 32767).astype(np.int64)
rng = np.random.default_rng(20261222)
t = np.arange(4096) / fs
sig_in = np.sin(2*np.pi*200*t) + np.sin(2*np.pi*1000*t) + np.sin(2*np.pi*3000*t) + 0.7*np.sin(2*np.pi*4000*t)
noise_tones = 0.9*np.sin(2*np.pi*8000*t) + 0.9*np.sin(2*np.pi*12000*t)
awgn_pwr = max(np.mean(sig_in**2)/(10**(2.96/10)) - np.mean(noise_tones**2), 1e-6)
x_in = sig_in + noise_tones + rng.normal(0.0, math.sqrt(awgn_pwr), 4096)
scale_x = 0.8 * 32767.0 / np.max(np.abs(x_in))
x_q = np.clip(np.rint(x_in * scale_x), -32768, 32767).astype(np.int64)
wins = np.lib.stride_tricks.sliding_window_view(x_q, NUM_TAPS)[:, ::-1]
H = np.broadcast_to(h_q15[None, :], wins.shape)
y_ex = np.sum(wins * H, axis=1) / 32767.0

for label, spec in [('V1_F18', (18,18,18)), ('V2_16_18', (16,18,18)), ('V1_F20', (20,20,20)), ('V2_18_20', (18,20,20))]:
    p_orig = model_abm16_decoupled(wins.ravel() & 0xFFFF, H.ravel() & 0xFFFF, *spec).reshape(wins.shape)
    p_swap = model_abm16_decoupled(H.ravel() & 0xFFFF, wins.ravel() & 0xFFFF, *spec).reshape(wins.shape)
    mse_o = np.mean((np.sum(p_orig, axis=1)/32767.0 - y_ex)**2)
    mse_s = np.mean((np.sum(p_swap, axis=1)/32767.0 - y_ex)**2)
    print(f"{label:10s} | (a=x, b=h) MSE={mse_o:9.1f} | (a=h, b=x) MSE={mse_s:9.1f} | ratio={mse_s/mse_o:.2f}x")
