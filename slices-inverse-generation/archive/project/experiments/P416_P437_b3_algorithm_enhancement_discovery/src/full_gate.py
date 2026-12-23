"""Assess strict correctness and target-paired development/confirmation speed."""
from collections import defaultdict
from csv import DictReader
from pathlib import Path
import json
import sys

import numpy as np
from registry import ROOT,write_csv


def intervals(old,new):
    old=np.asarray(old);new=np.asarray(new)
    rng=np.random.default_rng(416437)
    indices=rng.integers(0,len(old),size=(20000,len(old)))
    dist=1-new[indices].sum(1)/old[indices].sum(1)
    return 1-new.sum()/old.sum(),*np.quantile(dist,[.025,.975])


def read_rows(path):
    with path.open(newline='') as f:return list(DictReader(f))


def assess(phase):
    data=read_rows(ROOT/'full'/phase/'paired_receipts.csv')
    grouped=defaultdict(dict)
    raw={r['receipt']:json.loads((ROOT/r['receipt']).read_text()) for r in data}
    for r in data:
        mode,variant=r['arm'].split('_',1)
        grouped[mode][(r['case'],variant)]=r
    pairs,summaries=[],[]
    for mode,d in sorted(grouped.items()):
        cases={k for k,v in d}
        incumbent='original'
        controls=['original','broadcast']
        for v in sorted({v for k,v in d}):
            if v!='original':
                for ref in controls:
                    if v==ref:continue
                    model,tgt=[],[]
                    for k in sorted(cases):
                        old=d[k,ref];new=d[k,v]
                        matched={c:old[c]==new[c] for c in ('status','physical','trajectory','gradient','objective','pose','stop','cif','final_geometry')}
                        old_receipt,new_receipt=raw[old['receipt']],raw[new['receipt']]
                        matched['force_calls']=old_receipt.get('force_calls')==new_receipt.get('force_calls')
                        matched['force_output']=old_receipt.get('native_forces')==new_receipt.get('native_forces')
                        ok=all(matched.values()) and old['status']!='WORKER_FAILURE'
                        pairs.append(dict(phase=phase,protocol=mode,candidate=v,reference=ref,case=k,**matched,all_equal=ok,
                                          original_wall_s=old['wall_s'],new_wall_s=new['wall_s'],original_stage2_s=old['stage2_s'],new_stage2_s=new['stage2_s'],
                                          reason='' if ok else 'failed original/result parity',reached_stage2=int(old['n_solvers'])>0))
                        model.append(new);tgt.append(old)
                    subset=[r for r in pairs if r['protocol']==mode and r['candidate']==v and r['reference']==ref]
                    runtime=intervals([float(z['wall_s']) for z in tgt],[float(z['wall_s']) for z in model])
                    old=[float(z['stage2_s']) for z in tgt]
                    stage=intervals(old,[float(z['stage2_s']) for z in model]) if sum(old)>0 and min(old)>0 else (None,None,None)
                    summaries.append(dict(phase=phase,protocol=mode,candidate=v,reference=ref,n=len(subset),
                       reached_stage2=sum(r['reached_stage2'] for r in subset),cifs=sum(bool(r['cif']) for r in tgt),
                       exact=sum(r['all_equal'] for r in subset),full_gain=runtime[0],full_lo=runtime[1],full_hi=runtime[2],
                       stage2_gain=stage[0],stage2_lo=stage[1],stage2_hi=stage[2],
                       passed=all(r['all_equal'] for r in subset) and sum(r['reached_stage2'] for r in subset)>=.75*len(subset)
                             and runtime[0]>=.05 and runtime[1]>0))
    full=ROOT/'full'/phase
    write_csv(full/'parity_pairs.csv',pairs)
    write_csv(full/'effects.csv',summaries)
    if phase=='development':
        eligible=[m for m in ('numpy','aot','gather','compress') if
                  all(any(r['passed'] and r['protocol']==mode and r['reference']==ref and r['candidate']==m for r in summaries)
                      for mode in ('native','hard') for ref in ('original','broadcast'))]
        # A candidate is stronger only if it also clears the comparison with an
        # eligible simpler implementation under the same fold and CPU pairing.
        plan=json.loads((ROOT/'manifests/development_admission.json').read_text())
        eligible=[m for m in eligible if m in plan['methods']]
        r=dict(admitted=eligible[:2],phase=phase,threshold_reduction=.05,confidence_level=.95)
        file=ROOT/'manifests/full_development_gate.json'
        with file.open('x') as f:json.dump(r,f,indent=2);f.write('\n')
        from hashlib import sha256
        file.with_suffix('.sha256').write_text(sha256(file.read_bytes()).hexdigest()+'  manifests/'+file.name+'\n')
    for r in summaries:
        print(r['protocol'],r['candidate'],r['reference'],r['exact'],'/',r['n'],r['full_gain'],r['full_lo'],r['full_hi'],r['passed'],flush=True)


if __name__=='__main__':assess(sys.argv[1])
