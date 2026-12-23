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
        assert row['natoms']==sig['n'] and row['edges']==sig['e']
        assert 3*(sig['n']-1)<sig['d']<=3*sig['n']
        cases.append(row|dict(identity=sig))
        n+=1
        if n==4:break
    assert n==4
assert len({str(row['formula']) for row in cases})==12
save(CFG/'locked-inputs.json',cases)
rng=random.Random(440271)
sched=[]
for r in range(3):
    indices=list(range(12));rng.shuffle(indices)
    arms=['A0','A1','A2','A3']
    # Each four-case block is a randomized, position-balanced Latin square.
    for i in range(0,12,4):
        rng.shuffle(arms)
        offs=list(range(4));rng.shuffle(offs)
        for t,k in enumerate(offs):
            for a in (arms[k:]+arms[:k]):
                sched.append(dict(index=indices[i+t],rep=r,arm=a))
save(CFG/'schedule.json',sched)
