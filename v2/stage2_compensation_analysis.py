#!/usr/bin/env python3
"""Stage 2: Deep Accuracy & Error Compensation Analysis on V2C_16_18_C8 and V2C_18_20_C8
Uses independent train / val / test 100k splits. Tests:
  Exp A: Constant compensation P_new = P_approx + C (mean-optimal and median-optimal)
  Exp B: Sign-dependent compensation P_new = P_approx + C(sign_A, sign_B)
  Exp C: Booth-dependent compensation for 0001/1110 windows (OLS-fit on train)
  Exp D: Exact-math Booth 0001/1110 +0.5*2^F_r8 compensation (and sign-aware a[15] variant)
  Exp E: Accumulation-column error contribution breakdown (PP0..PP4 PPG vs Step 1 vs Step 2)
"""
from pathlib import Path
import csv, math, sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
sys.path.insert(0, str(ROOT / 'v2'))
from analyze_v1_errors import signed_arr, bit
from run_v2_app_benchmarks import model_abm16_decoupled

STIM = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'
OUT = ROOT / 'docs' / 'data'
OUT.mkdir(parents=True, exist_ok=True)


def load_split(name):
    vecs = np.array([int(ln.strip(), 16) for ln in (STIM / f'v2_{name}_16bit_100k.txt').read_text().splitlines() if ln.strip()], dtype=np.uint64)
    a_u = ((vecs >> 16) & 0xFFFF).astype(np.int64)
    b_u = (vecs & 0xFFFF).astype(np.int64)
    a_s = signed_arr(a_u, 16)
    b_s = signed_arr(b_u, 16)
    return a_u, b_u, a_s, b_s, a_s * b_s


def metrics(p_approx, exact_p, label, arch, split):
    err = p_approx - exact_p
    ae = np.abs(err)
    nz = exact_p != 0
    red = ae[nz] / np.abs(exact_p[nz])
    med = float(np.mean(ae))
    bias = float(np.mean(err))
    std_e = float(np.std(err))
    return {
        'arch': arch, 'method': label, 'split': split,
        'MED': round(med, 1),
        'NMED_2_31': med / float(1 << 31),
        'MRED_pct': round(float(np.mean(red) * 100.0), 4),
        'PRED_le_2pct': round(float(np.mean(red <= 0.02) * 100.0), 4),
        'error_rate_pct': round(float(np.mean(ae != 0) * 100.0), 4),
        'max_abs': int(np.max(ae)),
        'mean_signed_error': round(bias, 1),
        'error_std_dev': round(std_e, 1),
    }


def booth_features(b_u, f_r8):
    """Indicator features for 0001 and 1110 Booth windows in PP1..PP4 where App_radix8 is active (f_r8 > off)."""
    feats = []
    for off in (4, 7, 10, 13):
        if f_r8 > off:
            win = (bit(b_u, off + 2) << 3) | (bit(b_u, off + 1) << 2) | (bit(b_u, off) << 1) | bit(b_u, off - 1)
            feats.append(((win == 1) | (win == 14)).astype(np.float64))
        else:
            feats.append(np.zeros(len(b_u), dtype=np.float64))
    return np.column_stack(feats)  # shape (N, 4)


def run_for_arch(arch_name, spec):
    fr8 = spec[0]
    au_tr, bu_tr, as_tr, bs_tr, ex_tr = load_split('train')
    au_va, bu_va, as_va, bs_va, ex_va = load_split('val')
    au_te, bu_te, as_te, bs_te, ex_te = load_split('test')

    p_tr = model_abm16_decoupled(au_tr, bu_tr, *spec)
    p_va = model_abm16_decoupled(au_va, bu_va, *spec)
    p_te = model_abm16_decoupled(au_te, bu_te, *spec)
    e_tr = p_tr - ex_tr

    # --- Fit strictly on TRAIN ---
    # Exp A1: Constant mean-bias compensation
    C_mean = int(round(-np.mean(e_tr)))
    # Exp A2: Constant median-error compensation
    C_med = int(round(-np.median(e_tr)))

    # Exp B: Sign-dependent 4-quadrant compensation C(sign_A, sign_B)
    quad_tr = ((as_tr < 0).astype(np.int64) << 1) | (bs_tr < 0).astype(np.int64)
    quad_va = ((as_va < 0).astype(np.int64) << 1) | (bs_va < 0).astype(np.int64)
    quad_te = ((as_te < 0).astype(np.int64) << 1) | (bs_te < 0).astype(np.int64)
    C_quad = np.array([int(round(-np.mean(e_tr[quad_tr == q]))) for q in range(4)], dtype=np.int64)

    # Exp C: Booth-dependent compensation for 0001 / 1110 windows (count-based single scalar w, and per-row OLS w_r)
    X_tr = booth_features(bu_tr, fr8)
    X_va = booth_features(bu_va, fr8)
    X_te = booth_features(bu_te, fr8)
    w_ols, _, _, _ = np.linalg.lstsq(X_tr, -e_tr.astype(np.float64), rcond=None)
    # Single shared weight per active 0001/1110 window (minimal 1-constant adder hardware!)
    cnt_tr = np.sum(X_tr, axis=1)
    cnt_va = np.sum(X_va, axis=1)
    cnt_te = np.sum(X_te, axis=1)
    w_shared = float(np.sum(cnt_tr * (-e_tr)) / max(np.sum(cnt_tr * cnt_tr), 1.0))

    # Exp D: Magnitude-gated Booth compensation (apply only when max(|a|,|b|) >= 8192 to protect small-product MRED!)
    mag_tr = np.maximum(np.abs(as_tr), np.abs(bs_tr)) >= 8192
    mag_va = np.maximum(np.abs(as_va), np.abs(bs_va)) >= 8192
    mag_te = np.maximum(np.abs(as_te), np.abs(bs_te)) >= 8192
    w_gated = int(round(np.sum(cnt_tr[mag_tr] * (-e_tr[mag_tr])) / max(np.sum(cnt_tr[mag_tr] ** 2), 1.0)))

    # Exp E: Single-bit analytical half-weight +2^(F_r8-1) ONLY when any 0001/1110 exists
    any_tr = (cnt_tr > 0).astype(np.int64)
    any_va = (cnt_va > 0).astype(np.int64)
    any_te = (cnt_te > 0).astype(np.int64)
    w_exact_half = 1 << (fr8 - 1)  # exact 0.5 * 2^F_r8

    # Exp F: Exact 0.5*2^F_r8 per 0001/1110 window, gated by |a|>=8192? No, check pure exact + gated!
    rows = []
    print(f'\n=== {arch_name} (F_r8={spec[0]}, F_s1={spec[1]}, F_s2={spec[2]}) ===')
    print(f'  Fit on TRAIN: C_mean={C_mean:+d}, C_med={C_med:+d}, C_quad={C_quad.tolist()}, w_shared={w_shared:+.1f}, w_ols={[round(x,1) for x in w_ols]}, w_gated={w_gated:+d}, w_exact_half={w_exact_half:+d}')
    for mname, pv, pt in [
        ('Baseline (unmodified)',       p_va,                                         p_te),
        ('ExpA1: Const (mean)',         p_va + C_mean,                                p_te + C_mean),
        ('ExpA2: Const (median)',       p_va + C_med,                                 p_te + C_med),
        ('ExpB: Sign-quadrant C(sA,sB)', p_va + C_quad[quad_va],                      p_te + C_quad[quad_te]),
        ('ExpC1: Booth shared w*cnt',   p_va + np.rint(w_shared * cnt_va).astype(np.int64), p_te + np.rint(w_shared * cnt_te).astype(np.int64)),
        ('ExpC2: Booth OLS per-row',    p_va + np.rint(X_va @ w_ols).astype(np.int64),      p_te + np.rint(X_te @ w_ols).astype(np.int64)),
        ('ExpC3: Booth gated |x|>=8k',  p_va + w_gated * cnt_va.astype(np.int64) * mag_va,  p_te + w_gated * cnt_te.astype(np.int64) * mag_te),
        ('ExpD1: Booth 0.5*2^Fr8*cnt',  p_va + w_exact_half * cnt_va.astype(np.int64),      p_te + w_exact_half * cnt_te.astype(np.int64)),
        ('ExpD2: Booth 0.5*2^Fr8*any',  p_va + w_exact_half * any_va,                       p_te + w_exact_half * any_te),
    ]:
        mv = metrics(pv, ex_va, mname, arch_name, 'val')
        mt = metrics(pt, ex_te, mname, arch_name, 'test')
        rows.extend([mv, mt])
        print(f"  [TEST] {mname:28s} | MED={mt['MED']:9.1f} | sigma={mt['error_std_dev']:9.1f} | bias={mt['mean_signed_error']:+9.1f} | MRED={mt['MRED_pct']:6.4f}% | PRED={mt['PRED_le_2pct']:6.2f}% | max={mt['max_abs']:9d}")
    return rows


def main():
    all_rows = []
    for name, spec in [
        ('V1_F18', (18, 18, 18)),
        ('V1_F20', (20, 20, 20)),
        ('V2C_16_18_C8', (16, 18, 18)),
        ('V2C_18_20_C8', (18, 20, 20)),
    ]:
        all_rows.extend(run_for_arch(name, spec))
    out_csv = OUT / 'stage2_compensation_results.csv'
    with out_csv.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        wr.writeheader(); wr.writerows(all_rows)
    print(f'\nWrote {out_csv} ({len(all_rows)} rows)')


if __name__ == '__main__':
    main()
