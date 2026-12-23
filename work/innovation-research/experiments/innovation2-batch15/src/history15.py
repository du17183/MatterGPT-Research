from common15 import *
import re,os
from pymatgen.core import Composition
from functools import lru_cache
sys.path[:0]=[str(E/'innovation2-cross-wave1/src'),str(E/'innovation2-graph-edit-wave41/src')]
import seal_live as se
from build_dataset import historic_exposure
se.ROOT=Q
seen=set().union(*(z for k,z in historic_exposure().items() if Q.name not in k))
seen.update(se.exclusions(ST))
for k in read(next(E.glob('*wave46/config/prior.json'))):seen.add(tuple(map(tuple,k)))
base=len(seen);uids=set();files=[];bad=Counter()
@lru_cache(200000)
def formula(v):
 if not v or len(v)>350:return ()
 if v[0] in '[({':
  try:
   a=ast.literal_eval(v)
   if isinstance(a,(list,tuple)) and len(a) and isinstance(a[0],str):a=Counter(a)
   m=dict(a)
   if m and set(m)<=EL and all(type(j)==int and j>0 for j in m.values()):return key(m)
  except Exception:return ()
 if re.fullmatch('[A-Z][A-Za-z0-9 ()\[\].+-]*',v):
  try:
   d=Composition(v.replace(' ','')).get_el_amt_dict()
   if d and set(d)<=EL and all(int(n)==n and n>0 for n in d.values()):return key(d)
  except Exception:return ()
 return ()
def handle(row):
 for k,v in row.items():
  if not k or v is None:continue
  k=k.lower()
  if k in ('formula','composition','pretty_formula','reduced_formula','target_composition','chemical_formula','reduced_composition','formula_pretty'):
   c=formula(str(v).strip())
   if c:keys.add(c)
  if k in ('raw','slices','slices_string','sequence','text','prefix','prompt','target_slices','input_slices','original_slices') and isinstance(v,str) and ' ' in v and any(x in EL for x in v.split()):
   c=keytext(v)
   if c:keys.add(c)
  if isinstance(v,dict):handle(v)
  elif isinstance(v,list):walk(v)
def walk(v):
 if isinstance(v,list) and v and isinstance(v[0],(list,dict)):
  for x in v:
   if isinstance(x,dict):handle(x)
   elif isinstance(x,list):walk(x)
 elif isinstance(v,dict):handle(v)
pattern=re.compile('roster|split|held|panel|manifest|train|valid|hold|test|formal|dev[-_.]|prior|target|expos|confirm|cohort|candidate-order|selection|sample_ids|calibr|reserve|dataset|group_ids|composition',re.I)
csv.field_size_limit(1<<27)
roots=[P.parent,*[v for v in sorted(E.iterdir()) if v.is_dir() and v!=Q and not v.name.startswith('replay-')],REF/'recovery_assets/restored/data']
for root in roots:
 for here,dirs,ns in os.walk(root):
  dirs[:]=[v for v in dirs if v not in {'.git','third_party','repositories','official_repositories','__pycache__','site-packages','node_modules','venv','.venv','runtime','alignn-resident','p0-resident','resident_workers'}]
  h=Path(here);relative=h.relative_to(root)
  for n in sorted(ns):
   p=h/n;suf=p.suffix.lower()
   if suf not in ('.json','.jsonl','.csv','.tsv','.txt') or p.is_symlink():continue
   if not (pattern.search(n) or set(relative.parts)&{'config','configs','manifests','splits','rosters','train','validation','heldout','metadata'} or (root==P.parent and suf=='.csv') or (root!=P.parent and relative.parts[:1]==('data',) and suf in ('.json','.csv','.jsonl'))):continue
   keys=set();status='inspected'
   b=p.read_bytes();ids=set(re.findall(rb'JVASP-[0-9]+',b));uids.update(i.decode() for i in ids)
   try:
    if suf=='.json':walk(json.loads(b))
    elif suf=='.jsonl':
     for line in b.splitlines():
      if line.strip():walk(json.loads(line))
    elif suf in ('.csv','.tsv'):
     with p.open(encoding='utf-8-sig') as fh:
      for item in csv.DictReader(fh,delimiter='\t' if suf=='.tsv' else ','):handle(item)
    else:status='id_scan'
   except (ValueError,UnicodeError,csv.Error,TypeError) as ex:status='id_only_'+type(ex).__name__;bad[status]+=1
   seen.update(keys)
   files.append(dict(path=str(p.relative_to(E.parent) if E.parent in p.parents else p.relative_to(REF)),sha=sha(b),n=len(keys),jid=len(ids),status=status))
   if len(files)%3000==0:print(len(files),len(seen))
seen.discard(())
seen.update(ast.literal_eval(r['formula']) for r in rows(D/'clean.csv'))
dumpcsv(F/'sources.csv',sorted(files,key=lambda r:r['path']))
save(F/'excluded.json',dict(formula=sorted(seen),jid=sorted(uids)))
print('sources',len(files),'unique',len(seen),'jid',len(uids),'base',base,'errors',bad)
