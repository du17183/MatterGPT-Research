"""Check only the completed early EOS strings. Never invoke a reconstruction."""
from pathlib import Path
import os,sys,json,csv,hashlib
sys.path.insert(0,os.environ['W47']+'/src')
import runtime44
os.environ['SLICES_MODEL_CACHE']=str(Path('build/nequip').resolve())
from slices.core import SLICES
from graph53 import parse
from matrix_solver import validated_edges
import inspect
A=Path(os.environ['A']);T=Path(os.environ['T'])
print(inspect.getfile(parse),inspect.getfile(validated_edges),inspect.getfile(SLICES))
p=SLICES(relax_model='none')
v={i:w for w,i in json.loads(next(A.glob('P100_*/manifests/vocabulary.json')).read_bytes()).items()}
rows={r['request_id']:r for r in json.load(open(T/'raw/P116/data/test/generated.json')) if r['policy']=='C2'}
tt=list(csv.DictReader(open('raw/teacher.csv')))
assert len(tt)==3072*8
records=[]
for r in tt:
    if r['remove'] not in ['id','stop','bound','tail','allbudget','static'] or r['reason'] not in ['id','stop','bound','tail']:continue
    a=rows[r['request']];j=int(r['position']);seq=a['token_ids'][:j]
    n=len(a['atom_symbols']);offset=len(a['prompt'])-1
    text=' '.join(v[i] for i in seq)
    if r['reason']=='stop':
        assert r['new']=='<' and (j-offset)%3==0
        raw,edges=validated_edges(p,text)
        assert len(raw.elements)==n
        missing=n-len(set(edges[:,:2].ravel()))
        assert missing>0 and not p.check_SLICES(text,strategy=4,dupli_check=False)
        witness='native_reject_missing_'+str(missing)
    elif r['reason']=='id':
        assert int(r['new'])>=n and (j-offset)%3 in (0,1)
        # A minimal syntactic completion tests only the parser invariant.
        witness='permanent_endpoint'
        demo=text+' '+r['new']+(' 0' if r['phase']=='edge' else '')+' ooo'
        try:parse(p,demo)
        except ValueError as e:assert str(e)=='endpoint'
        else:raise AssertionError
    else:
        partial=[v[i] for i in seq[offset:]]+[r['new']]
        covered={int(x) for i,x in enumerate(partial) if i%3!=2}
        rem=415-j-1
        slots=sum(1 for k in range(len(partial),3*((len(partial)+rem)//3)) if k%3!=2)
        if r['reason']=='bound':
            assert n-len(covered)>slots
            witness='insufficient_slots'
        else:
            assert (3-len(partial)%3)%3>rem
            witness='incomplete_triple'
    records.append(dict(request=r['request'],remove=r['remove'],position=j,reason=r['reason'],witness=witness,prefix_sha=hashlib.sha256(text.encode()).hexdigest()))
with open('raw/gate_witnesses.csv','w') as o:
    w=csv.DictWriter(o,records[0].keys());w.writeheader();w.writerows(records)
print('gate certificates',len(records))

