#!/usr/bin/env python3
"""Decode Type-A* LUT6 INIT_PROP_STAR and test whether carry-error absorption or an alternative 1-LUT6 PPA beats Type-A*."""
import numpy as np

INIT_PROP_STAR = 0x1FF8F81FF81F1FF8
INIT_PROP_EX = 0x17E8E817E81717E8
INIT_GEN_EX = 0xE80000E800E8E800

print("=== Truth table diff: Type-A* (gen*=I2) vs Exact Type-A ===")
# Inputs: I0=a_{j-1}, I1=b_{j-1}, I2=c_{j-1}, I3=a_j, I4=b_j, I5=c_j
# Wait: weight of (sum_j + 2*cout_j) vs (a_j + b_j + c_j + maj(a_{j-1},b_{j-1},c_{j-1}))
errs_0 = []
errs_1 = []
for cin in (0, 1):
    e_list = []
    for idx in range(64):
        i0 = (idx >> 0) & 1; i1 = (idx >> 1) & 1; i2 = (idx >> 2) & 1
        i3 = (idx >> 3) & 1; i4 = (idx >> 4) & 1; i5 = (idx >> 5) & 1
        # Exact 3-2 + carry chain slice outputs:
        s_ex_j = i3 ^ i4 ^ i5
        c_ex_prev = (i0 & i1) | (i1 & i2) | (i0 & i2)
        p_ex = (INIT_PROP_EX >> idx) & 1
        g_ex = (INIT_GEN_EX >> idx) & 1
        p_st = (INIT_PROP_STAR >> idx) & 1
        g_st = i2
        # Carry chain: out_bit = p ^ cin; cout = cin if p else g
        out_ex = p_ex ^ cin
        co_ex = cin if p_ex else g_ex
        out_st = p_st ^ cin
        co_st = cin if p_st else g_st
        # Local error (weight 1 for out, weight 2 for cout)
        e = (out_st + 2 * co_st) - (out_ex + 2 * co_ex)
        e_list.append(e)
    vals, cnts = np.unique(e_list, return_counts=True)
    print(f"  cin={cin}: error dist (val: count) = {dict(zip(vals.tolist(), cnts.tolist()))}, mean={np.mean(e_list):+.4f}, MAE={np.mean(np.abs(e_list)):.4f}")

# Check exact sum_j ^ c_ex_prev vs p_st
print("\nVerify if p_st[idx] tries to cancel g_st error:")
mismatch = 0
for idx in range(64):
    i0 = (idx >> 0) & 1; i1 = (idx >> 1) & 1; i2 = (idx >> 2) & 1
    p_ex = (INIT_PROP_EX >> idx) & 1
    g_ex = (INIT_GEN_EX >> idx) & 1
    p_st = (INIT_PROP_STAR >> idx) & 1
    if p_st != p_ex:
        mismatch += 1
print(f"  p_st != p_ex in {mismatch}/64 truth table entries")
# Optimal 1-LUT6 prop* (minimizing MAE of out + 2*cout assuming uniform inputs & P(cin=1)=0.5, with g_st=i2)
# Compare p_st against minimizing |e| for cin in {0,1}
opt_p = 0
opt_mae = 0
cur_mae = 0
for idx in range(64):
    i2 = (idx >> 2) & 1
    p_ex = (INIT_PROP_EX >> idx) & 1
    g_ex = (INIT_GEN_EX >> idx) & 1
    p_st = (INIT_PROP_STAR >> idx) & 1
    def cost(p_val):
        tot = 0
        for cin in (0, 1):
            e = ((p_val ^ cin) + 2 * (cin if p_val else i2)) - ((p_ex ^ cin) + 2 * (cin if p_ex else g_ex))
            tot += abs(e)
        return tot
    c0, c1 = cost(0), cost(1)
    best_p = 0 if c0 <= c1 else 1
    opt_p |= (best_p << idx)
    opt_mae += min(c0, c1)
    cur_mae += cost(p_st)
print(f"  current Type-A* MAE_sum={cur_mae}/128 ({cur_mae/128:.4f}) | optimal_p MAE_sum={opt_mae}/128 ({opt_mae/128:.4f})")
print(f"  INIT_OPT_PROP_STAR = 0x{opt_p:016X} (diff from INIT_PROP_STAR: {bin(opt_p ^ INIT_PROP_STAR).count('1')} bits)")
