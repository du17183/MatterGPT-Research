from pathlib import Path
import json,hashlib
from collections import Counter
p=Path(__file__).resolve().parents[1]
read=lambda name:json.loads((p/name).read_bytes())
assert not (p/'config/sealed.json').exists()
assert read('raw/precheck/checks.json')['clean']
cases=read('config/locked-inputs.json'); old=read('../innovation2-b3-baselines-wave44/config/candidate-order.json')
prior={str(a) for a in read('config/prior.json')}
keys={str(a['formula']) for a in cases}
assert not (keys & prior) and len(keys)==48
assert not keys & {str(a['formula']) for g in old.values() for a in g}
assert Counter(c['band'] for c in cases)==dict(S=16,M=16,L=16)
r=read('config/schedule.json')
assert len(r)==576 and len({(a['rep'],a['arm'],a['index']) for a in r})==576
assert all(Counter(x['arm'] for x in r[i::4])==dict(A1=36,A2=36,A3=36,A5=36) for i in range(4))
paths=list((p/'src').glob('*'))+list((p/'config').glob('*'))+[p/'env/strict/build/batch_reduce.so',p/'env/freeze-E1.txt']
s=dict(sources={str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(paths)},
    design='W45 CPU development, 48 new reduced compositions. Source & actual primitive site bands 3-5,7-10,12-18; first 16 eligible per stratum before optimization; exclude all W44 candidates and known earlier keys.',
    main='P96 reconstruction entry to return, native protocol, all attempted cases included. E1, 3 persistent process workers. Compare A5 vs A1 primary, A3 and A2 secondary. Three repeats, Latin-balanced random order. Once-only pool and pair startup separate, sensitivity includes setup.',
    arms={'A1':'ordered SciPy 1.16.3 D01 workers','A2':'NumPy vector map','A3':'frozen strict-build original B3','A5':'same code with two process-owned SLICES objects'},
    stats='1 - sum of per-case median A5 time / sum of baseline medians. 20000 paired composition bootstrap draws stratified 16/16/16. Also CPU, GC, optimizer, nonoptimizer, quantiles and repeats. No threshold change.',
    bootstrap=450278,resources='2,4,6,12; BLAS/OMP 1, GC enabled. Strict shared object from W44, installed reducer excluded.',
    guards='Same inputs, aims for exact physical values, gradients, trajectory, endpoint, budget, stop, CIF and structure. All arms vs A1, independent serial D01 solver reference for all 48.',
    strict='Separate Stage 2: all 48 at 15000, B3 and A5 vs ordered workers with whole-FG reservation; controlled boundaries d, d+1, 2d+1 and 2d+2. Historical 36D witness extras. Same receipt denominators. No hard-protocol speed inference.',
    scope='No training, GPU, R3, new official gate or W46.')
(p/'config/sealed.json').write_text(json.dumps(s,indent=2)+'\n')
