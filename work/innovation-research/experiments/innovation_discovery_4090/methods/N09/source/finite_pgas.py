"""Check particle Gibbs with ancestor sampling against exactly enumerated paths."""
from itertools import product
from pathlib import Path
import json
import sys
from time import perf_counter
import numpy as np

destination=Path(sys.argv[1])
destination.mkdir(exist_ok=True)
T=5
K=3
nparticles=6
paths=np.array(list(product(range(K),repeat=T)),dtype=np.int64)
transition=np.array([[.75,.16,.09],[.05,.87,.08],[.10,.10,.80]])
start=np.array([.35,.45,.20])
# The finite support predicate represents monotonic topology coverage and an
# allowable final edge class. This is a toy distribution, without a crystal LM.
def terminal(paths):
    coverage=np.column_stack([(paths==i).any(axis=1) for i in range(K)]).all(axis=1)
    allowed=coverage & (paths[:,-1]!=1)
    return allowed.astype(float)*(1.+.8*(paths[:,2]==2))
def suffix_probability(segment):
    return np.prod(transition[segment[:,:-1],segment[:,1:]],axis=1)

target=start[paths[:,0]]*suffix_probability(paths)*terminal(paths)
target/=target.sum()
Kpow=K**np.arange(T-1,-1,-1)
results=[]
for use_ancestor in (False,True):
    for seed in range(3):
        began=perf_counter()
        rng=np.random.default_rng(446+seed)
        active=paths[np.argmax(target)]
        hist=np.zeros(len(paths),dtype=np.int64)
        moves=changes=0
        for i in range(9000):
            state=np.empty((nparticles,T),dtype=np.int64)
            state[:-1,0]=rng.choice(K,size=nparticles-1,p=start)
            state[-1,0]=active[0]
            for t in range(1,T):
                parent=rng.integers(0,nparticles,size=nparticles)
                parent[-1]=nparticles-1
                if use_ancestor:
                    concatenated=np.column_stack((state[:,:t],np.repeat(active[t:][None,:],nparticles,axis=0)))
                    w=suffix_probability(concatenated[:,t-1:])*terminal(concatenated)
                    assert w.sum()>0
                    parent[-1]=rng.choice(nparticles,p=w/w.sum())
                state[:,:t]=state[parent,:t]
                transition_cut=transition[state[:-1,t-1]].cumsum(axis=1)
                state[:-1,t]=(rng.random(nparticles-1)[:,None]>transition_cut).sum(axis=1)
                state[-1,t]=active[t]
            p=terminal(state)
            assert p.sum()>0
            sample=state[rng.choice(nparticles,p=p/p.sum())].copy()
            if i>=1000:
                hist[int(sample@Kpow)]+=1
                moves+=int((sample!=active).any())
                changes+=1
            active=sample
        estimate=hist/hist.sum()
        results.append(dict(arm="PGAS" if use_ancestor else "PG",seed=seed,total_variation=float(.5*np.abs(estimate-target).sum()),
                            movement_rate=moves/changes,invalid_mass=float(estimate[target==0].sum()),wall_s=perf_counter()-began))
(destination/"exact_finite_state.json").write_text(json.dumps(dict(paths=len(paths),valid_paths=int((target>0).sum()),
      toy_only=True,results=results),indent=2)+"\n")
