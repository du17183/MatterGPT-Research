from pathlib import Path
import json,hashlib,random,collections,sys
p=Path(__file__).resolve().parents[1]
def read(name):return json.loads((p/name).read_bytes())
def h(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def put(name,x):
    with (p/name).open('x') as f:json.dump(x,f,indent=2)
for line in (p/'config/prereg.sha256').read_text().splitlines():
    assert h(p/line[66:])==line[:64]
r=read('config/locked-inputs.json')
assert len(r)==84 and collections.Counter(a['band'] for a in r)==dict(S=28,M=28,L=28)
hist={str(a) for a in read('config/prior.json')}
keys={str(a['formula']) for a in r}
assert len(keys)==84 and not keys&hist
for w in ['innovation2-b3-baselines-wave44','innovation2-b3-reuse-wave45']:
    old=read('../'+w+'/config/candidate-order.json')
    assert not (keys & {str(a['formula']) for g in old.values() for a in g})
    assert not ({a['id'] for a in r}&{a['id'] for g in old.values() for a in g})
for a in r:
    assert a['identity']['input_sha']==hashlib.sha256(a['raw'].encode()).hexdigest()
src=p.parent/'innovation2-b3-reuse-wave45/src'
for name in ('runtime44.py','strict44.py','pools44.py','compare45.py','resident45.py','base.sh'):
    assert h(src/name)==h(p/'src'/name)
assert (src/'strict_p96.py').read_text().startswith((p/'src/worker_strict46.py').read_text())
assert (p/'raw/smoke.log').read_text().count(' hard ')==8
seed=46050373
rng=random.Random(seed)
sets=[[],[]]
for start in (0,28,56):
    a=list(range(start,start+28));rng.shuffle(a)
    for k in (0,1):sets[k]+=a[14*k:14*k+14]
def sequences():
    # Ten complete 4x4 Latin squares and two extra balanced rotations.
    q=[]
    for j in range(11):
        arms=['A1','A2','A3','A5'];rng.shuffle(arms)
        for n in range(4):q.append(arms[n:]+arms[:n])
    q=q[:42];rng.shuffle(q);return q
order={'L':[],'R':[]}
for rep in range(3):
    for index,lane in enumerate(('L','R')):
        a=sets[(index+rep)%2].copy();rng.shuffle(a)
        ranks={k:sequences() for k in ('native','hard')}
        flip=[False,True]*21;rng.shuffle(flip)
        for j,i in enumerate(a):
            modes=['native','hard']
            if flip[j]:modes.reverse()
            for pr in modes:
                for pos,arm in enumerate(ranks[pr][j]):
                    order[lane].append(dict(i=i,rep=rep,protocol=pr,arm=arm,pos=pos,protocol_first=pr==modes[0]))
assert len({(r['rep'],r['i'],r['protocol'],r['arm']) for a in order.values() for r in a})==2016
assert all(len(a)==1008 for a in order.values())
put('config/order.json',order)
files=list((p/'src').glob('*'))+list((p/'config').glob('*'))+[p/'reports/W46_Preregistration.md',p/'env/strict/build/batch_reduce.so',p/'raw/smoke.log']
files+=list((p/'raw/admission').glob('*/input.pkl'))+list((p/'raw/admission').glob('*/identity.json'))
put('config/seal46.json',dict(cores={'L':[2,4,6,12],'R':[0,8,10,14]},seed=seed,files={str(f.relative_to(p)):h(f) for f in sorted(files)}))
print('PASS',len(r),'rows',len(hist),'exclusions',len(files),'sealed files')
