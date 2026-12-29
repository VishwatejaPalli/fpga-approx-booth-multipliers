#!/usr/bin/env python3
"""Compute signed approximate-multiplier accuracy metrics from sim_results.csv.
Input CSV columns are hexadecimal A,B,approx_product bit patterns emitted by %h.
"""
import csv, sys, math
from pathlib import Path

if len(sys.argv) not in (4, 5):
    raise SystemExit('Usage: calculate_metrics.py WIDTH INPUT.csv OUTPUT.csv [EXPECTED_SAMPLES]')
n = int(sys.argv[1]); infile = Path(sys.argv[2]); outfile = Path(sys.argv[3])
expected_samples = int(sys.argv[4]) if len(sys.argv) == 5 else 1000000
w = 2*n

def signed(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v & (1 << (bits-1)) else v

count = exact = zero_ref = pred_count = rel_count = 0
sum_abs = sum_sq = sum_signed = sum_rel = 0.0
max_abs = max_rel = 0
with infile.open(newline='') as f:
    for line_no, row in enumerate(csv.reader(f), 1):
        if not row:
            continue
        if len(row) != 3:
            raise SystemExit(f'ERROR: malformed CSV row {line_no}: {row}')
        try:
            a = int(row[0], 16); b = int(row[1], 16)
            approx = signed(int(row[2], 16), w)
        except ValueError as e:
            raise SystemExit(f'ERROR: invalid hex/X/Z value at row {line_no}: {row}') from e
        ref = signed(a, n) * signed(b, n)
        delta = approx - ref
        err = abs(delta)
        count += 1
        sum_abs += err; sum_sq += err*err; sum_signed += delta
        max_abs = max(max_abs, err)
        if err == 0: exact += 1
        if ref == 0:
            zero_ref += 1
        else:
            rel = err / abs(ref)
            sum_rel += rel; rel_count += 1
            max_rel = max(max_rel, rel)
            if rel > 0.02: pred_count += 1
if count == 0:
    raise SystemExit('ERROR: no valid simulation rows found')
if count != expected_samples:
    raise SystemExit(f'ERROR: incomplete simulation: expected {expected_samples} samples, got {count}')
mae = sum_abs/count
nmed = mae/(2**(2*n-2))
nmed_2n1 = mae/(2**(2*n-1))
mred = sum_rel/rel_count if rel_count else 0.0
pred_gt2 = 100.0*pred_count/rel_count if rel_count else 0.0
row = {
 'width': f'{n}x{n}', 'samples_expected': expected_samples, 'samples': count, 'simulation_status': 'PASS',
 'exact_matches': exact,
 'accuracy_pct': 100.0*exact/count,
 'error_probability_pct': 100.0*(count-exact)/count,
 'MAE': mae, 'MED_mean_error_distance': mae,
 'MSE': sum_sq/count, 'RMSE': math.sqrt(sum_sq/count),
 'mean_signed_error': sum_signed/count, 'NMED': nmed, 'NMED_2_2n_minus_1': nmed_2n1,
 'MRED_nonzero_reference': mred, 'MRED_pct': 100.0*mred,
 'PRED_gt_2pct_nonzero_reference_pct': pred_gt2,
 'PRED_le_2pct_nonzero_reference_pct': 100.0 - pred_gt2 if rel_count else 0.0,
 'relative_error_samples': rel_count, 'zero_reference_samples': zero_ref,
 'max_absolute_error': max_abs, 'max_relative_error_nonzero_reference': max_rel,
 'normalization_NMED': 2**(2*n-2),
}
outfile.parent.mkdir(parents=True, exist_ok=True)
with outfile.open('w', newline='') as f:
    wr=csv.DictWriter(f, fieldnames=list(row)); wr.writeheader(); wr.writerow(row)
print(f'Accuracy metrics written: {outfile} ({count} samples)')
