"""Compare representation proxies and the frozen Net cycle/metric path on real candidates."""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

from gauge import POLICIES,read_edges,reslice,solve

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
WORKSPACE=ROOT.parents[3]
FROZEN=WORKSPACE/'slices-inverse-generation/recovery_assets/restored/repositories/SLICES-v4.0.2/src'
sys.path.insert(0,str(FROZEN))
from slices.tobascco_net import Net


def net(e):
    graph=[(str(a+1),str(b+1),dict(label=f'e{i+1}')) for i,(a,b,z) in enumerate(e)]
    instance=Net(graph,dim=3)
    instance.voltage=np.asarray([z for _,_,z in e])
    np.random.seed(4931)
    instance.simple_cycle_basis()
    try:
        if instance.get_lattice_basis()!=1:
            return [instance.cycle_rep,None,None]
        instance.get_cocycle_basis()
        instance.periodic_rep=(np.concatenate((instance.cycle_rep,instance.cocycle_rep),axis=0)
                               if instance.cocycle is not None else instance.cycle_rep)
        instance.get_metric_tensor()
        return [instance.cycle_rep,instance.metric_tensor,instance.lattice_arcs]
    except (ValueError,TypeError,KeyError,IndexError,np.linalg.LinAlgError):
        return [instance.cycle_rep,None,None]


def read(path):
    return json.loads(path.read_bytes())


def panel():
    for wave in (4,7,8,9,10,11,12,13,14):
        raw=EXPS/f'innovation2-cross-wave{wave}'/'raw'
        tag='verified' if wave==7 else 'live'
        if not all((raw/f'{tag}-dev-{group}-six/runtime.json').exists() for group in 'abc'):
            continue
        for group in 'abc':
            run=raw/f'{tag}-dev-{group}-six-generate'/'proposal-ledger'
            for p in sorted(run.glob('*.json')):
                for row in read(p)['proposals']:
                    if row['eligible'] and row['kept_slot'] is not None:
                        yield wave,group,row


def metrics(edges):
    return dict(l1=sum(abs(w) for _,_,z in edges for w in z),
                nonzero=sum(any(z) for _,_,z in edges),
                multilinear=sum(sum(bool(w) for w in z)>1 for _,_,z in edges))


def main():
    matrix={f'{weight}|{order}':Counter() for weight,order in POLICIES}
    examples=[]
    rows=list(panel())
    assert len(rows)>=300
    for wave,group,row in rows:
        head,atoms,edges=read_edges(row['slices'])
        original=metrics(edges)
        changed=[]
        for weight,order in POLICIES:
            _,out=solve(atoms,edges,weight,order)
            if out==edges:
                continue
            key=f'{weight}|{order}'
            m=metrics(out)
            add=matrix[key]
            add.update(changed=1,**{f'{k}_saved':original[k]-m[k] for k in m})
            # One real representationally altered example per graph, at most 96.
            if len(examples)<96:
                changed.append((original['l1']-m['l1'],key,out))
        if changed:
            difference,key,out=max(changed,key=lambda v:(v[0],v[1]))
            try:
                a,b=net(edges),net(out)
                match=['UNKNOWN' if u is None or v is None or not np.all(np.isfinite(u)) or not np.all(np.isfinite(v))
                       else 'EXACT' if np.array_equal(u,v) else 'DIFFERENT' for u,v in zip(a,b,strict=True)]
            except (ValueError,TypeError,KeyError,IndexError,np.linalg.LinAlgError) as exc:
                match=['UNKNOWN']
                print('Net diagnostic',row['target_id'],str(exc))
            examples.append(dict(wave=wave,group=group,target=row['target_id'],slot=row['proposal_index'],
                                 policy=key,metrics_before=original,metrics_after=metrics(out),
                                 net_result=match,source=row['slices'],transformed=reslice(head,out)))
    root=dict(graphs=len(rows),policies=matrix,net_comparison=examples)
    assert len(matrix)==50
    print(len(rows),'reconstructed eligible proposal graphs')
    print(Counter(tuple(x['net_result']) for x in examples))
    for k,v in sorted(matrix.items(),key=lambda kv:-kv[1]['l1_saved'])[:6]:
        print(k,dict(v))
    (ROOT/'raw/screen.json').write_text(json.dumps(root,indent=2)+'\n')


if __name__=='__main__':
    main()
