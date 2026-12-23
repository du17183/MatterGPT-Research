"""Decompose actual elapsed time using request clocks and original B3 receipts."""
from decimal import Decimal
import json
import math
from pathlib import Path

from audit_live import reference

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT.parent/'innovation2-cross-wave27/raw'
read=reference.read


def request(pool, runtime_path):
    clock=read(runtime_path)
    folder=pool/runtime_path.name.removesuffix('.runtime.json')
    receipt=read(folder/'receipt.json') if (folder/'receipt.json').exists() else {}
    states=receipt.get('stages',[])
    first=next(iter(states),{})
    names=('get_inner_p_target','to_structures','relax')
    events={name:sum(s['seconds'] for s in receipt.get('events',[]) if s['stage']==name)
            for name in names if any(s['stage']==name for s in receipt.get('events',[]))}
    return {**{x:clock[x] for x in ('request','enqueue','start','end','outcome','cpu_core')},
            'input_sha':receipt.get('input_sha256'),'full_wall':receipt.get('full_wall_s'),
            'cpu':receipt.get('python_cpu_s'),'events':events,'stage2':first.get('stage2_wall_s'),
            'iterations':first.get('nit'),'final_parameter_sha':first.get('final_parameters_sha256')}


def run(block, arm):
    path=RAW/f'live-dev-{block}-{arm}'
    clock=read(path/'runtime.json')
    metrics, _, generation=reference.arm_scores(path)
    pools=[]
    for i in range(8):
        pool=path/f'pool_{i:03d}'
        runtime=read(pool/'evaluation_runtime.json')
        outcome=reference.score(pool)
        requests=[request(pool,p) for p in sorted(pool.glob('draw-*.runtime.json'))]
        pools.append(dict(target=generation[i]['target'],outcome=outcome,runtime=runtime,
                          b3=requests,selection=read(pool/'queue.json'),generation=generation[i]))
    last=max((p for p in pools if p['outcome']['end'] is not None),key=lambda p:p['outcome']['end'])
    end=last['outcome']['end']
    crit=max(last['b3'],key=lambda r:r['end'])
    segments=dict(start_to_enqueue=crit['enqueue']-clock['start'],
                  queue=crit['start']-crit['enqueue'],b3_service=crit['end']-crit['start'],
                  b3_to_delivery=end-crit['end'])
    assert math.isclose(sum(segments.values()), metrics['seconds'], abs_tol=1e-10)
    ep=last['runtime']
    proxies={name:ep[name]['last_proxy_finished']-crit['end'] for name in ('p0','alignn')}
    values=dict(segments=segments,last=last['target'],critical=crit,
                loops=sum(m['wall_s'] for m in generation),
                capture=sum(m['capture_s'] for m in generation),
                critical_pool_generation_end=last['generation']['end']-clock['start'],
                critical_pool_native_end=last['generation']['native_check_finished']-clock['start'],
                proxy_after_b3=proxies,d4_wait=ep['d4']['start']-crit['end']-max(proxies.values()),
                eval_wait=ep['d4']['start']-crit['end'],d4=ep['d4']['end']-ep['d4']['start'],
                metrics=metrics)
    return pools,values


def main():
    record={}
    for label in 'abc':
        a,b=(run(label,arm) for arm in ('six','window'))
        previous,trial=a[1],b[1]
        changes=[]
        same_pairs=[]
        for old,new in zip(a[0],b[0],strict=True):
            assert old['target']==new['target']
            n,m=(p['outcome']['unique'] for p in (old,new))
            if n!=m:
                changes.append(dict(target=old['target'],old=n,new=m,
                                    critical_arm=[name for name,x in (('six',previous),('window',trial))
                                                  if x['last']==old['target']]))
            for x in old['b3']:
                for y in new['b3']:
                    if x['input_sha'] is not None and x['input_sha']==y['input_sha']:
                        same_pairs.append(dict(target=old['target'],six=x,window=y))
        record[label]=dict(six=previous,window=trial,delivery_changes=changes,paired_b3=same_pairs,
                           delta={k:trial['segments'][k]-v for k,v in previous['segments'].items()})
    old,new=(dict(time=sum(t[arm]['metrics']['seconds'] for t in record.values()),
                  q=sum(t[arm]['metrics']['unique'] for t in record.values()),
                  generation=sum(t[arm]['loops'] for t in record.values())) for arm in ('six','window'))
    minimum=math.floor(Decimal(old['q'])*Decimal('1.05'))+1
    checks=dict(q_min_for_dev=minimum,break_even_time=old['time']*new['q']/old['q'],
                time_for_dev=old['time']*new['q']/(1.05*old['q']))
    (ROOT/'raw/w27-timeline.json').write_text(json.dumps(dict(groups=record,six=old,window=new,limits=checks),indent=2)+'\n')
    for key,row in record.items():
        print(key,row['delivery_changes'],{a:(row[a]['last'],row[a]['critical']['request'],
                    row[a]['critical']['events'],round(row[a]['loops'],4),round(row[a]['d4'],4),
                    row[a]['critical']['final_parameter_sha'][:10] if row[a]['critical']['final_parameter_sha'] else None)
                    for a in ('six','window')})
        print('  ',{k:round(v,4) for k,v in row['delta'].items()})
    print(old,new,checks)


if __name__=='__main__':
    main()
