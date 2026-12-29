#!/usr/bin/env python3
"""Aggregate the seven independent Vivado runs into CSV/XLSX and plots.
Only values found in project outputs are populated; unavailable data stays blank.
"""
from pathlib import Path
import csv, re, math
ROOT=Path(__file__).resolve().parent
PROJECTS=[('ABM_16x16_F14',16,14),('ABM_16x16_F16',16,16),('ABM_16x16_F18',16,18),('ABM_16x16_F20',16,20),('ABM_32x32_F30',32,30),('ABM_32x32_F40',32,40),('ABM_32x32_F50',32,50)]
OUT=ROOT/'summary'; OUT.mkdir(exist_ok=True)

def read_one_csv(path):
    if not path.exists(): return {}
    with path.open(newline='') as f:
        rows=list(csv.DictReader(f))
    return rows[0] if rows else {}

def report_text(project, suffix):
    files=sorted((project/'reports').glob(f'*{suffix}*.rpt'))
    if not files:
        return False, ''
    return True, '\n'.join(x.read_text(errors='ignore') for x in files)

def parse_metric(pattern, has_files, text, cast=float):
    if not has_files or not text.strip():
        return 'NOT_RUN'
    m=re.search(pattern,text,re.I|re.M)
    if not m: return 'PARSE_ERROR'
    try: return cast(m.group(1).replace(',',''))
    except Exception: return 'PARSE_ERROR'

def parse_io_timing(has_files, text):
    if not has_files or not text.strip():
        return ('NOT_RUN', 'NOT_RUN', 'NOT_RUN')
    m=re.search(r'Data Path Delay\s*:\s*([0-9.]+)\s*ns\s*\(\s*logic\s+([0-9.]+)\s*ns\s*\([^)]*\)\s*,?\s*route\s+([0-9.]+)\s*ns',text,re.I)
    if not m:
        return ('PARSE_ERROR', 'PARSE_ERROR', 'PARSE_ERROR')
    try:
        return (float(m.group(1)), float(m.group(2)), float(m.group(3)))
    except Exception:
        return ('PARSE_ERROR', 'PARSE_ERROR', 'PARSE_ERROR')

def count_unmatched_saif(has_files, text):
    if not has_files:
        return 'NOT_RUN'
    return sum(
        1 for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith('#') and not line.lstrip().startswith('---')
    )

rows=[]
for name,width,F in PROJECTS:
    p=ROOT/name; r={'project':name,'width':width,'F':F,'samples_expected':1000000}
    a=read_one_csv(p/'reports'/f'{name}_accuracy.csv')
    if not a:
        r['simulation_status']='NOT_RUN'
    else:
        for k,v in a.items():
            if k not in ('width',):
                try: r[k]=float(v) if v!='' else ''
                except Exception: r[k]=v
        if 'simulation_status' not in r:
            r['simulation_status']='PASS' if r.get('samples')==1000000 else 'INCOMPLETE'
    has_synth,synth=report_text(p,'post_synth_utilization')
    has_route,route=report_text(p,'post_route_utilization')
    has_timing,timing=report_text(p,'post_route_timing_summary')
    has_io_s,io_s=report_text(p,'post_synth_io_paths')
    has_io_r,io_r=report_text(p,'post_route_io_paths')
    has_pwr_s,power_s=report_text(p,'post_synth_power_saif')
    has_pwr_r,power_r=report_text(p,'post_route_power_saif')
    has_unm_s,unm_s=report_text(p,'post_synth_saif_unmatched')
    has_unm_r,unm_r=report_text(p,'post_route_saif_unmatched')
    # Vivado report labels vary by release; regexes are deliberately conservative.
    for stage,has_f,txt in [('post_synth',has_synth,synth),('post_route',has_route,route)]:
        for key,pat,caster in [
          ('LUT',r'(?:CLB|Slice)\s+LUTs\*?\s*\|\s*([0-9,]+)',int),
          ('FF',r'(?:CLB|Slice)\s+Registers\s*\|\s*([0-9,]+)',int),
          ('DSP',r'DSPs?\s*\|\s*([0-9,]+)',int),
          ('CARRY8',r'CARRY8\s*\|\s*([0-9,]+)',int),
          ('BRAM',r'Block RAM Tile\s*\|\s*([0-9.,]+)',float),
        ]: r[f'{stage}_{key}']=parse_metric(pat,has_f,txt,caster)
    r['post_synth_io_max_delay_ns'], r['post_synth_io_logic_delay_ns'], r['post_synth_io_route_delay_ns'] = parse_io_timing(has_io_s, io_s)
    r['post_route_io_max_delay_ns'], r['post_route_io_logic_delay_ns'], r['post_route_io_route_delay_ns'] = parse_io_timing(has_io_r, io_r)
    if not has_timing or not timing.strip():
        r['post_route_WNS_ns']='NOT_RUN'
        r['post_route_TNS_ns']='NOT_RUN'
    else:
        wns=parse_metric(r'WNS\s*\(ns\)\s*[:|]?\s*(-?[0-9.]+)',has_timing,timing)
        tns=parse_metric(r'TNS\s*\(ns\)\s*[:|]?\s*(-?[0-9.]+)',has_timing,timing)
        r['post_route_WNS_ns']='UNCONSTRAINED' if wns=='PARSE_ERROR' else wns
        r['post_route_TNS_ns']='UNCONSTRAINED' if tns=='PARSE_ERROR' else tns
    for stage,has_f,txt in [('post_synth',has_pwr_s,power_s),('post_route',has_pwr_r,power_r)]:
        r[f'{stage}_total_power_W']=parse_metric(r'Total On-Chip Power(?:\s*\(W\))?\s*[:|]\s*([0-9.]+)',has_f,txt)
        r[f'{stage}_dynamic_power_W']=parse_metric(r'Dynamic(?:\s*\(W\))?\s*[:|]\s*([0-9.]+)',has_f,txt)
        r[f'{stage}_static_power_W']=parse_metric(r'Device Static(?:\s*\(W\))?\s*[:|]\s*([0-9.]+)',has_f,txt)
        r[f'{stage}_logic_power_W']=parse_metric(r'\|\s*CLB Logic\s*\|\s*<?([0-9.]+)',has_f,txt)
        r[f'{stage}_signals_power_W']=parse_metric(r'\|\s*Signals\s*\|\s*<?([0-9.]+)',has_f,txt)
        r[f'{stage}_io_power_W']=parse_metric(r'\|\s*I/O\s*\|\s*<?([0-9.]+)',has_f,txt)
        r[f'{stage}_saif_matched_pct']=parse_metric(r'Design Nets Matched\s*\|\s*([0-9.]+)\s*%',has_f,txt)
    r['post_route_io_path_reports']=len(list((p/'reports').glob('*post_route_io_paths.rpt')))
    saif_path=p/'sim'/f'{name}.saif'
    r['saif_file_present']=int(saif_path.exists())
    r['saif_size_bytes']=saif_path.stat().st_size if saif_path.exists() else 0
    r['post_synth_saif_unmatched_entries']=count_unmatched_saif(has_unm_s, unm_s)
    r['post_route_saif_unmatched_entries']=count_unmatched_saif(has_unm_r, unm_r)
    rows.append(r)

# Stable union of all fields.
fields=[]
for r in rows:
    for k in r:
        if k not in fields: fields.append(k)
with (OUT/'all_configurations_summary.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
try:
    import pandas as pd
    df=pd.DataFrame(rows)
    with pd.ExcelWriter(OUT/'all_configurations_summary.xlsx',engine='openpyxl') as xw:
        df.to_excel(xw,index=False,sheet_name='All Results')
        pd.DataFrame([{'definition':'MAE','meaning':'Mean absolute product error'}, {'definition':'NMED','meaning':'MAE / 2^(2N-2)'}, {'definition':'MRED','meaning':'Mean relative error; zero-reference products excluded'}, {'definition':'PRED >2%','meaning':'Relative error >2%; zero-reference products excluded'}, {'definition':'Power','meaning':'SAIF-annotated estimate; verify unmatched SAIF report'}]).to_excel(xw,index=False,sheet_name='Metric Definitions')
except Exception as e:
    print('Excel export skipped:',e)

# Plot only when there are actual numeric data; do not draw fabricated zeroes.
try:
    import matplotlib.pyplot as plt
    for metric, title, ylabel in [('post_route_LUT','Post-route LUT vs F','LUT count'),('post_route_total_power_W','Post-route power vs F','Power (W)'),('post_route_io_max_delay_ns','Post-route combinational max delay vs F','Delay (ns)'),('NMED','NMED vs F','NMED'),('MRED_nonzero_reference','MRED vs F','MRED')]:
        by_width={}
        for r in rows:
            v=r.get(metric,'')
            try:
                if v!='' and math.isfinite(float(v)):
                    by_width.setdefault(r['width'],[]).append((r['F'],float(v)))
            except Exception: pass
        if by_width:
            plt.figure()
            for w in sorted(by_width):
                pts=sorted(by_width[w])
                plt.plot([x for x,y in pts],[y for x,y in pts],marker='o',label=f'{w}x{w}')
            plt.xlabel('F'); plt.ylabel(ylabel); plt.title(title); plt.legend(); plt.grid(True); plt.tight_layout(); plt.savefig(OUT/(metric+'.png'),dpi=180); plt.close()
except Exception as e: print('Plot generation skipped:',e)
print('Wrote summary outputs to',OUT)
