"""A priori selection by source composition, site count and edge count. No output, timing or solver data."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from random import Random
import json,sys,csv
W=Path(__file__).resolve().parents[1]; E=W.parent
P=E.parent/'archive/project/experiments'
R=W.parents[3]/'slices-inverse-generation'
cfg=W/'config'
read=lambda f:json.loads(f.read_bytes())
def write(f,v):
    s=json.dumps(v,ensure_ascii=False,indent=2)+'\n'
    if f.exists():assert f.read_text()==s,f
    else:f.write_text(s)
sys.path[:0]=[str(E/t/'src') for t in ['innovation2-cross-wave1','innovation2-graph-edit-wave41']]
import seal_live as seal
from build_dataset import historic_exposure
from seal import key,convert,eligible
from pymatgen.core import Composition
seal.ROOT=W
v=read(E/'innovation2-wave8/config/c2-snapshot.json')['stoi']
prior=seal.exclusions(v)
sources=historic_exposure()
prior.update(set().union(*sources.values()))
for f in list(E.glob('*/datasets/*.local.json'))+list(E.glob('*/confirmation/*.local.json'))+list(P.glob('P*/manifests/*.json')):
    if f.stat().st_size>40000000:continue
    try:z=read(f)
    except Exception:continue
    if not isinstance(z,list):continue
    for row in z:
        if not isinstance(row,dict):continue
        txt=row.get('raw') or row.get('slices') or row.get('SLICES')
        if isinstance(txt,str) and txt:prior.add(key(txt))
for f in sorted((E/'innovation2-graph-edit-wave41/config').glob('roster-*.json')):
    prior.update(key(r['raw']) for r in read(f))
for f in (R/'recovery_assets/restored/experiments').glob('P4*/manifests/*.json'):
    try:z=read(f)
    except Exception:continue
    if isinstance(z,list):
        for row in z:
            if isinstance(row,dict) and isinstance(row.get('raw'),str):prior.add(key(row['raw']))
old=read(E/'innovation2-b3-baselines-wave44/config/candidate-order.json')
w44={key(t['raw']) for g in old.values() for t in g}
prior.update(w44)
old45=E/'innovation2-b3-reuse-wave45/config'
prior.update({tuple(tuple(z) for z in row) for row in read(old45/'prior.json')})
prior.update({key(r['raw']) for g in read(old45/'candidate-order.json').values() for r in g})
prior.update({key(r['raw']) for r in read(old45/'locked-inputs.json')})
write(cfg/'prior.json',sorted(prior))
archive=E/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
with ZipFile(archive) as data, data.open('jdft_3d-8-18-2021.json') as src:records=json.load(src)
SEED=46050271
rng=Random(SEED);rng.shuffle(records)
bands={'S':(3,5),'M':(7,10),'L':(12,18)}
taken=set(prior)
roster={k:[] for k in bands}
for r in records:
    els=r['atoms']['elements']
    band=next((k for k,(a,b) in bands.items() if a<=len(els)<=b),None)
    if not band or len(roster[band])>=72 or len(set(els))<2 or not set(els)<=v.keys():continue
    comp=key(' '.join(els))
    if comp in taken:continue
    e,g=r['formation_energy_peratom'],r['optb88vdw_bandgap']
    if not (isinstance(e,(int,float)) and -3.5<e<.25 and isinstance(g,(int,float)) and 0<=g<=6):continue
    row=convert(r)
    if not row or not eligible(row) or not set(row['raw'].split())<=v.keys() or key(row['raw'])!=comp:continue
    words=row['raw'].split()
    nedge=(len(words)-next(i for i,t in enumerate(words) if t.isdecimal()))//3
    taken.add(comp)
    seed=int(sha256((str(SEED)+r['jid']).encode()).hexdigest()[:8],16)
    roster[band].append(dict(**row,id=r['jid'],seed=seed,atoms=r['atoms'],natoms=len(els),edges=nedge,formula=comp,band=band))
    if all(len(z)>=72 for z in roster.values()):break
print('prior',len(prior),{k:len(z) for k,z in roster.items()})
assert all(len(z)>=28 for z in roster.values())
write(cfg/'candidate-order.json',roster)
write(cfg/'exclusion.json',dict(n_excluded=len(prior),excluded_hash=sha256(repr(sorted(prior)).encode()).hexdigest(),
    source=seal.URL,archive_sha=sha256(archive.read_bytes()).hexdigest(),bands=bands,seed=SEED,rule='first 28 with source and encoded sites within band in each band that enter the frozen Stage 2, before invoking any optimizer. No selection by runtime or output.',known_sources=len(sources)))
