"""Match completed structure sets between paired arms with the frozen E3 comparator."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
from pathlib import Path
import sys

from pymatgen.core import Structure

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT.parents[3]/'slices-inverse-generation'
sys.path.insert(0,str(REF/'archive/project/experiments/P65_evaluation_reliability_audit/src'))
from reference65 import matcher,pair
sys.path[:0]=[str(ROOT.parent/'innovation2-routing-ablation/src'),
             str(ROOT.parent/'innovation2-routing-diverse-select/src')]
from pool_selection import structure
from canonical_voltage import canonical

MATCHER=None


def read(path):
    return json.loads(path.read_bytes())


@lru_cache(maxsize=256)
def load_cif(path):
    return Structure.from_file(path)


def representatives(run,pool):
    folder=run/f'pool_{pool:03d}'
    if not (folder/'pipeline_result.json').exists():
        return {},{}
    result=read(folder/'pipeline_result.json')['pools'][0]
    ranks={k:i for i,k in enumerate(result['selected_ids'])}
    spec=read(folder/'pools.json')[0]
    reps={}
    all_valid={}
    for item in sorted(spec['rows'],key=lambda r:ranks.get(r['id'],999)):
        if item['valid'] and item['id'] in ranks:
            all_valid[item['id']]=item
            reps.setdefault(item['e3'],item['id'])
    assert len(reps)==result['selected_unique']
    queue=read(folder/'queue.json')
    ranks={x['request_id']:x.get('proposal_index',x['draw']) for x in queue}
    generated=run.with_name(run.name+'-generate')
    original=read(generated/'results.json')['measurements'][pool]
    patched={x['lane'] for x in original.get('prefix_splices',[])}
    ledger=read(generated/f'proposal-ledger/{pool:03d}.json')['proposals']
    for r in all_valid.values():
        slot=ranks[r['id']]
        r['edited']=slot in patched
        r['proposal_slot']=slot
        words=ledger[slot]['slices'].split()
        key,components,_=structure(words)
        r['final_graph_key']=canonical(key) if components else None
    return all_valid,{j:all_valid[j] for j in reps.values()}


def match_tasks(job):
    global MATCHER
    if MATCHER is None:
        MATCHER=matcher()
    group,seed,pool,comparator,trial=job
    baseline=ROOT/'raw'/f'live-{group}-s{seed}-{comparator}'
    treatment=ROOT/'raw'/f'live-{group}-s{seed}-{trial}'
    (a,primary_reps),(b,trial_reps)=(representatives(path,pool) for path in (baseline,treatment))
    folder=baseline.with_name(baseline.name+'-generate')
    base_words=read(folder/f'proposal-ledger/{pool:03d}.json')['proposals']
    matrix={}
    for left,r in a.items():
        for right,s in b.items():
            try:
                if r.get('geom_sha') and r['geom_sha']==s.get('geom_sha'):
                    same,asymmetric=True,False
                else:
                    same,asymmetric=pair(MATCHER,load_cif(r['cif']),load_cif(s['cif']))
                matrix[left,right]='asymmetric' if asymmetric else 'match' if same else 'different'
            except (OSError,ValueError) as e:
                matrix[left,right]=f'unknown:{type(e).__name__}'
    new=[]
    lost=[]
    unknown=0
    for j,r in trial_reps.items():
        checks=[matrix[i,j] for i in a]
        if all(c=='different' for c in checks):
            words=base_words[r['proposal_slot']]['slices'].split()
            key,components,_=structure(words)
            peer=canonical(key) if components else None
            graph_changed=bool(peer is not None and r['final_graph_key'] is not None and r['final_graph_key']!=peer)
            new.append(dict(id=r['id'],edited=r['edited'],geom_sha=r['geom_sha'],graph_changed=graph_changed))
        elif any(c not in ('match','different') for c in checks):
            unknown+=1
    for i,r in primary_reps.items():
        checks=[matrix[i,j] for j in b]
        if all(c=='different' for c in checks):
            lost.append(r['id'])
    entries=[dict(baseline=a[i]['id'],trial=b[j]['id'],outcome=value) for (i,j),value in matrix.items()]
    return dict(group=group,seed=seed,pool=pool,arms=f'{trial}-{comparator}',new=new,lost=lost,unknown=unknown,
                baseline_selected=len(primary_reps),trial_selected=len(trial_reps),matches=entries)


def main():
    pairs=(('a0','a1'),('a1','a3'),('a0','a3'))
    ledger=read(ROOT/'config/live-seal.json')['rosters']
    jobs=[(name,seed,pool,base,trial) for name,b in ledger.items() if name.startswith('dev-')
          for seed in b['seeds'] for pool in range(b['count']) for base,trial in pairs]
    with ProcessPoolExecutor(max_workers=4) as workers:
        reports=list(workers.map(match_tasks,jobs,chunksize=8))
    totals=defaultdict(Counter)
    for r in reports:
        totals[r['arms']].update(pairs=1,new=len(r['new']),lost=len(r['lost']),
                                 changed_input_new=sum(x['edited'] for x in r['new']),
                                 changed_input_graph_and_new=sum(x['edited'] and x['graph_changed'] for x in r['new']),
                                 unknown=r['unknown'],new_pools=int(bool(r['new'])))
    data=dict(totals=totals,rows=reports)
    (ROOT/'raw/cross-arm-e3.json').write_text(json.dumps(data,indent=2)+'\n')
    print(dict(totals))


if __name__=='__main__':
    main()
