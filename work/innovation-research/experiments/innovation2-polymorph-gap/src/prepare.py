"""Build inputs before opening any JARVIS property for model scoring."""
from intake import *
from concurrent.futures import ProcessPoolExecutor
import warnings,sys,logging,io,contextlib
import numpy as np
from pymatgen.core import Element,Structure
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.symmetry.groups import SpaceGroup
sys.path[:0]=[str(E/'innovation2-batch12/src')]
from warnings_by_view import certify,g
from recheck import mask,Prefix
from slices.core import SLICES
from slices.utils_wyckoff import get_space_group_num_from_letter_enc
warnings.filterwarnings('ignore')
eng=SLICES(graph_method='econnn',relax_model='none')
pars=read(E.parent/'archive/project/experiments/P26_dataset_reconstruction/data/admission_contract.json')['matcher']
matcher=StructureMatcher(**pars)
def makegroup(job):
 typ,fam=job
 rr=[];st=[];pairs=[]
 for u in fam:
  r={k:v for k,v in u.items() if k not in ['raw','text']}
  r['error']='';s=None
  try:
   if typ=='J':
    a=u['raw'];s=Structure(a['lattice_mat'],a['elements'],a['coords'],coords_are_cartesian=a['cartesian'])
    atoms,edges,images,sg=eng.structure2crystal_graph_rep(s)
    assert images.size>0 and np.max(abs(images))<=1
    text=eng.get_slices_by_strategy(4,[Element.from_Z(int(i)).symbol for i in atoms],edges,images,sg).strip()
   else:
    s=Structure.from_str(u['raw'],fmt='cif')
    text=u['text']
   assert s.is_ordered and s.volume>0
   assert txt(key([a.symbol for a in s.species]))==r['formula']
   words=text.split()
   cut=next(i for i,v in enumerate(words)if v in g.elements)
   k=next(i for i,v in enumerate(words)if v in g.indices)
   assert txt(key(words[cut:k]))==r['formula']
   sg=int(get_space_group_num_from_letter_enc(''.join(words[:cut])))
   r['sg']=sg;r['phase']=SpaceGroup.from_int_number(sg).crystal_system
   r['n']=k-cut
   if not (len(words)<=414 and 1<=r['n']<=20):raise ValueError('size')
   p=Prefix(g)
   for j,v in enumerate(words+['<']):
    if g.stoi.get(v,-1) not in mask.allowed_ids(p,415-j):raise ValueError('C2')
    p.append(v)
   assert p.phase=='ended'
   z=certify(words);r['cover']=z
   buf=io.StringIO()
   logging.basicConfig(stream=buf,force=True,level=logging.ERROR)
   with contextlib.redirect_stderr(buf),contextlib.redirect_stdout(buf):native=g.native(text)
   r['native']=bool(native);r['native_log']=bool(buf.getvalue().strip())
   if z!=[1,3,1]:raise ValueError('coverage')
   if not native:raise ValueError('native')
   if r['native_log']:raise ValueError('native_log')
   r['text']=' '.join(words)
  except Exception as e:
   r['error']=type(e).__name__+' '+str(e)[:95]
  st.append(s);rr.append(r)
 for i,j in combinations(range(len(rr)),2):
  x,y=rr[i],rr[j]
  k='input_excluded'
  if not x['error'] and not y['error']:
   try:
    l=bool(matcher.fit(st[i],st[j]));m=bool(matcher.fit(st[j],st[i]))
    k='different' if not (l or m) else ('matched' if l and m else 'asymmetric')
   except Exception:k='unknown'
  pairs.append(dict(domain=typ,formula=x['formula'],el=x['el'],a=x['id'],b=y['id'],outcome=k))
 return rr,pairs
def jobs():
 d=source();gr,ban,mp=eligible(d)
 jobs=[]
 for k in sorted(gr):
  v=gr[k]
  if len(v)<2 or k in ban:continue
  fam=[]
  for r in sorted(v,key=lambda x:x['jid']):
   fam.append(dict(domain='J',id=r['jid'],el=syskey(k),formula=txt(k),external_el=syskey(k)not in mp,raw=r['atoms'],original_phase=r['crys'],digest=sh(json.dumps(r['atoms'],sort_keys=True).encode())))
  jobs.append(('J',fam))
 del gr,d
 b=E/'innovation2-batch12/data'
 data=[json.loads(s) for s in (b/'views.jsonl').open()]
 skip={r['group']for r in rows(b/'quarantine.csv')}
 skips={r['group']for r in read(E/'innovation2-q10/raw/property_data.json')['alias_audit']['discrepancies']if r['outside_historic_tolerance']}
 reserve=set()
 for n in ['split','clean_reserve']:
  m=read(b/(n+'.json'))
  for j in m['validation']+m['unopened_mp']:reserve.add(str(data[j]['formula']))
 csvp=E/'innovation2-q09/data/mp20-public-train.csv'
 assert sh(csvp.read_bytes())=='133bab58dba02d316f9f91174839f17802dce648be4e8659d1a42b32b97fa01d'
 inp=rows(csvp)
 leave=collections.Counter();pool=collections.defaultdict(list)
 for r in data:
  src=inp[int(r['source_row'].split(':')[-1])]
  assert src['material_id']==r['material'] and sh(src['cif'].encode())==r['cif_sha256'] and float(src['band_gap'])==r['band_gap']
  if r['group']in skip:leave['quarantine']+=1;continue
  if r['group']in skips:leave['alias']+=1;continue
  if str(r['formula'])in reserve:leave['prior_reserved_formula']+=1;continue
  k=tuple(map(tuple,r['formula']))
  pool[k].append(dict(domain='M',id=r['material'],el=syskey(k),formula=txt(k),external_el=False,raw=src['cif'],original_phase=r['system'],digest=r['cif_sha256'],text=' '.join(g.itos[i]for i in r['views'][0][1:-1])))
 for k in sorted(pool):
  if len(pool[k])>=2:jobs.append(('M',pool[k]))
  else:leave['singleton']+=1
 save(A/'excluded_mp.json',leave)
 print('groups',len(jobs),leave,flush=True)
 return jobs
if __name__=='__main__':
 work=jobs();rr=[];pairs=[]
 with ProcessPoolExecutor(12) as pool:
  for i,(r,p) in enumerate(pool.map(makegroup,work,chunksize=4)):
   rr+=r;pairs+=p
   if i%250==0:print(i,len(rr),collections.Counter(row['error'] for row in rr).most_common(4),flush=True)
 assert len(rr)==len({r['id']for r in rr})
 with (A/'records.jsonl').open('w') as f:
  for r in rr:print(json.dumps(r,separators=(',',':')),file=f)
 emit(A/'match.csv',pairs)
 for k in ['M','J']:
  print(k,collections.Counter(r['error']for r in rr if r['domain']==k).most_common(10),collections.Counter(p['outcome']for p in pairs if p['domain']==k))
