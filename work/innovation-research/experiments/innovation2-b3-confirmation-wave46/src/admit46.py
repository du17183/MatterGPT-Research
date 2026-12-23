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
        assert row['edges']==sig['e']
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
