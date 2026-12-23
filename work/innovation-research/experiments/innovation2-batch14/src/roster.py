from paths14 import *
import random,ast
from zipfile import ZipFile
sys.path[:0]=[str(E/'innovation2-cross-wave1/src'),str(E/'innovation2-graph-edit-wave41/src')]
import seal_live as s
from build_dataset import historic_exposure
s.ROOT=B
v=read(D/'dataset.json')
prior=set().union(*(z for k,z in historic_exposure().items() if B.name not in k))
prior.update(s.exclusions(ST))
for f in E.glob('innovation2-*-wave4[567]/config/candidate-order.json'):
 for group in read(f).values():prior.update(s.key(row['raw']) for row in group if isinstance(row,dict) and 'raw' in row)
for k in read(next(E.glob('*wave46/config/prior.json'))):prior.add(tuple(map(tuple,k)))
prior.update(ast.literal_eval(z['formula']) for z in rows(D/'clean.csv'))
seen=prior.copy()
archive=E/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
with ZipFile(archive) as z, z.open('jdft_3d-8-18-2021.json') as f:records=json.load(f)
rng=random.Random(14122527);rng.shuffle(records)
panels={2:[],3:[],4:[]};meta=read(C/'headers.json');order=read(C/'order.json')
for r in records:
 # only formula and properties retained, no coordinates or structural fields
 comp=s.key(' '.join(r['atoms']['elements']));n=len(comp)
 if n not in panels or comp in seen or len(panels[n])>=3*s.SPLIT[n]:continue
 en,gap=r['formation_energy_peratom'],r['optb88vdw_bandgap']
 if not(isinstance(en,(float,int)) and -3.5<en<.25 and isinstance(gap,(float,int)) and 0<=gap<=6):continue
 if not set(dict(comp))<=set(v['train_types']):continue
 # choose count using stoichiometry only, not the source cell multiplicity
 n0=sum(k for x,k in comp)
 if n0>20:continue
 mult=1
 opts=[j for j in range(1,21//n0+1) if str(sorted(k*j for x,k in comp)) in meta and n0*j<=20]
 if opts:mult=min(opts,key=lambda j:(abs(n0*j-10),j))
 a=sorted([x for x,k in comp for _ in range(k*mult)],key=lambda x:(order[x],x))
 ix=str(sorted(Counter(a).values()))
 h,phase=meta.get(ix,meta.get(str(len(a)),meta['fallback']))
 row=dict(structure_group=r['jid'],composition=' '.join(sorted(dict(comp))),property=float(en),phase=phase,gap=float(gap),raw=' '.join([h,*a,'0']),split='jarvis-dft-3d-2021',formula=comp,multiplicity=mult)
 assert s.key(row['raw'])==comp
 panels[n].append(row);seen.add(comp)
 if sum(map(len,panels.values()))==24:break
assert len(seen)-len(prior)==24
out={}
for j in range(3):
 p=[x for n,k in s.SPLIT.items() for x in panels[n][k*j:k*j+k]];rng.shuffle(p);assert len(p)==8
 dest=C/f'roster-{j}.json';save(dest,p)
 out[j]=dict(sha=sha(dest.read_bytes()),trials=[14449000+j*1024,14559000+j*1024],sizes=[len(x['raw'].split())-1 for x in p])
save(C/'roster_manifest.json',dict(jarvis=sha(archive.read_bytes()),excluded=len(prior),new=24,overlap=0,blocks=out))
print(read(C/'roster_manifest.json'))
