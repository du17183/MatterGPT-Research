"""Paired, identity-level metrics. Reports never infer a pass from missing rows."""
from collections import defaultdict
from hashlib import sha256
import gzip
import json
from math import ceil
from pathlib import Path
from random import Random
from statistics import median
import struct

from common438 import R, csvs, read, table, key

METRICS = ('wall_s','stage2_s','cpu_s','median_fg_s')
TRACE_KEYS = ('trace_sha','point_trace_sha','grad_trace_sha','objectives_sha','x0_sha','x_end_sha','gradient_sha',
              'target_sha','bounds_sha','nit','task','warnflag','optimizer_nfev','optimizer_njev',
              'physical_stop_nfev','physical_budget','failure')
BUDGET_KEYS = ('physical_scalar_evaluations','batch_invocations','perturbation_evaluations','line_search_evaluations',
               'retry_evaluations','failed_evaluations','uncertain_executed_rows','logical_fun_requests',
               'gradient_requests','cache_hits','physical_lower_bound','unused_reservation_to_release','rejected_complete_fg')
END_KEYS = ('status','reason','geometry_endpoint','cif_sha256','final_energy_evaluated','graph_cert_sha256',
            'native_pass','matrix_constructed','matrix_solved')
BOOT=20000
BOOT_SEED=438442


def qtile(values,p):
    x=sorted(values); idx=p*(len(x)-1); lower=int(idx)
    return x[lower]+(x[ceil(idx)]-x[lower])*(idx-lower)


def bootstrap(pairs):
    rng=Random(BOOT_SEED); n=len(pairs)
    old=sum(a for a,b in pairs); new=sum(b for a,b in pairs)
    if not n or not old:
        return {}
    if any(a is None or b is None for a,b in pairs):
        raise ValueError('incomplete paired data')
    sims=[]
    for _ in range(BOOT):
        a=b=0.
        for ii in rng.choices(range(n),k=n):
            aa,bb=pairs[ii];a+=aa;b+=bb
        if a>0:
            sims.append(100*(1-b/a))
    return dict(n=n,base_total=old,new_total=new,change_pct=100*(1-new/old),
                ci_lo_pct=qtile(sims,.025),ci_hi_pct=qtile(sims,.975),
                ref_p50=median(a for a,b in pairs),new_p50=median(b for a,b in pairs),
                ref_p95=qtile((a for a,b in pairs),.95),new_p95=qtile((b for a,b in pairs),.95))


def phase_rows(stage):
    rows=csvs(R/'raw'/stage/'receipts.csv')
    identities={r['case']:r['composition'] for r in csvs(R/'manifests/composition_reaudit.csv')}
    for row in rows:
        p=R/row['receipt'];row['record']=read(p)
        row['original_composition_label']=row['composition']
        row['composition']=identities.get(row['case'],row['composition'])
        for k in ('wall_s','stage2_s','cpu_s','median_fg_s','force_calls','peak_rss_kib','physical',
                  'rss_start_kib','rss_end_kib','voluntary_switches','involuntary_switches'):
            row[k]=float(row[k]) if row[k] else None
    return rows


def fp(x):
    return None if x is None else struct.pack('>d',x)


def group(x,keys):
    return tuple(x[k] for k in keys)


def stage_trace(row):
    path=(R/row['receipt']).parent
    for j,_ in enumerate(row['record']['optimizer']):
        with gzip.open(path/f'trace_{j}.json.gz','rt') as f:
            raw=f.read()
        yield sha256(raw.encode()).hexdigest()


def parity(a,b):
    ar,br=a['record'],b['record']
    sa,sb=ar['optimizer'],br['optimizer']
    n=len(sa)==len(sb)
    changes=[name for name in TRACE_KEYS if not n or any(x.get(name)!=y.get(name) for x,y in zip(sa,sb))]
    counts=[name for name in BUDGET_KEYS if not n or any(x.get(name,0)!=y.get(name,0) for x,y in zip(sa,sb))]
    ends=[name for name in END_KEYS if ar['result'].get(name)!=br['result'].get(name)]
    objective=n and 'objectives_sha' not in changes and all(fp(x['f_end'])==fp(y['f_end']) for x,y in zip(sa,sb))
    gradient=n and not any(k in changes for k in ('grad_trace_sha','gradient_sha'))
    trajectory=n and not changes and list(stage_trace(a))==list(stage_trace(b))
    force=ar['native_forces']==br['native_forces'] and a['force_calls']==b['force_calls']
    cif=ar['cif_sha']==br['cif_sha']
    endpoints=not ends
    assessable=n and bool(sa) and all(not x.get('failure') for x in sa) and all(not x.get('failure') for x in sb)
    return dict(solver_calls=len(sb),reference_solver_calls=len(sa),assessable=assessable,objective_bitwise=objective,
        gradient_bitwise=gradient,trajectory_bitwise=trajectory,same_physical_counts=not counts,same_force_calls_outputs=force,
        endpoint_match=endpoints,cif_bytes_match=cif,cif_present=bool(ar['cif_sha']) and bool(br['cif_sha']),
        exact=all((assessable,objective,gradient,trajectory,not counts,force,endpoints,cif)),
        changed_fields=';'.join(changes+counts+ends),reference_status=a['status'],status=b['status'],
        ref_physical=a['physical'],new_physical=b['physical'],reference_force_calls=a['force_calls'],new_force_calls=b['force_calls'],
        ref_rejected_fg=sum(x.get('rejected_complete_fg',0) for x in sa),new_rejected_fg=sum(x.get('rejected_complete_fg',0) for x in sb),
        ref_failed=sum(x.get('failed_evaluations',0) for x in sa),new_failed=sum(x.get('failed_evaluations',0) for x in sb),
        ref_uncertain=sum(x.get('uncertain_executed_rows',0) for x in sa),new_uncertain=sum(x.get('uncertain_executed_rows',0) for x in sb),
        ref_trajectory_sha=';'.join(x['trace_sha'] for x in sa),new_trajectory_sha=';'.join(x['trace_sha'] for x in sb),
        ref_gradient_sha=';'.join(x['grad_trace_sha'] for x in sa),new_gradient_sha=';'.join(x['grad_trace_sha'] for x in sb),
        ref_objective_sha=';'.join(x['objectives_sha'] for x in sa),new_objective_sha=';'.join(x['objectives_sha'] for x in sb),
        ref_cif_sha=ar['cif_sha'],new_cif_sha=br['cif_sha'],ref_receipt=a['receipt'],new_receipt=b['receipt'])


def cell(row):
    return row.get('scenario',row['arm'])


def baseline(row):
    return 'cross_crystal' if row.get('measurement')=='multi_throughput' else 'original'


def compare(stage):
    rows=phase_rows(stage)
    bases={(r['case'],r['mode'],r['repeat'],r.get('measurement','standard'),cell(r)):r for r in rows
           if cell(r)==baseline(r)}
    details=[]; groupby=defaultdict(list)
    for b in rows:
        if cell(b)==baseline(b):
            continue
        a=bases[(b['case'],b['mode'],b['repeat'],b.get('measurement','standard'),baseline(b))]
        flags=parity(a,b)
        cols=dict(phase=stage,case=b['case'],composition=b['composition'],mode=b['mode'],repeat=b['repeat'],
                  measurement=b.get('measurement','standard'),arm=cell(b),baseline=baseline(b))
        d=cols|flags|{name:v[name] for name in METRICS for v in (b,)}|{'ref_'+name:a[name] for name in METRICS}
        details.append(d);groupby[(d['mode'],d['measurement'],d['arm'])].append(d)
    effects=[]
    for (mode,where,arm),rr in sorted(groupby.items()):
        for metric in METRICS:
            groups=defaultdict(list)
            for d in rr:
                if d[metric] is not None and d['ref_'+metric] is not None:
                    groups[d['composition']].append((d['ref_'+metric],d[metric]))
            p=[(sum(a for a,b in k)/len(k),sum(b for a,b in k)/len(k)) for _,k in sorted(groups.items())]
            if p and (stats:=bootstrap(p)):
                effects.append(dict(phase=stage,mode=mode,arm=arm,measurement=where,metric=metric,
                                    exact_pairs=sum(x['exact'] for x in rr),pairs=len(rr),**stats))
    return rows,details,effects


def aggregate_micros(phase):
    p=R/'raw/micro'/f'{phase}.csv'
    base=csvs(p)
    fields=('local_fg_ms','fg_p95_ms','process_cpu_ms','ordered_batch_ms','rows_and_result_ms','scatter_gradient_ms',
            'persistent_alloc_bytes','numpy_working_bound_bytes','tracemalloc_peak_bytes','rss_after_kib','cold_local_ms',
            'worker_seconds','batch_wall','block_max','blocks')
    cells=defaultdict(list)
    for r in base:cells[group(r,('arm','cores','blas_threads'))].append(r)
    rows=[]
    for (arm,cpu,blas),rr in sorted(cells.items()):
        rows.append(dict(arm=arm,cores=cpu,blas_threads=blas,states=len(rr),
                         exact=sum(all(x[k]=='True' for k in ('scalar_exact','batch_values_exact','gradient_exact')) for x in rr),
                         **{k:median(float(x[k]) for x in rr if x.get(k)) for k in fields if any(x.get(k) for x in rr)}))
    return rows
