#!/usr/bin/env python3
"""Redo JPEG 8x8 2-D DCT DSP Application Benchmark on USC-SIPI 4.1.05.tiff ("House", 256x256).

Uses the EXACT same fixed-point DCT pipeline as v2/run_v2_app_benchmarks.py:
  - 8x8 block 2-D DCT, Q1.14 signed DCT matrix coefficients, SHIFT_IN = 6
  - Standard JPEG Q50 luminance quantization table, clip [0, 255]
  - Bit-accurate 0-mismatch model_abm16_decoupled() (verified vs Vivado XSim)
Runs BOTH:
  1. Grayscale luminance (ITU-R BT.601 / PIL convert('L'), 256x256)
  2. Full RGB (R, G, B channels independently, 256x256x3) for Fig. 13-style visual comparison
"""
from pathlib import Path
import csv
import math
import sys
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
sys.path.insert(0, str(ROOT / 'v2'))
import run_app_benchmarks as app_v1
from run_v2_app_benchmarks import dct_fixed, CONFIGS

OUT = ROOT / 'v2' / 'RESULTS' / 'app_benchmarks'
INP = OUT / 'inputs' / '4.1.05.tiff'

DISPLAY_NAMES = {
    'Exact_16x16':     'Exact (16×16)',
    'V1_F14':          'FABM (F=14)',
    'V1_F16':          'FABM (F=16)',
    'V1_F18':          'FABM (F=18)',
    'V1_F20':          'FABM (F=20)',
    'V2_Fr8=14_Fp=16': 'BC-FABM (14/16)',
    'V2_Fr8=15_Fp=17': 'BC-FABM (15/17)',
    'V2_Fr8=16_Fp=18': 'BC-FABM (16/18)',
    'V2_Fr8=18_Fp=20': 'BC-FABM (18/20)',
}


def img_metrics_nd(ref, rec):
    """MSE, MAE, RMSE, PSNR (dB), and 8x8 mean SSIM across 2-D gray or 3-D RGB (mean over channels)."""
    diff = rec - ref
    mse = float(np.mean(diff ** 2))
    mae = float(np.mean(np.abs(diff)))
    rmse = math.sqrt(mse)
    psnr = float('inf') if mse == 0.0 else 10.0 * math.log10((255.0 ** 2) / mse)
    if ref.ndim == 2:
        ssim = app_v1.ssim_simple(ref, rec)
    else:
        ssim = float(np.mean([app_v1.ssim_simple(ref[:, :, ch], rec[:, :, ch]) for ch in range(ref.shape[2])]))
    return {
        'MSE': round(mse, 4),
        'MAE': round(mae, 4),
        'RMSE': round(rmse, 4),
        'PSNR_dB': round(psnr, 3),
        'SSIM': round(ssim, 5),
    }


def mult_wrap_dedup(a_s, b_s, spec, cache):
    """Bit-exact deduplicated wrapper around model_abm16_decoupled() (~100x faster on DCT)."""
    from run_v2_app_benchmarks import model_abm16_decoupled
    a_i = np.clip(np.rint(a_s), -32768, 32767).astype(np.int64)
    b_i = np.clip(np.rint(b_s), -32768, 32767).astype(np.int64)
    if spec is None:
        return a_i * b_i
    shape = a_i.shape
    keys = ((a_i.ravel() & 0xFFFF) << 16) | (b_i.ravel() & 0xFFFF)
    uniq, inv = np.unique(keys, return_inverse=True)
    cdict = cache.setdefault(spec, {})
    miss = [int(u) for u in uniq if int(u) not in cdict]
    if miss:
        mu = np.array(miss, dtype=np.int64)
        res = model_abm16_decoupled((mu >> 16) & 0xFFFF, mu & 0xFFFF, *spec)
        for k_val, r_val in zip(miss, res):
            cdict[k_val] = int(r_val)
    lut = np.array([cdict[int(u)] for u in uniq], dtype=np.int64)
    return lut[inv].reshape(shape)


_MULT_CACHE = {}


def run_plane(plane, C, C_q14, spec):
    """Vectorized + deduplicated 8x8 block 2-D DCT (no-Q and Q50) on a single 2-D plane [0..255].
    100% bit-identical to calling dct_fixed() block-by-block.
    """
    h, w = plane.shape
    nh, nw = h // 8, w // 8
    NBLK = nh * nw
    blks = (plane - 128.0).reshape(nh, 8, nw, 8).transpose(0, 2, 1, 3).reshape(NBLK, 8, 8)
    SHIFT_IN = 6
    x_q = np.clip(np.rint(blks * (1 << SHIFT_IN)), -32768, 32767)
    # Stage 1: T[n,i,j] = sum_k C_q14[i,k] * x_q[n,k,j]
    a1 = np.broadcast_to(C_q14[None, :, :, None], (NBLK, 8, 8, 8))
    b1 = np.broadcast_to(x_q[:, None, :, :], (NBLK, 8, 8, 8))
    p1 = mult_wrap_dedup(a1, b1, spec, _MULT_CACHE)
    T_q = np.clip(np.rint(np.sum(p1, axis=2) / float(1 << 14)), -32768, 32767)
    # Stage 2: Y[n,i,j] = sum_k T_q[n,i,k] * CT[k,j]
    CT = C_q14.T
    a2 = np.broadcast_to(T_q[:, :, :, None], (NBLK, 8, 8, 8))
    b2 = np.broadcast_to(CT[None, None, :, :], (NBLK, 8, 8, 8))
    p2 = mult_wrap_dedup(a2, b2, spec, _MULT_CACHE)
    Y = np.sum(p2, axis=2) / float(1 << (14 + SHIFT_IN))
    # IDCT across all blocks via matrix multiply
    noq_blks = np.clip(np.einsum('ij,njk,kl->nil', C.T, Y, C) + 128.0, 0.0, 255.0)
    Yq = np.rint(Y / app_v1.JPEG_Q50) * app_v1.JPEG_Q50
    q_blks = np.clip(np.einsum('ij,njk,kl->nil', C.T, Yq, C) + 128.0, 0.0, 255.0)
    rec_noq = noq_blks.reshape(nh, nw, 8, 8).transpose(0, 2, 1, 3).reshape(h, w)
    rec_q = q_blks.reshape(nh, nw, 8, 8).transpose(0, 2, 1, 3).reshape(h, w)
    return rec_noq, rec_q


def run_rgb(img_rgb, C, C_q14, spec):
    noq = np.zeros_like(img_rgb, dtype=np.float64)
    q = np.zeros_like(img_rgb, dtype=np.float64)
    for ch in range(3):
        noq[:, :, ch], q[:, :, ch] = run_plane(img_rgb[:, :, ch], C, C_q14, spec)
    return noq, q


def eval_suite(label, img, runner, C, C_q14):
    ex_noq, ex_q = runner(img, C, C_q14, None)
    rows = []
    recs_q = {}
    recs_noq = {}
    # Record pure JPEG Q50 quantization baseline row
    mq = img_metrics_nd(ex_noq, ex_q)
    rows.append({
        'image': label, 'config': 'Quant_Loss_Only(Exact_q_vs_noq)', 'display_name': 'Q50 Quant Only',
        **mq, 'PSNR_vs_Exact_noq_dB': mq['PSNR_dB'], 'PSNR_vs_Exact_q_dB': float('inf'),
    })
    for cname, spec in CONFIGS:
        noq, q = runner(img, C, C_q14, spec)
        recs_noq[cname] = noq
        recs_q[cname] = q
        m_oq = img_metrics_nd(img, q)
        m_mult = img_metrics_nd(ex_noq, noq)
        m_qinc = img_metrics_nd(ex_q, q)
        rows.append({
            'image': label,
            'config': cname,
            'display_name': DISPLAY_NAMES[cname],
            **m_oq,
            'PSNR_vs_Exact_noq_dB': m_mult['PSNR_dB'],
            'PSNR_vs_Exact_q_dB': m_qinc['PSNR_dB'],
        })
    return rows, recs_noq, recs_q, ex_q


def save_csv(path, rows):
    with path.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)


def main():
    assert INP.exists(), f'Missing input image: {INP}'
    pil_rgb = Image.open(INP).convert('RGB')
    img_rgb = np.asarray(pil_rgb, dtype=np.float64)
    # ITU-R BT.601 luminance via PIL standard convert('L')
    img_gray = np.asarray(pil_rgb.convert('L'), dtype=np.float64)
    print(f'Loaded {INP.name}: RGB {img_rgb.shape}, Gray {img_gray.shape}')

    C = app_v1.make_dct_matrix(8)
    C_q14 = np.clip(np.rint(C * (1 << 14)), -32768, 32767)

    gray_rows, gray_noq, gray_q, gray_ex_q = eval_suite('house_4.1.05_gray', img_gray, run_plane, C, C_q14)
    rgb_rows, rgb_noq, rgb_q, rgb_ex_q = eval_suite('house_4.1.05_rgb', img_rgb, run_rgb, C, C_q14)

    save_csv(OUT / 'house_4105_jpeg_dct_gray_results.csv', gray_rows)
    save_csv(OUT / 'house_4105_jpeg_dct_rgb_results.csv', rgb_rows)

    g_by = {r['config']: r for r in gray_rows}
    r_by = {r['config']: r for r in rgb_rows}

    # 1) Headline 2x6 comparison: Row 1 = RGB, Row 2 = Grayscale (generous hspace for 2-line titles)
    show = ['Exact_16x16', 'V1_F18', 'V2_Fr8=16_Fp=18', 'V1_F20', 'V2_Fr8=18_Fp=20']
    fig, axes = plt.subplots(2, len(show) + 1, figsize=(15.6, 6.6))
    axes[0, 0].imshow(np.clip(img_rgb, 0, 255).astype(np.uint8))
    axes[0, 0].set_title('Original RGB\n(256×256)', fontsize=8.4, fontweight='bold', pad=5)
    axes[0, 0].axis('off')
    axes[1, 0].imshow(np.clip(img_gray, 0, 255).astype(np.uint8), cmap='gray', vmin=0, vmax=255)
    axes[1, 0].set_title('Original Gray (Y)\n(256×256)', fontsize=8.4, fontweight='bold', pad=5)
    axes[1, 0].axis('off')
    for idx, cname in enumerate(show, start=1):
        rr = r_by[cname]; gr = g_by[cname]
        axes[0, idx].imshow(np.clip(rgb_q[cname], 0, 255).astype(np.uint8))
        axes[0, idx].set_title(f"{DISPLAY_NAMES[cname]}\n{rr['PSNR_dB']:.2f} dB | SSIM {rr['SSIM']:.4f}", fontsize=8.0, pad=5,
                               fontweight='bold' if cname.startswith('V2') else 'normal',
                               color='#991B1B' if cname.startswith('V2') else '#111111')
        axes[0, idx].axis('off')
        axes[1, idx].imshow(np.clip(gray_q[cname], 0, 255).astype(np.uint8), cmap='gray', vmin=0, vmax=255)
        axes[1, idx].set_title(f"{DISPLAY_NAMES[cname]}\n{gr['PSNR_dB']:.2f} dB | SSIM {gr['SSIM']:.4f}", fontsize=8.0, pad=5,
                               fontweight='bold' if cname.startswith('V2') else 'normal',
                               color='#991B1B' if cname.startswith('V2') else '#111111')
        axes[1, idx].axis('off')
    fig.suptitle('JPEG 8×8 2-D DCT (Q50, Q1.14) — USC-SIPI House (4.1.05.tiff): Exact vs. FABM vs. BC-FABM',
                 fontsize=11.5, fontweight='bold', y=0.97)
    plt.subplots_adjust(left=0.015, right=0.985, top=0.86, bottom=0.02, wspace=0.06, hspace=0.28)
    plt.savefig(OUT / 'house_4105_jpeg_dct_comparison.png', dpi=180)
    plt.close()

    # 2) All 9 configs + Original RGB (2x5 grid, Fig. 13 style, generous hspace)
    fig, axes = plt.subplots(2, 5, figsize=(13.8, 6.8))
    slots = [('__ORIG__', 'Original (4.1.05.tiff)\n256×256 RGB', img_rgb)] + [
        (cname, f"{DISPLAY_NAMES[cname]}\n{r_by[cname]['PSNR_dB']:.2f} dB | SSIM {r_by[cname]['SSIM']:.4f}", rgb_q[cname])
        for cname, _ in CONFIGS
    ]
    for ax, (cname, ttl, im) in zip(axes.ravel(), slots):
        ax.imshow(np.clip(im, 0, 255).astype(np.uint8))
        ax.set_title(ttl, fontsize=8.2, pad=5,
                     fontweight='bold' if cname.startswith('V2') or cname == '__ORIG__' else 'normal',
                     color='#991B1B' if cname.startswith('V2') else '#111111')
        ax.axis('off')
    fig.suptitle('USC-SIPI House (4.1.05.tiff) — All 9 Multiplier Configurations (RGB, 8×8 DCT, Q50)',
                 fontsize=11.5, fontweight='bold', y=0.97)
    plt.subplots_adjust(left=0.015, right=0.985, top=0.86, bottom=0.02, wspace=0.06, hspace=0.28)
    plt.savefig(OUT / 'house_4105_jpeg_dct_all9_grid.png', dpi=180)
    plt.close()

    # 3) Amplified (5x) absolute error maps vs Exact_16x16 (no-quant, isolates pure multiplier error!)
    err_cfgs = ['V1_F18', 'V2_Fr8=16_Fp=18', 'V1_F20', 'V2_Fr8=18_Fp=20']
    fig, axes = plt.subplots(1, 4, figsize=(13.2, 3.6))
    for ax, cname in zip(axes, err_cfgs):
        err = np.mean(np.abs(rgb_noq[cname] - rgb_noq['Exact_16x16']), axis=2)
        im_h = ax.imshow(err, cmap='inferno', vmin=0, vmax=15.0)
        gr = r_by[cname]
        ax.set_title(f"{DISPLAY_NAMES[cname]}\nPure mult PSNR = {gr['PSNR_vs_Exact_noq_dB']:.2f} dB",
                     fontsize=8.6, fontweight='bold' if cname.startswith('V2') else 'normal',
                     color='#991B1B' if cname.startswith('V2') else '#111111')
        ax.axis('off')
    cbar_ax = fig.add_axes([0.92, 0.16, 0.015, 0.66])
    cbar = fig.colorbar(im_h, cax=cbar_ax)
    cbar.set_label('Mean |RGB − Exact| (levels, 0–15)', fontsize=8.2)
    fig.suptitle('Pure Multiplier Error Map (No Q50) vs. Exact_16x16 — USC-SIPI House (4.1.05.tiff)',
                 fontsize=11.0, fontweight='bold', y=0.98)
    plt.subplots_adjust(left=0.02, right=0.90, top=0.82, bottom=0.06, wspace=0.05)
    plt.savefig(OUT / 'house_4105_error_maps.png', dpi=180)
    plt.close()

    print('\n=== HOUSE 4.1.05.tiff — GRAYSCALE LUMINANCE (Q50, Q1.14) ===')
    for r in gray_rows:
        print(f"  {r['display_name']:20s} | MSE={r['MSE']:8.4f} MAE={r['MAE']:6.4f} RMSE={r['RMSE']:6.4f} | PSNR={r['PSNR_dB']:7} dB SSIM={r['SSIM']:.5f} | mult_only={r['PSNR_vs_Exact_noq_dB']} | vsExQ={r['PSNR_vs_Exact_q_dB']}")
    print('\n=== HOUSE 4.1.05.tiff — FULL RGB (Q50, Q1.14) ===')
    for r in rgb_rows:
        print(f"  {r['display_name']:20s} | MSE={r['MSE']:8.4f} MAE={r['MAE']:6.4f} RMSE={r['RMSE']:6.4f} | PSNR={r['PSNR_dB']:7} dB SSIM={r['SSIM']:.5f} | mult_only={r['PSNR_vs_Exact_noq_dB']} | vsExQ={r['PSNR_vs_Exact_q_dB']}")


if __name__ == '__main__':
    main()
