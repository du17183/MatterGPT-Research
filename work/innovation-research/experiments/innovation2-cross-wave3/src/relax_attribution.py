"""Verify whether prospective failed voltage edits were already duplicates before relaxation."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

from pymatgen.core import Structure
from sympy import Matrix
from sympy.matrices.normalforms import hermite_normal_form

from cycle import ROOT, WAVE1, design, edit_rev, edges_only, read
REFERENCE = ROOT.parents[1]/'archive/project/experiments/P65_evaluation_reliability_audit/src'
sys.path.insert(0,str(REFERENCE))
from reference65 import matcher, pair


def equivalent(before, after, n):
    i,j=edit_rev(before,after)
    b,v=design(before,n)
    _,after_v=design(before,n)
    assert i!=j
    after_v[[i,j]]=after_v[[j,i]]
    adjacency=[[] for _ in range(n)]
    for e,(u,w,_) in enumerate(before):
        adjacency[u].append((w,e,1))
        adjacency[w].append((u,e,-1))
    potentials=[None]*n
    potentials[0]=([0,0,0],[0,0,0])
    pending=[0]
    while pending:
        u=pending.pop()
        for w,e,sign in adjacency[u]:
            if potentials[w] is None:
                potentials[w]=tuple([a+sign*int(d) for a,d in zip(voltage,shifts[e])]
                                    for voltage,shifts in zip(potentials[u],(v,after_v)))
                pending.append(w)
    assert all(x is not None for x in potentials)
    keys=[]
    for side, shifts in enumerate((v,after_v)):
        matrix=[[int(value)+potentials[u][side][k]-potentials[w][side][k]
                 for k,value in enumerate(shifts[e])]
                for e,(u,w,_) in enumerate(before)]
        keys.append(hermite_normal_form(Matrix(matrix)))
    assert all(key.cols==3 for key in keys)
    return keys[0]==keys[1]


def main():
    engine=matcher()
    rows=[]
    forced=Counter()
    for run in sorted((WAVE1/'raw').glob('live-dev-*-edit')):
        if not (run/'runtime.json').is_file():
            continue
        gen=run.with_name(run.name+'-generate')
        for pool in sorted(run.glob('pool_*')):
            result=pool/'pools.json'
            if not result.is_file():
                continue
            candidates=read(result)[0]['rows']
            queue=read(pool/'queue.json')
            i=pool.name.split('_')[-1]
            log=read(gen/'edit-ledger'/f'{i}.json')
            if not log['edited_lanes']:
                continue
            ep=read(pool/'evaluation/work/endpoint_records.json')
            for jj,item in enumerate(queue):
                if item.get('proposal_kind')!='joint_voltage':
                    continue
                lane=next((k for k in log['edited_lanes'] if log['original'][k]['request_id']==item['proposal_request_id']),None)
                assert lane is not None
                head,before=edges_only(log['original'][lane]['slices'].split())
                _,after=edges_only(item['slices'].split())
                alias=equivalent(before,after,len(ep[jj]['atom_symbols']))
                forced['edits']+=1
                forced['same_fixed_edge_winding_module']+=alias
                rows.append(dict(block=run.name,target=ep[jj]['target_id'],edited_slot=jj,
                                 alias_certified=alias,final_valid=candidates[jj]['valid']))
            conformations=[]
            for j in range(3):
                p=pool/f'draw-{j:03d}/before_relax.json'
                conformations.append(Structure.from_dict(read(p)) if p.is_file() else None)
            for a,b in combinations(range(3),2):
                x,y=candidates[a],candidates[b]
                if not (x['valid'] and y['valid'] and x['e3']==y['e3'] and
                        (queue[a].get('proposal_kind') or queue[b].get('proposal_kind'))):
                    continue
                forced['matching_final_pairs_involving_edit']+=1
                if conformations[a] is None or conformations[b] is None:
                    forced['stage_unknown']+=1
                    continue
                same,asymmetric=pair(engine,conformations[a],conformations[b])
                forced['matching_before_relax']+=bool(same)
                forced['first_observed_matching_after_relax']+=not same
                forced['stage_asymmetry']+=bool(asymmetric)
    (ROOT/'raw/relax-attribution.json').write_text(json.dumps(dict(summary=forced,edits=rows),indent=2)+'\n')
    print(dict(forced))


if __name__=='__main__':
    main()
