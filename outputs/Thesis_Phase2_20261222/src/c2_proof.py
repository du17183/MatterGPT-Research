"""Finite-state check of exact minimum cost in the coverage-only abstraction."""
from pathlib import Path
p=Path('src/c2.py');exec(compile(p.read_text().split('prefix=[];alt=')[0],str(p),'exec'))
from functools import lru_cache
out=[]
for n in range(1,9):
    full=(1<<n)-1
    # Cost to the first completely covered edge boundary; excludes EOS.
    @lru_cache(None)
    def dist(b):
        if b==full:return 0
        return 3+min(dist(z) for u in range(n) for w in range(n) if (z:=b|(1<<u)|(1<<w))!=b)
    states=actions=errors=0
    for b in range(full+1):
        assert dist(b)==lower_bound(n-b.bit_count())
        for phase in ('edge','second','image'):
            for u in range(n) if phase!='edge' else [None]:
                for w in range(n) if phase=='image' else [None]:
                    state=Prefix(g);state.phase=phase;state.n=n;state.u=u;state.v=w;state.coverage_bits=b
                    costs={tok:cut for cut,toks in m.cutoffs(m.keys(state)) for tok in toks}
                    if phase=='edge':
                        expected={m.index_ids[i]:3+min(dist(b|(1<<i)|(1<<j)) for j in range(n)) for i in range(n)}
                        if b==full:expected[eos]=0
                    elif phase=='second':
                        expected={m.index_ids[i]:2+dist(b|(1<<i)|(1<<u)) for i in range(n)}
                    else:expected={tok:1+dist(b|(1<<w)|(1<<u)) for tok in m.edge_ids}
                    states+=1;actions+=len(expected);errors+=int(costs!=expected)
    assert not errors
    out.append(dict(nodes=n,subsets=full+1,states=states,action_cutoffs=actions,state_errors=errors))
write('raw/c2_verified.csv',out)
print(out[-1],sum(x['states'] for x in out),sum(x['action_cutoffs'] for x in out))

