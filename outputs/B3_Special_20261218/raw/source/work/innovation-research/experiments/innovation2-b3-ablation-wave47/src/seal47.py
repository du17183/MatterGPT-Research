from pathlib import Path
import json,hashlib,random,collections
home=Path(__file__).resolve().parents[1]
f=home.parent/'innovation2-b3-confirmation-wave46'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):
    with (home/p).open('x') as h:json.dump(x,h,indent=2)
assert sha(f/'config/locked-inputs.json')==sha(home/'config/locked-inputs.json')
assert sha(f/'env/strict/build/batch_reduce.so')==sha(home/'env/strict/build/batch_reduce.so')
assert sha(f/'W46_SHA256SUMS')==sha(home/'config/W46_SHA256SUMS')
for fl in (home/'src').glob('*'):
    if (f/'src'/fl.name).is_file():assert sha(fl)==sha(f/'src'/fl.name)
arms='W N T G GR R B X Y Z M D'.split()
seed=470501
rng=random.Random(seed)
def rotations():
    out=[]
    for n in range(7):
        v=arms.copy();rng.shuffle(v)
        out.extend(v[i:]+v[:i] for i in range(12))
    rng.shuffle(out)
    return out
cases=read(home/'config/locked-inputs.json')
rot={p:rotations() for p in ('native','hard')}
buckets=[[],[]]
for j in range(0,84,28):
    ids=list(range(j,j+28));rng.shuffle(ids)
    buckets[0]+=ids[:14];buckets[1]+=ids[14:]
plan={}
for lane,ids in zip('LR',buckets):
    jobs=[];rng.shuffle(ids)
    reverse=[True,False]*21;rng.shuffle(reverse)
    for i,rv in zip(ids,reverse):
        for p in (['hard','native'] if rv else ['native','hard']):
            for pos,a in enumerate(rot[p][i]):
                jobs.append(dict(i=i,protocol=p,arm=a,pos=pos))
    plan[lane]=jobs
assert len({(r['i'],r['arm'],r['protocol']) for j in plan.values() for r in j})==2016
save('config/plan.json',plan)
files=[p for glob in ('config/*','src/*','env/*.so','env/strict/build/*.so','reports/W47_Protocol.md','raw/smoke.log','raw/build.log') for p in home.glob(glob) if p.is_file()]
save('config/seal.json',dict(seed=seed,cores={'L':[2,4,6,12],'R':[0,8,10,14]},files={str(p.relative_to(home)):sha(p) for p in sorted(files)}))
print('sealed',len(files),'files and',sum(map(len,plan.values())),'requests')
