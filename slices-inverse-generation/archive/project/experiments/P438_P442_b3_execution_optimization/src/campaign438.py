"""Ordered CPU phases for paired evidence. Gates are analyzed after each phase."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import monotonic
import sys
from common438 import R,D,read,put,table,key,digest,csvs
from pool438 import call,ready,POOL


def cert():
    rows=read(R/'manifests/pilot.json')
    for f in ('prereg.sha256','pilot.sha256'):
        for line in (R/'manifests'/f).read_text().splitlines():
            h,p=line.split('  ',1);assert digest(R/p)==h,p
    assert all(key(r['raw'])==r['raw_sha'] for r in rows)
    return rows


def cohort8(jobs):
    # Two fast, three slow, the previous failure stratum, one small and one medium.
    grouped=defaultdict(list)
    for r in jobs:grouped[r['stratum']].append(r)
    result=[*grouped['fast'][:2],*grouped['slow'][:3],*grouped['failure'][:1],*grouped['small'][:1],*grouped['middle'][:1]]
    assert len(result)==8
    return result


def compare_grid(name,jobs,arms,modes,repeat=1):
    path=R/'raw'/name;path.mkdir()
    resources=read(R/'manifests/resources.json');cores=resources['cpus'][:4]
    ordered=sorted(jobs,key=lambda r:key('P442 joined pairing|'+r['id']))
    start=monotonic()
    def lane(i):
        result=[]
        for j in ordered[i::4]:
            entries=[(mode,arm) for mode in modes for arm in arms]
            for rep in range(repeat):
                variants=sorted(entries,key=lambda t:key(name+'|'+j['id']+'|'+str(t)+'|'+str(rep)))
                for mode,arm in variants:
                    result.append(call(i,j,arm,mode,[cores[i]],path,repeat=rep))
        return result
    with ThreadPoolExecutor(4) as pool:
        rows=[v for r in pool.map(lane,range(4)) for v in r]
    table(path/'receipts.csv',rows)
    put(path/'run.json',dict(seconds=monotonic()-start,total=len(rows),cores=cores,gpu_hours=0))
    return rows


def parallel(jobs):
    path=R/'raw'/'P440';path.mkdir()
    cores=read(R/'manifests/resources.json')['cpus'][:4]
    rows=[];cells=[];armset=('original','sync','async','dynamic')
    latency_cases=jobs[:4]+jobs[-2:]
    for j in latency_cases:
        for option in sorted(armset,key=lambda k:key('P440 latency|'+j['id']+'|'+k)):
            r=call(0,j,option,'native',cores,path/'latency'/option,blas=1)
            rows.append(r|dict(scenario=option,measurement='single_latency',slot_budget=4))
    # Same request sequence and total four physical cores for every throughput cell.
    for rep in range(2):
        order=('cross_crystal','async_intra','dynamic_intra') if rep==0 else ('dynamic_intra','async_intra','cross_crystal')
        for option in order:
            start=monotonic();group=path/'throughput'/f'{option}_{rep}'
            if option=='cross_crystal':
                def lane(i):return [call(i,j,'original','native',[cores[i]],group,repeat=rep) for j in jobs[i::4]]
                with ThreadPoolExecutor(4) as pool:
                    part=[r for rr in pool.map(lane,range(4)) for r in rr]
            else:
                arm='async' if option=='async_intra' else 'dynamic'
                part=[call(0,j,arm,'native',cores,group,repeat=rep) for j in jobs]
            elapsed=monotonic()-start;cpu=sum(r['cpu_s'] for r in part);valid=sum(r['status']=='UNIQUE_CIF' for r in part)
            cells.append(dict(scenario=option,repetition=rep,requests=len(part),valid_cifs=valid,wall_s=elapsed,
                 p96_per_min=len(part)*60/elapsed,cif_per_min=valid*60/elapsed,core_seconds=cpu,cpu_seconds_per_cif=cpu/valid if valid else None,
                 cpu_utilization=cpu/(elapsed*4),slot_budget=4,max_worker_rss_kib=max(r['peak_rss_kib'] for r in part),
                 voluntary=sum(r['voluntary_switches'] for r in part),involuntary=sum(r['involuntary_switches'] for r in part)))
            rows.extend(r|dict(scenario=option,measurement='multi_throughput',slot_budget=4) for r in part)
    table(path/'receipts.csv',rows);table(path/'throughput.csv',cells)
    return rows


def run(phase):
    rows=cert();ready()
    if phase=='profile':
        compare_grid('P438',rows,('original','profile'),('native',))
    elif phase=='workspace':
        compare_grid('P439',cohort8(rows),('original','workspace','fortran','budget_reuse'),('native','hard'))
    elif phase=='parallel':
        parallel(cohort8(rows))
    elif phase=='aot':
        compare_grid('P441',cohort8(rows),('original','aot_all','metric_history','strict_metric','strict_workspace'),('native','hard'))
    else:raise ValueError(phase)


if __name__=='__main__':run(sys.argv[1])
