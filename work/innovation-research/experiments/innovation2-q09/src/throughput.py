"""Audit frozen cold-run clocks, repeated-run noise and non-combinable ceilings."""
from collections import Counter, defaultdict
from decimal import Decimal
from math import floor
from statistics import median

import numpy as np

from common import EXP, Q07, Q08, ROOT, read, save, sha, text_sha

HISTORY=EXP/'innovation2-routing-confirm'
CONTENTION=EXP/'innovation2-contention-ceiling'


def spread(values):
    return dict(n=len(values),**dict(zip(('min','q10','q25','median','q75','q90','max'),
        np.quantile(values,[0,.1,.25,.5,.75,.9,1]).tolist()))) if values else dict(n=0)


def timing(path):
    run=read(path/'runtime.json')
    start=run['start']
    end=run['end']
    deliveries=[r for p in sorted(path.glob('pool_*/pipeline_result.json')) for r in read(p)['pools']]
    latest=max((v['delivered'] for v in deliveries),default=None)
    clocks=[read(p) for p in sorted(path.glob('pool_*/draw-*.runtime.json'))]
    b3=[p for p in clocks if p.get('outcome')!='GENERATION_FILTER']
    service=[p['end']-p['start'] for p in b3]
    slowest=max(b3,key=lambda p:p['end']-p['start'],default=None)
    generation=path.with_name(path.name+'-generate')
    ready=generation/'model_ready.json'
    native=generation/'validator_ready.json'
    ad=path/'generation_process.json'
    d4=[read(p).get('d4') for p in sorted(path.glob('pool_*/evaluation_runtime.json'))]
    d4_seconds=[r['end']-r['start'] for r in d4 if r and r.get('end') is not None]
    return dict(seconds=latest-start if latest is not None else None,worker_return_s=end-start,
        final_d4_s=latest-start if latest is not None else None,
        unique=sum(p['unique_reasonable'] for p in deliveries) if deliveries else None,
        pools_with_d4=len(deliveries),b3_slots=len(clocks),backend_requests=len(b3),
        b3_last_finish_s=max((p['end']-start for p in clocks),default=None),
        b3_first_enqueue_s=min((p['enqueue']-start for p in clocks if 'enqueue' in p),default=None),
        b3_service=spread(service),worst_b3_request=slowest['request'] if slowest else None,
        worst_b3_wait_s=slowest['start']-slowest['enqueue'] if slowest and 'enqueue' in slowest else None,
        d4_service=spread(d4_seconds),
        model_ready_s=read(ready)['ready']-start if ready.is_file() else None,
        native_ready_s=read(native)['ready']-start if native.is_file() else None,
        generation_exit_s=read(ad)['end']-start if ad.is_file() else None)


def identities(run):
    queues=[read(p) for p in sorted(run.glob('pool_*/queue.json'))]
    if not queues or not all(q and isinstance(q,list) and all('target_id' in r for r in q) for q in queues):
        return None,None
    fields=('target_id','condition','seed','sampling_seed','tape_sha','reconstruction_seed','slices')
    immutable=[{k:r.get(k) for k in fields} for pool in queues for r in pool]
    proposal=run.with_name(run.name+'-generate')
    result=proposal/'results.json'
    weights=read(result).get('weights') if result.is_file() else None
    roster=tuple(q[0]['target_id'] for q in queues)
    return text_sha(repr((weights,immutable))),roster


def collect_inventory():
    ledger=[]
    for root in sorted(EXP.glob('innovation2-*')):
        if root==ROOT:
            continue
        for p in sorted((root/'raw').glob('**/runtime.json')):
            data=read(p)
            if not isinstance(data,dict) or not all(k in data for k in ('start','end')):
                continue
            path=p.parent
            run_id,roster=identities(path)
            ends=[r['delivered'] for q in path.glob('pool_*/pipeline_result.json') for r in read(q)['pools']
                  if 'delivered' in r]
            ledger.append(dict(experiment=root.name,run=str(path.relative_to(EXP)),
                               seconds_return=data['end']-data['start'],
                               seconds_last_d4=max(ends)-data['start'] if ends else None,
                               runtime_sha256=sha(p),workers=data.get('workers'),arm=data.get('arm'),
                               queue_fingerprint=run_id,roster=roster))
    return ledger


def strict(n0,t0,t):
    return floor(Decimal('1.10')*n0*Decimal(str(t))/Decimal(str(t0)))+1


def envelope(base,six,six_phase):
    t0=base['seconds']
    n0=base['unique']
    t6=six['seconds']
    maximum=24*t0/(1.1*n0)
    overhead={}
    # Sensitivity uses additional critical-path time equal to fractions of the observed decode walltime.
    for share in (0,.05,.10,.20):
        add=share*six_phase['phase_s']['generation']
        assumed=t6+add
        overhead[str(share)]=dict(added_s=add,assumed_s=assumed,n_required=strict(n0,t0,assumed),
                                  full_yield_gain_pct=100*(24*t0/(n0*assumed)-1))
    return dict(cap=24,n_required_at_baseline_time=strict(n0,t0,t0),
                n_required_at_six_time=strict(n0,t0,t6),full_yield_time_cap_s=maximum,
                full_yield_margin_s=maximum-t6,full_yield_margin_pct_six=100*(maximum-t6)/t6,
                margin_if_same_six_yield=six['unique']*t0/(1.10*n0)-t6,
                overhead_scenarios=overhead)


def pool_bound(path, historic):
    generate=path.with_name(path.name+'-generate')
    observed=[]
    for i,p in enumerate(historic['pools']):
        proposal=read(generate/'proposal-ledger'/f'{i:03d}.json')
        chosen=set(proposal['selected'])
        assert len(chosen)==3 and len(proposal['proposals'])==6
        unobserved=sum(r['native_parse'] and j not in chosen for j,r in enumerate(proposal['proposals']))
        upper=min(3,p['reasonable']+unobserved)
        assert p['unique']<=upper
        observed.append(dict(pool=p['pool'],observed_unique=p['unique'],known_reasonable=p['reasonable'],
                             unseen_native_accepted=unobserved,optimistic_count_upper=upper))
    lower=sum(r['observed_unique'] for r in observed)
    upper=sum(r['optimistic_count_upper'] for r in observed)
    return dict(known_lower=lower,optimistic_upper=upper,exact_if_coincide=lower if lower==upper else None,pools=observed)


def paired_panel(groups):
    observed=np.asarray([[v['baseline']['seconds'],v['baseline']['unique'],v['six']['seconds'],v['six']['unique']]
                         for v in groups.values()])
    deltas=100*(observed[:,3]*observed[:,0]/(observed[:,1]*observed[:,2])-1)
    times=observed[:,2]-observed[:,0]
    rng=np.random.default_rng(90123)
    ii=rng.integers(0,len(observed),(12000,len(observed)))
    def boot_median(xs):
        return np.quantile(np.median(xs[ii],axis=1),[.025,.975]).tolist()
    return dict(paired_cifs_min_gain_pct=spread(deltas.tolist()), paired_walltime_difference_s=spread(times.tolist()),
                whole_group_bootstrap_median_gain_ci_95=boot_median(deltas),
                whole_group_bootstrap_median_walltime_ci_95=boot_median(times),
                strictly_passing_observed_groups=sum(bool(x>10.) for x in deltas))


def repeat_noise():
    readout=read(CONTENTION/'raw/sweep-audit.json')
    all_samples=readout['samples']
    rec=[]
    for key,a in all_samples.items():
        if a['repeat']!='r1':
            continue
        b=all_samples[key.replace('r1-','r2-',1)]
        for item in (a,b):
            assert item['stats']['full']
        s1,s2=[timing(CONTENTION/'raw'/f"{x['repeat']}-{x['block']}-{x['arm']}") for x in (a,b)]
        assert s1['unique']==s2['unique']==a['stats']['reasonable_unique']==b['stats']['reasonable_unique']
        first,second=s1['seconds'],s2['seconds']
        rec.append(dict(group=a['block'],variant=a['arm'],times=[first,second],
            abs_seconds=abs(first-second),abs_pct=abs(first-second)/min(first,second)*100,
            model_ready_abs_s=abs(s1['model_ready_s']-s2['model_ready_s']),
            b3_last_finish_abs_s=abs(s1['b3_last_finish_s']-s2['b3_last_finish_s'])))
    assert len(rec)==36
    results={}
    for name,subset in [('all',rec),('b6g6',[r for r in rec if r['variant']=='b6g6']),
                        ('b6g2',[r for r in rec if r['variant']=='b6g2'])]:
        group=defaultdict(list)
        for r in subset:
            group[r['group']].append(r['abs_pct'])
        values=np.asarray([group[g] for g in sorted(group)])
        rng=np.random.default_rng(90124)
        boot=values[rng.integers(0,len(values),(10000,len(values)))].reshape(10000,-1)
        results[name]=dict(abs_pct=spread([z['abs_pct'] for z in subset]),abs_seconds=spread([z['abs_seconds'] for z in subset]),
            model_ready_abs_s=spread([r['model_ready_abs_s'] for r in subset]),
            b3_last_finish_abs_s=spread([r['b3_last_finish_abs_s'] for r in subset]),
            block_bootstrap_median_pct_ci_95=np.quantile(np.median(boot,axis=1),[.025,.975]).tolist())
    return dict(records=rec,summaries=results)


def main():
    archived=read(Q08/'raw/feasibility.json')['panels']
    outputs={}
    inventory=collect_inventory()
    original=read(EXP/'innovation2-q01-oracle/raw/oracle-audit.json')['targets']
    verified_oracles={
        'q01':dict(known=len(original),groups_without_overlap_reused=0,a3=sum(v['selected']['A3']['unique'] for v in original),
                   oracle=sum(v['selected']['A6']['unique'] for v in original)),
    }
    q01_targets={r['target'] for r in original}
    for phase in ('pilot','holdout'):
        d=[read(x) for x in sorted((Q07/'raw/pool-audit').glob(f'{phase}-*-g0-*/summary.json'))]
        verified_oracles[f'q07_{phase}']=dict(known=len(d),a3=sum(x['selected']['unique'] for x in d),oracle=sum(x['oracle'] for x in d))
        q01_targets.update(x['target'] for x in d)
    for phase,groups in archived.items():
        outputs[phase]={}
        for name, old in groups.items():
            first=HISTORY/'raw'/f'{phase}-{name}-fixed'
            second=HISTORY/'raw'/f'{phase}-{name}-s0n6g1'
            base,six=[timing(p) for p in (first,second)]
            for current, arm in [(base,'baseline'),(six,'six_candidate_reference')]:
                assert current['unique']==old[arm]['unique'] and abs(current['seconds']-old[arm]['total_s'])<1e-8
                assert current['b3_slots']==24
                current['cifs_min']=current['unique']*60/current['seconds']
            ids, roster=identities(first)
            ids6, roster6=identities(second)
            assert roster==roster6 and set(roster).isdisjoint(q01_targets)
            same_roster_matches=[r['run'] for r in inventory if r['roster']==roster]
            same_fixed_queue=[r['run'] for r in inventory if r['queue_fingerprint']==ids]
            same_six_queue=[r['run'] for r in inventory if r['queue_fingerprint']==ids6]
            outputs[phase][name]=dict(baseline=base,six=six,resources=envelope(base,six,old['six_candidate_reference']),
                  exact_roster_runs=same_roster_matches,same_fixed_B3_queue_runs=same_fixed_queue,
                  same_six_B3_queue_runs=same_six_queue,
                  formal_fixed_pool_bound=pool_bound(second,read(HISTORY/'raw'/f'{phase}-audit.json')['blocks'][name]['stats']['s0n6g1']))
    by_exp=Counter(r['experiment'] for r in inventory)
    save(ROOT/'raw/throughput.json',dict(panels=outputs,paired={p:paired_panel(g) for p,g in outputs.items()},
         known_oracle_disjoint_panels=verified_oracles,repeat_noise=repeat_noise(),
         history_runtime_files=len(inventory),history_runtime_by_experiment=by_exp,
         history_with_final_d4=sum(r['seconds_last_d4'] is not None for r in inventory)))
    save(ROOT/'raw/cold_run_inventory.json',inventory)
    print('Runtime receipts indexed',len(inventory),'formal arms',sum(len(x) for x in outputs.values())*2,flush=True)


if __name__=='__main__':
    main()
