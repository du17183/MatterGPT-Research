from runtime44 import *
import random
prior=read(CFG/'candidate-order.json')
out=RAW/'admission'
assert not (CFG/'locked-inputs.json').exists()
b=start(out/'init')
cases=[]
for label,rows in prior.items():
    n=0
    for row in rows:
        row=dict(row,raw=' '.join(row['raw'].split()))
        sig=capture(b,row,out/row['id'])
        print('preflight',label,row['id'],sig and (sig['d'],sig['e']),flush=True)
        if not sig:continue
        # Record the two numbers separately. The frozen parser canonicalizes repeated edges.
        if row['edges']!=sig['e']:
            ts=row['raw'].split()[-3*row['edges']:]
            unique=set()
            for a,c,s in zip(ts[0::3],ts[1::3],ts[2::3]):
                unique.add(min((a,c,s),(c,a,s.translate(str.maketrans('+-','-+')))))
            print('declared/normalized/actual',row['id'],row['edges'],len(unique),sig['e'])
        row['actual_edges']=sig['e']
        low,high=read(CFG/'exclusion.json')['bands'][label]
        if not low<=sig['n']<=high:
            print('primitive site count outside band',row['id'],sig['n']);continue
        assert 3*(sig['n']-1)<sig['d']<=3*sig['n']
        cases.append(row|dict(identity=sig))
        n+=1
        if n==28:break
    assert n==28
assert len({str(row['formula']) for row in cases})==84
save(CFG/'locked-inputs.json',cases)
