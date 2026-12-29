#!/usr/bin/env python3
"""Generate ALL 7 required Stage 7 comparison graphs in docs/figures/stage7/:
  1_mred_vs_lut.png
  2_nmed_vs_delay.png
  3_nmed_vs_power.png
  4_mred_vs_pdp.png
  5_delay_vs_lut.png
  6_power_vs_delay.png
  7_application_quality_comparison.png
All numbers taken verbatim from validated 1M-pair & 100%-SAIF OOC / SDF-timesim CSVs.
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'figures' / 'stage7'
OUT.mkdir(parents=True, exist_ok=True)

# 16x16 dataset: (label, LUT, delay_ns, fs_dyn_mW, ts_dyn_mW_or_None, MRED_pct, NMED_1e4, grp)
D16 = [
    ('Exact',      264, 3.821, 3.4, 6.1, 0.0000, 0.0000, 'exact'),
    ('V1 F14',     218, 3.710, 3.9, None, 0.0474, 0.0930, 'v1'),
    ('V1 F16',     206, 3.414, 3.6, None, 0.1309, 0.1781, 'v1'),
    ('V1 F18',     194, 3.553, 3.6, 5.6, 0.4533, 0.6186, 'v1'),
    ('V1 F20',     183, 3.315, 3.3, 4.5, 1.7027, 2.4684, 'v1'),
    ('BC-FABM 16/18', 202, 3.465, 3.5, 5.6, 0.2488, 0.2834, 'v2'),
    ('BC-FABM 18/20', 191, 3.425, 3.3, 5.1, 0.8413, 1.0783, 'v2'),
]

# 32x32 dataset: (label, LUT, delay_ns, fs_dyn_mW, MRED_pct, NMED_1e5, grp)
D32 = [
    ('Exact',      1032, 5.123, 15.1, 0.000000, 0.0000, 'exact'),
    ('V1 F30',      818, 5.860, 17.0, 0.000007, 0.00018, 'v1'),
    ('V1 F40',      698, 4.822, 14.8, 0.001315, 0.00929, 'v1'),
    ('V1 F50',      604, 4.635, 13.2, 0.788556, 6.7059, 'v1'),
    ('BC-FABM 28/30', 833, 5.756, 15.8, 0.000006, 0.00018, 'v2'),
    ('BC-FABM 38/40', 714, 4.846, 14.0, 0.000584, 0.00418, 'v2'),
    ('BC-FABM 48/50', 615, 4.566, 12.7, 0.371279, 2.9036, 'v2'),
]

COL = {'exact': '#222222', 'v1': '#1f77b4', 'v2': '#d62728'}
MRK = {'exact': 's', 'v1': 'o', 'v2': '^'}


def dual_scatter(fname, title, xl16, yl16, xl32, yl32, pts16, pts32, off16, off32, log_y16=False, log_y32=False):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.2, 4.8))
    for ax, pts, offs, xl, yl, sub, ly in [
        (a1, pts16, off16, xl16, yl16, '16×16 (1M pairs)', log_y16),
        (a2, pts32, off32, xl32, yl32, '32×32 (1M pairs)', log_y32),
    ]:
        # Group lines
        for grp, ls, nm in [('v1', '--', 'V1 (FABM)'), ('v2', '-', 'BC-FABM (Bias-Cancelled + CARRY8)')]:
            gp = sorted([p for p in pts if p[3] == grp], key=lambda t: t[1])
            if len(gp) >= 2:
                ax.plot([p[1] for p in gp], [p[2] for p in gp], ls, color=COL[grp], alpha=0.65, label=nm, zorder=2)
        for lbl, xv, yv, grp in pts:
            ax.scatter(xv, yv, s=88, color=COL[grp], marker=MRK[grp], edgecolor='black', linewidth=0.6, zorder=4,
                       label='Exact Baseline' if grp == 'exact' else None)
            ox, oy = offs.get(lbl, (7, 5))
            ax.annotate(lbl, (xv, yv), xytext=(ox, oy), textcoords='offset points', fontsize=7.8,
                        fontweight='bold' if grp == 'v2' else 'normal')
        if ly:
            ax.set_yscale('log')
        ax.set_title(sub, fontsize=10.5, fontweight='bold')
        ax.set_xlabel(xl, fontsize=9); ax.set_ylabel(yl, fontsize=9)
        ax.grid(True, alpha=0.3, which='both' if ly else 'major')
        ax.legend(fontsize=7.8, loc='best')
        ax.margins(x=0.14, y=0.16)
    fig.suptitle(title, fontsize=12, fontweight='bold', y=1.01)
    plt.tight_layout()
    plt.savefig(OUT / fname, dpi=180, bbox_inches='tight')
    plt.close()


# 1) MRED vs LUT
dual_scatter(
    '1_mred_vs_lut.png', '1. MRED vs. LUT Utilization (Lower-Left Is Better)',
    'CLB LUTs', 'MRED (%, 1M pairs)',
    'CLB LUTs', 'MRED (%, 1M pairs)',
    [(d[0], d[1], d[5], d[7]) for d in D16],
    [(d[0], d[1], d[4], d[6]) for d in D32],
    {'Exact': (-28, 10), 'V1 F14': (6, 8), 'V1 F16': (6, 8), 'V1 F18': (6, 8),
     'V1 F20': (6, -12), 'BC-FABM 16/18': (-62, -14), 'BC-FABM 18/20': (-64, 8)},
    {'Exact': (-30, 10), 'V1 F30': (-32, 10), 'V1 F40': (6, 9), 'V1 F50': (6, -10),
     'BC-FABM 28/30': (-10, -15), 'BC-FABM 38/40': (-66, -14), 'BC-FABM 48/50': (8, -14)},
)

# 2) NMED vs Delay
dual_scatter(
    '2_nmed_vs_delay.png', '2. NMED vs. Post-Route Critical-Path Delay (Lower-Left Is Better)',
    'Routed Delay (ns)', 'NMED × 10⁴  (MED / 2³¹)',
    'Routed Delay (ns)', 'NMED × 10⁵  (MED / 2⁶³)',
    [(d[0], d[2], d[6], d[7]) for d in D16],
    [(d[0], d[2], d[5], d[6]) for d in D32],
    {'Exact': (-26, 9), 'V1 F14': (-32, 9), 'V1 F16': (-38, -14), 'V1 F18': (6, 6),
     'V1 F20': (6, -10), 'BC-FABM 16/18': (8, -12), 'BC-FABM 18/20': (-66, 8)},
    {'Exact': (-18, 9), 'V1 F30': (-32, 10), 'V1 F40': (-28, 10), 'V1 F50': (8, -8),
     'BC-FABM 28/30': (-62, -15), 'BC-FABM 38/40': (6, -13), 'BC-FABM 48/50': (8, 6)},
)

# 3) NMED vs Power (16x16 SDF glitch-aware + 32x32 zero-delay 100%-SAIF)
dual_scatter(
    '3_nmed_vs_power.png', '3. NMED vs. Dynamic Power @ 100 MHz (Lower-Left Is Better)',
    'Glitch-Aware Dynamic Power (mW, SDF timesim)', 'NMED × 10⁴  (MED / 2³¹)',
    'Zero-Delay Dynamic Power (mW, funcsim)', 'NMED × 10⁵  (MED / 2⁶³)',
    [(d[0], d[4], d[6], d[7]) for d in D16 if d[4] is not None],
    [(d[0], d[3], d[5], d[6]) for d in D32],
    {'Exact': (-24, 10), 'V1 F18': (8, 4), 'V1 F20': (6, -10),
     'BC-FABM 16/18': (8, -10), 'BC-FABM 18/20': (-74, -8)},
    {'Exact': (7, 10), 'V1 F30': (-26, 10), 'V1 F40': (-38, 12), 'V1 F50': (8, -8),
     'BC-FABM 28/30': (-20, -15), 'BC-FABM 38/40': (-68, -13), 'BC-FABM 48/50': (8, 5)},
)

# 4) MRED vs PDP (zero-delay 100%-SAIF for unified 16b & 32b comparison)
dual_scatter(
    '4_mred_vs_pdp.png', '4. MRED vs. Zero-Delay Power-Delay Product (PDP, Lower-Left Is Better)',
    'PDP = Dynamic Power × Delay (pJ)', 'MRED (%, 1M pairs)',
    'PDP = Dynamic Power × Delay (pJ)', 'MRED (%, 1M pairs)',
    [(d[0], d[2] * d[3], d[5], d[7]) for d in D16],
    [(d[0], d[2] * d[3], d[4], d[6]) for d in D32],
    {'Exact': (7, 5), 'V1 F14': (-18, 10), 'V1 F16': (-38, -13), 'V1 F18': (8, 5),
     'V1 F20': (6, -10), 'BC-FABM 16/18': (-64, 9), 'BC-FABM 18/20': (-66, 8)},
    {'Exact': (6, 8), 'V1 F30': (-32, 10), 'V1 F40': (-10, 10), 'V1 F50': (8, -8),
     'BC-FABM 28/30': (-58, -15), 'BC-FABM 38/40': (-68, -13), 'BC-FABM 48/50': (8, 6)},
)

# 5) Delay vs LUT
dual_scatter(
    '5_delay_vs_lut.png', '5. Post-Route Delay vs. LUT Utilization (Lower-Left Is Better)',
    'CLB LUTs', 'Routed Delay (ns)',
    'CLB LUTs', 'Routed Delay (ns)',
    [(d[0], d[1], d[2], d[7]) for d in D16],
    [(d[0], d[1], d[2], d[6]) for d in D32],
    {'Exact': (-24, 9), 'V1 F14': (-10, 9), 'V1 F16': (-8, -14), 'V1 F18': (7, 6),
     'V1 F20': (6, -10), 'BC-FABM 16/18': (-16, 10), 'BC-FABM 18/20': (-66, -13)},
    {'Exact': (-28, 9), 'V1 F30': (-38, 8), 'V1 F40': (-42, 8), 'V1 F50': (-38, 8),
     'BC-FABM 28/30': (7, -10), 'BC-FABM 38/40': (8, 6), 'BC-FABM 48/50': (8, -10)},
)

# 6) Power vs Delay (16x16 zero-delay & SDF marked separately; here zero-delay 100%-SAIF for apples-to-apples width comparison)
dual_scatter(
    '6_power_vs_delay.png', '6. Zero-Delay Dynamic Power vs. Delay @ 100 MHz (Lower-Left Is Better)',
    'Routed Delay (ns)', 'Zero-Delay Dynamic Power (mW)',
    'Routed Delay (ns)', 'Zero-Delay Dynamic Power (mW)',
    [(d[0], d[2], d[3], d[7]) for d in D16],
    [(d[0], d[2], d[3], d[6]) for d in D32],
    {'Exact': (-24, -14), 'V1 F14': (-24, 8), 'V1 F16': (-38, 8), 'V1 F18': (7, 6),
     'V1 F20': (6, -12), 'BC-FABM 16/18': (6, -12), 'BC-FABM 18/20': (6, 8)},
    {'Exact': (-28, 8), 'V1 F30': (-30, 8), 'V1 F40': (-10, 9), 'V1 F50': (-28, 9),
     'BC-FABM 28/30': (-18, -14), 'BC-FABM 38/40': (7, -8), 'BC-FABM 48/50': (-48, -14)},
)

# 7) Application Quality Comparison (JPEG 2-D DCT + 41-tap FIR)
fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13.5, 4.5))
j_lbl = ['Exact', 'V1 F16', 'V1 F18', 'V1 F20', 'BC-FABM\n16/18', 'BC-FABM\n18/20']
j_mean = [37.345, 37.333, 37.188, 33.697, 37.332, 37.155]
j_edge = [40.735, 40.723, 40.606, 34.817, 40.719, 40.495]
jc = ['#333333', '#1f77b4', '#1f77b4', '#1f77b4', '#d62728', '#d62728']
xj = np.arange(len(j_lbl))
w = 0.37
ax1.bar(xj - w/2, j_mean, w, label='3-Image Mean', color=jc, edgecolor='black', linewidth=0.5)
ax1.bar(xj + w/2, j_edge, w, label='Geometric Edges', color=jc, alpha=0.55, edgecolor='black', linewidth=0.5, hatch='//')
for i, (m, e) in enumerate(zip(j_mean, j_edge)):
    ax1.text(i - w/2, m + 0.15, f'{m:.1f}', ha='center', va='bottom', fontsize=6.5)
    ax1.text(i + w/2, e + 0.15, f'{e:.1f}', ha='center', va='bottom', fontsize=6.5)
ax1.set_xticks(xj); ax1.set_xticklabels(j_lbl, rotation=22, ha='right', fontsize=8)
ax1.set_ylim(31.5, 44.6); ax1.set_ylabel('PSNR (dB)')
ax1.set_title('JPEG 8×8 2-D DCT (Q50)', fontsize=10, fontweight='bold')
ax1.grid(axis='y', alpha=0.3); ax1.legend(fontsize=7.3, loc='upper center', ncol=2)

f_lbl = ['Exact', 'V1 F16\n(a=x,b=h)', 'V1 F18\n(a=x,b=h)', 'V1 F20\n(a=x,b=h)', 'BC-FABM 16/18\n(a=h,b=x)', 'BC-FABM 18/20\n(a=h,b=x)']
f_sb = [57.55, 56.63, 49.88, 38.58, 55.42, 46.69]
f_mse = [0.0, 99.37, 1410.78, 32281.50, 211.34, 3054.37]
xf = np.arange(len(f_lbl))
ax2.bar(xf, f_sb, 0.58, color=jc, edgecolor='black', linewidth=0.5)
for i, v in enumerate(f_sb):
    import math
    vr = math.floor(v * 10.0 + 0.5) / 10.0
    ax2.text(i, v + 0.6, f'{vr:.1f}', ha='center', va='bottom', fontsize=7.5, fontweight='bold' if i >= 4 else 'normal')
ax2.set_xticks(xf); ax2.set_xticklabels(f_lbl, rotation=20, ha='right', fontsize=7.3)
ax2.set_ylim(30, 63); ax2.set_ylabel('Min Stopband Atten. (8–16 kHz, dB)')
ax2.set_title('41-Tap FIR Stopband Attenuation', fontsize=10, fontweight='bold')
ax2.grid(axis='y', alpha=0.3)

ax3.bar(range(5), f_mse[1:], 0.58, color=jc[1:], edgecolor='black', linewidth=0.5)
ax3.set_yscale('log')
for i, v in enumerate(f_mse[1:]):
    ax3.text(i, v * 1.18, f'{v:,.0f}', ha='center', va='bottom', fontsize=7.3, fontweight='bold' if i >= 3 else 'normal')
ax3.set_xticks(range(5)); ax3.set_xticklabels(f_lbl[1:], rotation=20, ha='right', fontsize=7.3)
ax3.set_ylim(50, 80000); ax3.set_ylabel('Output MSE vs Exact (log scale)')
ax3.set_title('41-Tap FIR Output MSE (Lower Is Better)', fontsize=10, fontweight='bold')
ax3.grid(axis='y', alpha=0.3, which='both')

fig.suptitle('7. Application Quality Comparison: Exact vs. V1 (FABM) vs. BC-FABM', fontsize=12, fontweight='bold', y=1.02)
plt.tight_layout()
plt.savefig(OUT / '7_application_quality_comparison.png', dpi=180, bbox_inches='tight')
plt.close()

print(f'Generated all 7 Stage 7 plots in {OUT}')
