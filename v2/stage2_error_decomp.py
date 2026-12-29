#!/usr/bin/env python3
"""Fast chunked (100k) 1M error decomposition & train-fit compensation evaluation on V1 & V2C.
Uses the exact 1000x1000 V1 outer product (1,000,000 pairs) + v2_train_16bit_100k.txt weights.
"""
from pathlib import Path
import csv, sys, time
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'v1_baseline' / 'SCRIPTS'))
sys.path.insert(0, str(ROOT / 'v2'))
from analyze_v1_errors import signed_arr, bit
from run_v2_app_benchmarks import model_abm16_decoupled

STIM = ROOT / 'v1_baseline' / 'TESTBENCH' / 'fair_stimuli'
DATA_1M = ROOT / 'v1_raw_projects' / 'ABM_16x16_F18' / 'sim' / 'random_signed_16bit_numbers.txt'
OUT = ROOT / 'docs' / 'data'


def load_hex(path: Path):
    vecs = np.array([int(ln.strip(), 16) for ln in path.read_text().splitlines() if ln.strip()], dtype=np.uint64)
    au = ((vecs >> 16) & 0xFFFF).astype(np.int64)
    bu = (vecs & 0xFFFF).astype(np.int64)
    a_s = signed_arr(au, 16)
    b_s = signed_arr(bu, 16)
    return au, bu, a_s, b_s, a_s * b_s


def model_chunked(au, bu, spec, chunk=50000):
    out = np.empty(len(au), dtype=np.int64)
    for s in range(0, len(au), chunk):
        e = min(s + chunk, len(au))
        out[s:e] = model_abm16_decoupled(au[s:e], bu[s:e], *spec)
    return out


def booth_cnt(bu, fr8):
    cnt = np.zeros(len(bu), dtype=np.int64)
    for off in (4, 7, 10, 13):
        if fr8 > off:
            win = (bit(bu, off + 2) << 3) | (bit(bu, off + 1) << 2) | (bit(bu, off) << 1) | bit(bu, off - 1)
            cnt += ((win == 1) | (win == 14)).astype(np.int64)
    return cnt


def stats_line(e, ex):
    ae = np.abs(e)
    nz = ex != 0
    red = ae[nz] / np.abs(ex[nz])
    return (
        float(np.mean(ae)),
        float(np.std(e)),
        float(np.mean(e)),
        float(np.mean(red) * 100.0),
        float(np.mean(red <= 0.02) * 100.0),
        int(np.max(ae)),
    )


def main():
    t0 = time.time()
    vals = np.array([int(ln.strip(), 2) for ln in DATA_1M.read_text().splitlines() if ln.strip()], dtype=np.int64)
    au_1m = np.repeat(vals, len(vals))
    bu_1m = np.tile(vals, len(vals))
    as_1m = signed_arr(au_1m, 16)
    bs_1m = signed_arr(bu_1m, 16)
    ex_1m = as_1m * bs_1m
    print(f'Loaded V1 1M outer-product: N={len(au_1m)} ({time.time()-t0:.1f}s)', flush=True)

    # 1) Component Error Decomposition on 1M
    cache_p = {}
    decomp_rows = []
    print('\n=== Component Error Decomposition (1M pairs) ===', flush=True)
    specs = [
        ('PPG=exact, PPA=exact (App_r16 only)',     (0,  0,  0)),
        ('PPG only: F_r8=16, F_s1=0,  F_s2=0',      (16, 0,  0)),
        ('PPG only: F_r8=18, F_s1=0,  F_s2=0',      (18, 0,  0)),
        ('PPG only: F_r8=20, F_s1=0,  F_s2=0',      (20, 0,  0)),
        ('PPA only: F_r8=0,  F_s1=18, F_s2=18',     (0,  18, 18)),
        ('PPA only: F_r8=0,  F_s1=20, F_s2=20',     (0,  20, 20)),
        ('V1_F18:   F_r8=18, F_s1=18, F_s2=18',     (18, 18, 18)),
        ('V1_F20:   F_r8=20, F_s1=20, F_s2=20',     (20, 20, 20)),
        ('V2C_16_18: F_r8=16, F_s1=18, F_s2=18',    (16, 18, 18)),
        ('V2C_18_20: F_r8=18, F_s1=20, F_s2=20',    (18, 20, 20)),
        ('Step1 only: F_r8=18, F_s1=20, F_s2=0',    (18, 20, 0)),
        ('Step2 only: F_r8=18, F_s1=0,  F_s2=20',   (18, 0,  20)),
    ]
    for label, spec in specs:
        ts = time.time()
        p = model_chunked(au_1m, bu_1m, spec)
        cache_p[spec] = p
        med, sd, bias, mred, pred, mx = stats_line(p - ex_1m, ex_1m)
        print(f'  [{time.time()-ts:4.1f}s] {label:38s} | MED={med:9.1f} | sd={sd:9.1f} | bias={bias:+10.1f} | MRED={mred:6.4f}% | PRED={pred:6.2f}% | max={mx:8d}', flush=True)
        decomp_rows.append({
            'config': label, 'F_r8': spec[0], 'F_s1': spec[1], 'F_s2': spec[2],
            'MED': round(med, 2), 'NMED_2_31': med / (1 << 31),
            'sigma': round(sd, 2), 'mean_signed_bias': round(bias, 2),
            'MRED_pct': round(mred, 4), 'PRED_le_2pct': round(pred, 4), 'max_abs': mx,
        })
    with (OUT / 'stage2_error_decomposition_1M.csv').open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(decomp_rows[0].keys()))
        wr.writeheader(); wr.writerows(decomp_rows)

    # 2) Train-fit weights evaluated on full 1M set (zero leakage!)
    au_tr, bu_tr, as_tr, bs_tr, ex_tr = load_hex(STIM / 'v2_train_16bit_100k.txt')
    quad_tr = ((as_tr < 0).astype(np.int64) << 1) | (bs_tr < 0).astype(np.int64)
    quad_1m = ((as_1m < 0).astype(np.int64) << 1) | (bs_1m < 0).astype(np.int64)
    print('\n=== Compensation Methods Evaluated on Full 1M Set (weights fit ONLY on 100k train) ===', flush=True)
    eval_rows = []
    for name, spec in [('V1_F18', (18, 18, 18)), ('V1_F20', (20, 20, 20)),
                       ('V2C_16_18_C8', (16, 18, 18)), ('V2C_18_20_C8', (18, 20, 20))]:
        fr8 = spec[0]
        p_tr = model_chunked(au_tr, bu_tr, spec)
        e_tr = p_tr - ex_tr
        c_mean = int(round(-np.mean(e_tr)))
        cnt_tr = booth_cnt(bu_tr, fr8).astype(np.float64)
        w_sh = float(np.sum(cnt_tr * (-e_tr)) / max(np.sum(cnt_tr ** 2), 1.0))
        c_quad = np.array([int(round(-np.mean(e_tr[quad_tr == q]))) for q in range(4)], dtype=np.int64)
        w_half = 1 << (fr8 - 1)

        p_1m = cache_p[spec]
        cnt_1m = booth_cnt(bu_1m, fr8)
        print(f'\n--- {name} (c_mean={c_mean:+d}, w_shared={w_sh:+.1f}, w_exact_half={w_half:+d}) ---', flush=True)
        for mname, pc in [
            ('Baseline', p_1m),
            ('ExpA1: Const mean', p_1m + c_mean),
            ('ExpB: Sign-quad', p_1m + c_quad[quad_1m]),
            ('ExpC1: Booth w*cnt', p_1m + np.rint(w_sh * cnt_1m).astype(np.int64)),
            ('ExpD1: Booth 0.5*2^Fr8*cnt', p_1m + w_half * cnt_1m),
        ]:
            med, sd, bias, mred, pred, mx = stats_line(pc - ex_1m, ex_1m)
            print(f'  {mname:28s} | MED={med:9.1f} | sd={sd:9.1f} | bias={bias:+10.1f} | MRED={mred:6.4f}% | PRED={pred:6.2f}% | max={mx:8d}', flush=True)
            eval_rows.append({
                'arch': name, 'method': mname, 'MED': round(med, 2),
                'NMED_2_31': med / (1 << 31), 'sigma': round(sd, 2),
                'mean_signed_bias': round(bias, 2), 'MRED_pct': round(mred, 4),
                'PRED_le_2pct': round(pred, 4), 'max_abs': mx,
            })
    with (OUT / 'stage2_compensation_eval_1M.csv').open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(eval_rows[0].keys()))
        wr.writeheader(); wr.writerows(eval_rows)

    # 3) Per-row Booth code mean error on V2C_18_20 (1M) for PP1..PP4
    e_v2c = cache_p[(18, 20, 20)] - ex_1m
    b_rows = []
    print('\n=== V2C_18_20 Mean Error by Booth Window (PP4, off=13, 1M pairs) ===', flush=True)
    for off, pname in [(4, 'PP1'), (7, 'PP2'), (10, 'PP3'), (13, 'PP4')]:
        win = (bit(bu_1m, off + 2) << 3) | (bit(bu_1m, off + 1) << 2) | (bit(bu_1m, off) << 1) | bit(bu_1m, off - 1)
        for code in range(16):
            mask = win == code
            cnt_c = int(np.sum(mask))
            me = float(np.mean(e_v2c[mask])) if cnt_c else 0.0
            mae = float(np.mean(np.abs(e_v2c[mask]))) if cnt_c else 0.0
            b_rows.append({'PP': pname, 'code_bin': f'{code:04b}', 'count': cnt_c,
                           'mean_err': round(me, 1), 'MED': round(mae, 1)})
            if pname == 'PP4':
                print(f'  {pname} {code:04b}: count={cnt_c:6d} | mean_err={me:+10.1f} | MED={mae:9.1f}', flush=True)
    with (OUT / 'stage2_booth_code_v2c_18_20.csv').open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(b_rows[0].keys()))
        wr.writeheader(); wr.writerows(b_rows)
    print(f'\nDONE in {time.time()-t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
