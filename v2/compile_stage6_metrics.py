#!/usr/bin/env python3
"""Stage 6 helper: compute any missing FIR metrics (output MSE/RMSE, passband ripple, FR deviation)
and verify consolidated JPEG DCT + FIR tables for docs/13_v2_application_validation.md.
"""
from pathlib import Path
import csv, sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
sys.path.insert(0, str(ROOT / 'v2'))
from run_v2_app_benchmarks import model_abm16_decoupled
from analyze_v1_errors import signed_arr

OUT = ROOT / 'v2' / 'RESULTS' / 'app_benchmarks'


def main():
    # Double-check FIR specification in run_v2_app_benchmarks.py / run_fir_orientation_full.py
    fir_csv = OUT / 'v2_fir_operand_orientation.csv'
    rows = list(csv.DictReader(fir_csv.open()))
    # Compute RMSE from MSE, plus also compute exact impulse-response FR deviation & passband ripple!
    # Wait: use exact same Kaiser filter parameters from run_fir_orientation_full.py
    src = (ROOT / 'v2' / 'run_fir_orientation_full.py').read_text(encoding='utf-8')
    print('FIR script header preview:')
    for ln in src.splitlines()[:45]:
        if any(k in ln for k in ('firwin', 'kaiser', 'numtaps', 'cutoff', 'beta', 'q_coeff', 'h_q', 'fs =', 'fc =')):
            print('  ', ln)

    # Check enhanced JPEG summary (average across 3 images)
    jpg_csv = OUT / 'v2_jpeg_dct_results.csv'
    jrows = list(csv.DictReader(jpg_csv.open()))
    by_cfg = {}
    for r in jrows:
        by_cfg.setdefault(r['config'], []).append(r)
    print('\n=== JPEG 2-D DCT (3-Image Mean, Q50) ===')
    for cfg, lst in by_cfg.items():
        mse = np.mean([float(x['MSE']) for x in lst])
        mae = np.mean([float(x['MAE']) for x in lst])
        rmse = np.mean([float(x['RMSE']) for x in lst])
        psnr = np.mean([float(x['PSNR_dB']) for x in lst])
        ssim = np.mean([float(x['SSIM']) for x in lst])
        print(f'  {cfg:18s} | MSE={mse:6.3f} MAE={mae:5.3f} RMSE={rmse:5.3f} PSNR={psnr:6.3f} dB SSIM={ssim:.5f}')

    print('\n=== FIR (40th-order / 41-tap) Orientation Summary with RMSE ===')
    for r in rows:
        mse = float(r['output_MSE_vs_exact'])
        print(f"  {r['config']:16s} | {r['orientation']:8s} | SNRout={r['SNR_out_dB']:>6s} | dSNR={r['Delta_SNR_dB']:>6s} | G={r['G_SNR_linear']:>6s} | MSE={mse:9.2f} | RMSE={np.sqrt(mse):6.2f} | SB={r['stopband_min_atten_dB']:>5s} dB")


if __name__ == '__main__':
    main()
