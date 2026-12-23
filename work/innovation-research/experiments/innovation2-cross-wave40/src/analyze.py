"""Audit and aggregate the complete preregistered W40 paired runs."""
from collections import Counter, defaultdict
from csv import DictWriter
from decimal import Decimal, ROUND_CEILING
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np

from cpu_validate import audit_c2, graph_evidence
from variants import certify_splice

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
REF=ROOT.parents[3]/'slices-inverse-generation'
sys.path[:0]=[str(EXPS/'innovation2-cross-wave37/src'),
             str(EXPS/'innovation2-routing-diverse-select/src'),
             str(EXPS/'innovation2-routing-ablation/src')]
from audit_live import reference
from upper import Grammar, Masks, Prefix, read, snapshot, structure
from canonical_voltage import canonical

ARMS=('a0','a1','a3','shadow','fixed')


def save(path, data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def sim(a,b):
    return 1.-(a&b).total()/max(1,(a|b).total())


def mean(xs):
    return float(np.mean(xs)) if xs else None


def valid_pair_mean(block,key):
    good=[i for i,r in enumerate(block['rows']) if r['valid']]
    entries=[block[key][i][j] for i,j in combinations(good,2)]
    return mean([v for v in entries if isinstance(v,(int,float)) and np.isfinite(v)])


def graph_pool(rows):
    keys=[]
    eligible=0
    for r in rows:
        key,comp,rank=structure(r['slices'].split())
        if r['native_parse'] and comp:
            keys.append(canonical(key))
            eligible+=int(comp==1 and rank==3)
    return (len(keys),len(set(keys)),eligible,mean([sim(Counter(x[1]),Counter(y[1]))
             for x,y in combinations(keys,2)]))


def span(x,start,end):
    return x[end]-x[start]


def pool_record(path,group,seed,arm,clock,generation,weights,mask,baseline):
    rows=generation['proposals']
    queue=read(path/'queue.json')
    counts=reference.score(path)
    receipt=read(path/'evaluation_runtime.json')
    assert len(rows)==(3 if arm=='fixed' else 6) and len(queue)==3
    assert len({r['request_id'] for r in rows})==len(rows)
    selected={r['proposal_index'] for r in queue} if arm!='fixed' else {0,1,2}
    assert len(selected)==3 and (arm=='fixed' or selected==set(generation['selected']))
    assert all(r['seed']==weights and r['sampling_seed']==seed+int(path.name[-3:]) for r in rows)
    current={r['target_id'] for r in rows}
    assert current=={generation['metrics']['target']}
    m=generation['metrics']
    patch=m.get('prefix_splices',[])
    if arm not in ('a1','a3'):
        assert not patch
    ledger={p['lane']:p for p in patch}
    assert len(ledger)==len(patch)<=2
    if baseline is not None:
        control=baseline if len(rows)==6 else baseline[:3]
        for idx,(x,y) in enumerate(zip(control,rows,strict=True)):
            for f in ('seed','sampling_seed','reconstruction_seed','tape_sha','target_id','condition'):
                assert x[f]==y[f],(group,seed,arm,idx,f)
            if idx not in ledger:
                assert reference.compact_trace([x])==reference.compact_trace([y]),(group,seed,arm,idx)
            else:
                ev=ledger[idx]
                before=ev['prefix_before'].split()
                after=ev['prefix_after'].split()
                assert x['slices'].split()[:len(before)]==before
                assert y['slices'].split()[:len(after)]==after
                donor=ev['donor_prefix'].split()
                offset=ev['offset']
                k=ev['donor_offset']
                assert before[:offset]==after[:offset] and after[offset:]==donor[k:k+12]
                g=graph_evidence(before,after)
                assert certify_splice(after,g['cut'],offset,mask,Prefix) is not None
    for r in rows:
        words=r['slices'].split()
        if r['status']=='EOS':
            assert audit_c2([*words,'<'],mask).phase=='ended'
        elif r['status']=='LENGTH_LIMIT':
            audit_c2(words,mask)
        else:
            raise AssertionError((arm,path,r['request_id'],r['status']))
    certs,unique_keys,eligible,graphdist=graph_pool(rows)
    qualified=read(path/'pools.json')[0] if (path/'pools.json').exists() else None
    b3=[read(x) for x in sorted(path.glob('draw-*.runtime.json'))]
    assert len(b3)==3
    native=sum(r['native_parse'] for r in rows)
    tokens=sum(r['forward'] for r in rows)
    stats=m.get('compatibility_calls',[])
    seconds=counts['end']-clock if counts['end'] is not None else None
    checkout=qualified['rows'] if qualified else []
    graph_changed=sum(graph_evidence(e['prefix_before'].split(),e['prefix_after'].split())['canonical_graph_changed'] for e in patch)
    return dict(group=group,seed=seed,arm=arm,pool=path.name,target=next(iter(current)),
                proposals=len(rows),native=native,topology_eligible=eligible,
                eos_count=sum(r['status']=='EOS' for r in rows),
                length_limit_count=sum(r['status']=='LENGTH_LIMIT' for r in rows),
                graph_unique=unique_keys,graph_duplicates=certs-unique_keys,
                graph_distance=graphdist,tokens=tokens,b3=len(b3),valid=counts['valid'],unique=counts['unique'],
                full=int(counts['unique']==3),joint=counts['joint'],
                formed_hit=sum(x['valid'] and x['eform_hit'] for x in checkout),
                gap_hit=sum(x['valid'] and x['gap_hit'] for x in checkout),
                distance3d=valid_pair_mean(qualified,'distance') if qualified else None,
                cell_angle_distance=valid_pair_mean(qualified,'angle_distance') if qualified else None,
                generation_s=m['wall_s'],startup_capture_s=m['capture_s'],launches=m['launches'],
                forward_calls=m.get('transformer_logical_batched_calls',1+next(
                    i for i,w in enumerate(rows[0]['slices'].split()) if w.isdecimal())+2+8*m['launches']),
                extra_prefix_calls=m.get('extra_prefix_forward_calls',0),
                extra_prefix_tokens=m.get('extra_prefix_token_count',0),
                edits=len(patch),edits_selected=len(selected & set(ledger)),edited_graph_changed=graph_changed,
                shadow_positive=len(m.get('shadow_decisions',[])),
                state_collection_s=sum(x['collection_s'] for x in stats),
                rank_screen_s=sum(x['rank_and_screen_s'] for x in stats),
                c2_candidate_s=sum(x['c2_check_s'] for x in stats),
                screening_calls=len(stats),screen_positive=sum(x['passed'] for x in stats),
                plausible_proposals=sum(x.get('nontrivial_proposals',0) for x in stats),
                shortlisted=sum(x.get('shortlisted',0) for x in stats),
                near_anchor_reject=sum(x.get('near_anchor_reject',0) for x in stats),
                coverage_reject=sum(x.get('coverage_reject',0) for x in stats),
                topology_reject=sum(x.get('topology_reject',0) for x in stats),
                novelty_reject=sum(x.get('novelty_reject',0) for x in stats),
                cert_attempts=sum(x.get('c2_attempts',0) for x in stats),
                cert_rejects=sum(x.get('c2_reject',0) for x in stats),
                kv_prefill_s=sum(e['kv_prefill_cuda_s'] for e in patch),
                kv_copy_s=sum(e['kv_copy_cuda_s'] for e in patch),
                edit_wall_s=sum(e['edit_wall_s'] for e in patch),
                b3_service_s=sum(span(x,'start','end') for x in b3),
                b3_queue_s=sum(span(x,'enqueue','start') for x in b3),
                last_b3_s=max(x['end'] for x in b3)-clock,
                d4_work_s=span(receipt['d4'],'start','end') if counts['end'] is not None else 0.0,
                d4_actual_s=receipt['d4']['end']-clock if counts['end'] is not None else None,
                delivery_s=seconds)


def bootstrap(blocks, arm, base):
    m=lambda a,k: np.asarray([sum(case[a][k] for case in block.values()) for block in blocks.values()])
    rng=np.random.default_rng(400367)
    index=rng.integers(0,len(blocks),(20000,len(blocks)))
    counts,base_counts=(m(n,'unique')[index].sum(axis=1) for n in (arm,base))
    times,base_times=(m(n,'elapsed')[index].sum(axis=1) for n in (arm,base))
    def quant(arr):
        return [float(x) for x in np.quantile(arr,[.025,.975])]
    return dict(absolute_unique=quant(counts-base_counts),
                unique_pct=quant(100*(counts/base_counts-1)),
                throughput_pct=quant(100*((counts*base_times)/(times*base_counts)-1)))


def main():
    tag=sys.argv[1] if len(sys.argv)>1 else 'live'
    locked=read(ROOT/'config/live-seal.json')['rosters']
    frozen=read(EXPS/'innovation2-q08/raw/probability.json')['checkpoints']
    mask=Masks(Grammar(read(snapshot)['stoi']))
    all_rows=[]
    blocks=defaultdict(dict)
    for group,plan in locked.items():
        if not group.startswith('dev-'):
            continue
        roster=ROOT/'config'/f'roster-{group}.json'
        assert sha256(roster.read_bytes()).hexdigest()==plan['sha256']
        for seed in plan['seeds']:
            outputs={}
            baseline={}
            for arm in ARMS:
                path=ROOT/'raw'/f'{tag}-{group}-s{seed}-{arm}'
                assert (path/'runtime.json').exists(),path
                elapsed,generated,measures=reference.arm_scores(path)
                assert read(generated/'results.json')['weights']==frozen[str(plan['checkpoint'])]
                clock=read(path/'runtime.json')['start']
                rows=[]
                for i,measurement in enumerate(measures):
                    p=path/f'pool_{i:03d}'
                    if arm=='fixed':
                        rec=dict(proposals=read(p/'queue.json'))
                    else:
                        rec=read(generated/f'proposal-ledger/{i:03d}.json')
                    rec['metrics']=measurement
                    if arm=='a0':
                        baseline[i]=rec['proposals']
                    rows.append(pool_record(p,group,seed,arm,clock,rec,plan['checkpoint'],
                                            mask,baseline[i] if arm!='a0' else None))
                assert sum(row['unique'] for row in rows)==elapsed['unique']
                assert max((r['delivery_s'] for r in rows if r['delivery_s'] is not None),default=elapsed['seconds'])==elapsed['seconds']
                summary={k:sum(r[k] for r in rows) for k in rows[0]
                         if k not in ('group','seed','arm','pool','target','distance3d','cell_angle_distance',
                                      'graph_distance','last_b3_s','d4_actual_s','delivery_s')}
                for k in ('distance3d','cell_angle_distance','graph_distance'):
                    summary[k]=mean([r[k] for r in rows if r[k] is not None])
                summary.update(elapsed=elapsed['seconds'],rate=elapsed['rate'],
                               actual_d4=max((r['d4_actual_s'] for r in rows if r['d4_actual_s'] is not None),default=None),
                               composition_count=len(rows))
                outputs[arm]=summary
                all_rows.extend(rows)
            blocks[group][seed]=outputs
    assert len(blocks)==6 and all(len(b)==3 for b in blocks.values()) and len(all_rows)==720
    whole={}
    for arm in ARMS:
        cases=[arms[arm] for seeds in blocks.values() for arms in seeds.values()]
        whole[arm]={k:sum(x[k] for x in cases) for k in cases[0] if k not in ('distance3d','cell_angle_distance','graph_distance','rate','actual_d4')}
        whole[arm]['rate']=60*whole[arm]['unique']/whole[arm]['elapsed']
    ci={f'{a}-{b}':bootstrap(blocks,a,b) for a,b in (('a1','a0'),('a3','a1'),('a3','a0'),('a3','fixed'),('shadow','a0'))}
    trial,base=whole['a3'],whole['a0']
    quantity=int((Decimal('1.05')*base['unique']).to_integral_value(rounding=ROUND_CEILING))
    rate_pass=Decimal(trial['unique'])*Decimal(str(base['elapsed']))>=Decimal('1.05')*base['unique']*Decimal(str(trial['elapsed']))
    guard=trial['valid']>=base['valid'] and trial['unique']>=base['unique'] and trial['joint']>=base['joint']
    verdict='GO' if guard and trial['unique']>=quantity and rate_pass else ('CONDITIONAL GO' if guard and trial['unique']>base['unique'] else 'STOP')
    analysis=dict(blocks=blocks,pooled=whole,ci=ci,decision=dict(status=verdict,guard=guard,
                  required_count=quantity,count_pass=trial['unique']>=quantity,rate_pass=rate_pass,
                  max_elapsed=trial['unique']*base['elapsed']/(1.05*base['unique'])))
    save(ROOT/'raw/ablation-summary.json',analysis)
    with (ROOT/'reports/W40C_Ablation_Raw_Results.csv').open('w',newline='') as f:
        writer=DictWriter(f,fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    print(analysis['decision'])
    print({k:(v['unique'],v['elapsed'],v['rate']) for k,v in whole.items()})


if __name__=='__main__':
    main()
