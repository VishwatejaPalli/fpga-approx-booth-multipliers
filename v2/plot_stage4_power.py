#!/usr/bin/env python3
"""Generate Stage 4 plots:
  1) docs/figures/stage4_funcsim_vs_timesim_power.png
  2) docs/figures/stage4_mred_vs_dyn_power.png
  3) docs/figures/stage4_nmed_vs_total_power.png
"""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'docs' / 'figures'
FIG.mkdir(parents=True, exist_ok=True)

DATA = [
    # label, delay_ns, fs_dyn_mW, ts_dyn_mW, ts_clb_mW, ts_sig_mW, ts_tot_W, MRED_pct, NMED_2_31
    ('Exact 16x16',         3.821, 3.4, 6.1, 3.5, 2.6, 0.654, 0.0000, 0.0),
    ('V1 ABM F18',          3.553, 3.6, 5.6, 3.3, 2.3, 0.653, 0.4533, 6.186e-5),
    ('V1 ABM F20',          3.315, 3.3, 4.5, 2.8, 1.7, 0.652, 1.7027, 2.468e-4),
    ('BC-FABM (16/18, C8)', 3.465, 3.5, 5.6, 3.2, 2.4, 0.653, 0.2488, 2.834e-5),
    ('BC-FABM (18/20, C8)', 3.425, 3.3, 5.1, 3.1, 2.0, 0.653, 0.8413, 1.078e-4),
]

labels = [d[0] for d in DATA]
fs_p = np.array([d[2] for d in DATA])
ts_p = np.array([d[3] for d in DATA])
x = np.arange(len(labels))

# 1) Funcsim vs Timesim grouped bar
fig, ax = plt.subplots(figsize=(8.6, 4.6))
w = 0.36
b1 = ax.bar(x - w/2, fs_p, w, label='Zero-delay funcsim (100 MHz, 100% SAIF)', color='#4A90D9', edgecolor='#1F3B5C')
b2 = ax.bar(x + w/2, ts_p, w, label='SDF slow-corner timesim (glitch-aware, 100 MHz, 100% SAIF)', color='#E05A47', edgecolor='#7A2016')
for i, (f, t) in enumerate(zip(fs_p, ts_p)):
    ax.text(i - w/2, f + 0.08, f'{f:.1f}', ha='center', va='bottom', fontsize=8)
    ax.text(i + w/2, t + 0.08, f'{t:.1f}\n({t/f:.2f}x)', ha='center', va='bottom', fontsize=7.5, fontweight='bold')
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=9)
ax.set_ylabel('Dynamic Power (mW) @ 100 MHz')
ax.set_ylim(0, 7.6)
ax.set_title('16×16 Zero-Delay vs. SDF Glitch-Aware Dynamic Power (xcvu065-ffvc1517-3-e)')
ax.grid(axis='y', alpha=0.3)
ax.legend(fontsize=8.5, loc='upper right')
plt.tight_layout()
plt.savefig(FIG / 'stage4_funcsim_vs_timesim_power.png', dpi=180)
plt.close()

# 2) MRED vs Glitch-Aware Dynamic Power
fig, ax = plt.subplots(figsize=(7.6, 4.8))
colors = ['#333333', '#1f77b4', '#1f77b4', '#d62728', '#d62728']
markers = ['s', 'o', 'o', '^', '^']
offsets = [(8, -14), (10, 4), (-52, 10), (10, -14), (-88, -14)]
for (lbl, dly, fp, tp, clb, sig, tot, mred, nmed), c, mk, off in zip(DATA, colors, markers, offsets):
    ax.scatter(tp, mred, s=95, color=c, marker=mk, zorder=4, edgecolor='black', linewidth=0.6)
    ax.annotate(lbl, (tp, mred), xytext=off, textcoords='offset points', fontsize=8.5,
                fontweight='bold' if 'BC-FABM' in lbl else 'normal')
# Connect V1 and BC-FABM frontiers
ax.plot([4.5, 5.6], [1.7027, 0.4533], '--', color='#1f77b4', alpha=0.55, label='V1 (FABM) frontier')
ax.plot([5.1, 5.6], [0.8413, 0.2488], '-', color='#d62728', alpha=0.75, label='BC-FABM (Bias-Cancelled + CARRY8)')
ax.set_xlabel('Glitch-Aware Dynamic Power (mW, SDF timesim @ 100 MHz)')
ax.set_ylabel('MRED (%, 1M pairs)')
ax.set_title('MRED vs. Glitch-Aware Dynamic Power (Lower-Left Is Better)')
ax.set_xlim(4.2, 6.48); ax.set_ylim(-0.18, 1.95)
ax.grid(True, alpha=0.3); ax.legend(fontsize=8.5)
plt.tight_layout()
plt.savefig(FIG / 'stage4_mred_vs_dyn_power.png', dpi=180)
plt.close()

# 3) NMED vs Total On-Chip Power (mW)
fig, ax = plt.subplots(figsize=(7.6, 4.8))
tot_offs = {
    'Exact 16x16': (-26, 12),
    'V1 ABM F18': (-92, -6),
    'V1 ABM F20': (-26, 10),
    'BC-FABM (16/18, C8)': (12, -8),
    'BC-FABM (18/20, C8)': (12, -6),
}
for (lbl, dly, fp, tp, clb, sig, tot, mred, nmed), c, mk in zip(DATA, colors, markers):
    ax.scatter(tot * 1000.0, nmed * 1e4, s=95, color=c, marker=mk, zorder=4, edgecolor='black', linewidth=0.6)
    ax.annotate(f'{lbl}\n({tot:.3f} W)', (tot * 1000.0, nmed * 1e4), xytext=tot_offs[lbl],
                textcoords='offset points', fontsize=8, fontweight='bold' if 'BC-FABM' in lbl else 'normal')
ax.set_xlabel('Total On-Chip Power (mW = 648 mW Device Static + Glitch-Aware Dynamic)')
ax.set_ylabel('NMED × 10⁴  (MED / 2³¹, 1M pairs)')
ax.set_title('NMED vs. Total On-Chip Power (xcvu065 Static Floor = 648 mW)')
ax.set_xlim(651.5, 654.6); ax.set_ylim(-0.2, 2.95)
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(FIG / 'stage4_nmed_vs_total_power.png', dpi=180)
plt.close()
print('Generated 3 Stage 4 plots in', FIG)
