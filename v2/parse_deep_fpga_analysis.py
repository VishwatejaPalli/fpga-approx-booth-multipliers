#!/usr/bin/env python3
"""Parse all native Vivado 2026.1 deep FPGA analysis reports into clean CSVs."""
import csv, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'v2' / 'RESULTS' / 'deep_vivado_analysis'

DESIGNS = [
    'Exact_16x16', 'ABM_16x16_F18', 'ABM_16x16_F20',
    'V2C_16x16_Fr8_16_Fp_18_C8', 'V2C_16x16_Fr8_18_Fp_20_C8', 'A2_16x16_F18_CARRY8',
    'Exact_32x32', 'ABM_32x32_F30', 'V2C_32x32_Fr8_28_Fp_30_C8',
    'ABM_32x32_F40', 'V2C_32x32_Fr8_38_Fp_40_C8',
    'ABM_32x32_F50', 'V2C_32x32_Fr8_48_Fp_50_C8',
]


def grab(pat, text, default='NOT_REPORTED', cast=None):
    m = re.search(pat, text, re.S)
    if not m:
        return default
    v = m.group(1).strip()
    return cast(v) if cast else v


def parse_drc_meth(path: Path):
    if not path.exists():
        return 'MISSING', 'MISSING', 'MISSING'
    t = path.read_text(errors='ignore')
    errs = len(re.findall(r'\|\s*Error\s*\|', t))
    cwarns = len(re.findall(r'\|\s*Critical Warning\s*\|', t))
    warns = len(re.findall(r'\|\s*Warning\s*\|', t))
    lutlp = 'YES' if 'LUTLP' in t else 'NO'
    return errs, cwarns, f'{warns} (LUTLP:{lutlp})'


def parse_carry_chains(path: Path):
    if not path.exists():
        return 'NOT_REPORTED', 'NOT_REPORTED', 'NOT_REPORTED'
    t = path.read_text(errors='ignore')
    m_sum = re.search(r'Carry Chains Count.*?\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([0-9.]+%)', t, re.S)
    m_max = re.search(r'Height \(CLBs\).*?\|\s*\S+\s*\|\s*(\d+)\s*\|', t, re.S)
    cnt = int(m_sum.group(1)) if m_sum else 'NOT_REPORTED'
    avg = int(m_sum.group(2)) if m_sum else 'NOT_REPORTED'
    mx = int(m_max.group(1)) if m_max else 'NOT_REPORTED'
    return cnt, mx, avg


def parse_high_fanout(path: Path):
    if not path.exists():
        return 'MISSING', 'MISSING'
    t = path.read_text(errors='ignore')
    m = re.search(r'^\|\s*(\S+)\s*\|\s*(\d+)\s*\|', t, re.M)
    if not m:
        return 'PARSE_CHECK', 'PARSE_CHECK'
    return m.group(1), int(m.group(2))


def parse_design_analysis(path: Path):
    if not path.exists():
        return 'MISSING', 'MISSING', 'MISSING'
    t = path.read_text(errors='ignore')
    # Parse Logic Level Distribution header + data row
    m_sec = re.search(r'1\. Logic Level Distribution.*?^\|\s*End Point Clock\s*\|(.*?)$\n\+[-+]+\+\n^\|\s*\([^)]+\)\s*\|(.*?)$', t, re.S | re.M)
    ll_max = 'NOT_REPORTED'
    ll_dist = 'NOT_REPORTED'
    if m_sec:
        hdrs = [h.strip() for h in m_sec.group(1).strip('|').split('|')][1:]
        vals = [v.strip() for v in m_sec.group(2).strip('|').split('|')][1:]
        pairs = [f'LL{h}:{v}' for h, v in zip(hdrs, vals) if v not in ('0', '')]
        ll_max = int(hdrs[-1]) if hdrs and hdrs[-1].isdigit() else 'N/A'
        ll_dist = ' '.join(pairs)
    return ll_max, ll_dist, 'N/A_NO_SUBBLOCK_MIN'


def parse_route_status(path: Path):
    if not path.exists():
        return 'MISSING', 'MISSING', 'MISSING'
    t = path.read_text(errors='ignore')
    routed = grab(r'# of fully routed nets[.\s]*:\s*(\d+)', t, cast=int)
    routable = grab(r'# of routable nets[.\s]*:\s*(\d+)', t, cast=int)
    errs = grab(r'# of nets with routing errors[.\s]*:\s*(\d+)', t, cast=int)
    unrouted = (routable - routed) if (isinstance(routable, int) and isinstance(routed, int)) else 'NOT_REPORTED'
    return routed, unrouted, errs


def parse_qor(path: Path):
    if not path.exists():
        return 'MISSING'
    t = path.read_text(errors='ignore')
    return grab(r'Assessment Score\s*[:|]\s*(\d+)', t, default=grab(r'Overall\s*\|\s*(\d+)', t))


def parse_hier_power(name: str, path: Path):
    if not path.exists():
        return []
    t = path.read_text(errors='ignore')
    rows = []
    in_hier = False
    seen_header = False
    for ln in t.splitlines():
        if not in_hier:
            if ln.startswith('| Name') and 'Signal (W)' in ln and 'Logic (W)' in ln:
                in_hier = True
                seen_header = True
            continue
        if ln.startswith('+---'):
            if seen_header and rows:
                break
            continue
        if not ln.startswith('|'):
            if rows:
                break
            continue
        parts = [p.strip() for p in ln.strip('|').split('|')]
        if len(parts) >= 8 and parts[0] not in ('Name', ''):
            raw_name = ln.split('|')[1]
            depth = (len(raw_name) - len(raw_name.lstrip(' '))) // 2
            if depth <= 2:
                def to_mw(s):
                    m = re.search(r'<?([0-9.]+)', s)
                    return round(float(m.group(1)) * 100.0, 2) if m else 0.0
                rows.append({
                    'design': name,
                    'depth': depth,
                    'module': parts[0],
                    'dyn_mW_100mhz': to_mw(parts[1]),
                    'signal_nets': int(parts[4]) if parts[4].isdigit() else 0,
                    'signal_mW_100mhz': to_mw(parts[5]),
                    'logic_cells': int(parts[6]) if parts[6].isdigit() else 0,
                    'logic_mW_100mhz': to_mw(parts[7]),
                })
    return rows


def main():
    summary = []
    hier_rows = []
    for name in DESIGNS:
        d = BASE / name
        if not d.exists():
            print(f'WARN: missing dir {d}')
            continue
        routed, unrouted, r_errs = parse_route_status(d / 'route_status.rpt')
        d_err, d_cw, d_w = parse_drc_meth(d / 'drc.rpt')
        m_err, m_cw, m_w = parse_drc_meth(d / 'methodology.rpt')
        cc_cnt, cc_max, cc_avg = parse_carry_chains(d / 'carry_chains.rpt')
        fo_net, fo_val = parse_high_fanout(d / 'high_fanout.rpt')
        ll_max, ll_dist, _ = parse_design_analysis(d / 'design_analysis.rpt')
        qor = parse_qor(d / 'qor_assessment.rpt')
        hp = parse_hier_power(name, d / 'power_hier_sdf_10x.rpt')
        hier_rows.extend(hp)
        summary.append({
            'design': name,
            'routed_nets': routed,
            'unrouted_nets': unrouted,
            'route_errors': r_errs,
            'drc_err': d_err,
            'drc_cwarn': d_cw,
            'drc_warn_lutlp': d_w,
            'meth_err': m_err,
            'meth_cwarn': m_cw,
            'meth_warn': m_w,
            'carry_chains': cc_cnt,
            'carry_max_len': cc_max,
            'carry_avg_len': cc_avg,
            'top_fo_net': fo_net,
            'top_fo': fo_val,
            'll_max_top64': ll_max,
            'll_dist_top64': ll_dist,
            'qor_score': qor,
            'has_sdf_hier_pwr': 'YES' if hp else 'NO',
        })
        print(f'[{name:26s}] routed={routed} unrt={unrouted} err={r_errs} | DRC={d_err}e/{d_cw}cw {d_w} | CC={cc_cnt}(max={cc_max},avg={cc_avg}) | FO={fo_net}({fo_val}) | LLmax={ll_max} | QoR={qor}')

    out_sum = BASE / 'deep_vivado_fpga_summary.csv'
    with out_sum.open('w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        wr.writeheader()
        wr.writerows(summary)
    print(f'\nWrote {out_sum} ({len(summary)} rows)')

    if hier_rows:
        out_hp = BASE / 'sdf_hier_power_breakdown.csv'
        with out_hp.open('w', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=list(hier_rows[0].keys()))
            wr.writeheader()
            wr.writerows(hier_rows)
        print(f'Wrote {out_hp} ({len(hier_rows)} rows)')


if __name__ == '__main__':
    main()
