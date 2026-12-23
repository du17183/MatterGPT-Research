from bridge import core
from pymatgen.core import Structure,Element
from pathlib import Path
import sys,csv,json,numpy as np,os,math,collections,random,warnings,hashlib
warnings.filterwarnings('ignore')
D=Path('downloads');O=Path(os.environ['OLD']);C=Path('config')
def read(p):return json.load(open(p))
def key(names):
 d=collections.Counter(names);g=math.gcd(*d.values())
 return sorted((a,b//g) for a,b in d.items())
old=read(O/'replication/config/exclude.json')
avoid={tuple(map(tuple,x)) for x in old['formula']}
avoid.update(tuple(map(tuple,x['formula'])) for x in read(O/'replication/config/roster.json'))
ids=set(old['ids'])|{x['id'] for x in read(O/'replication/config/roster.json')}
parser=core.SLICES(relax_model='none')
def mp(r):return Structure.from_str(r['cif'],fmt='cif',primitive=False)
def oq(r):
 a=r['attributes']
 return Structure(a['lattice_vectors'],a['species_at_sites'],a['cartesian_site_positions'],coords_are_cartesian=True,to_unit_cell=True)
def sample(db,rows,conv,seed):
 random.Random(seed).shuffle(rows)
 a=[];seen=set();count=collections.Counter(); reject=collections.Counter()
 for index,(uid,r,source) in enumerate(rows):
  if len(a)>=30 and min(count[x] for x in 'SML')>=10:break
  if uid in ids or uid in seen:continue
  seen.add(uid)
  try:
   s=conv(r)
   if not s.is_ordered or not (3<=len(s)<=16):continue
   es=[str(x.specie.symbol) for x in s]
   if len(set(es))<2 or max(Element(e).Z for e in es)>86:continue
   k=tuple(key(es))
   if k in avoid:continue
   raw=parser.structure2SLICES(s)
   parser.from_SLICES(raw,strategy=4,fix_duplicate_edge=True)
   if len(parser.atom_types)!=len(es) or tuple(key([Element.from_Z(int(x)).symbol for x in parser.atom_types]))!=k:continue
   if not len(parser.edge_indices):continue
  except Exception as err:
   reject[type(err).__name__]+=1;continue
  avoid.add(k)
  band='S' if len(s)<=5 else ('M' if len(s)<=10 else 'L')
  count[band]+=1
  a.append(dict(id=uid,db=db,file=source,index=index,formula=k,p=len(s),band=band,quota=count[band]<=10,raw=raw))
 b=sorted(a,key=lambda r:(not r['quota'],r['index']))[:30]
 print(db,len(rows),count,reject,len(b),flush=True)
 assert b
 (C/(db+'.json')).write_text(json.dumps(b,indent=1))
 return b
print('exclusion',len(avoid),len(ids),flush=True)
if sys.argv[1]=='mp':
 f=D/'mp_test.csv'
 a=sample('MP',[(r['material_id'],r,f.name) for r in csv.DictReader(open(f))],mp,741829)
else:
 a=read(C/'MP.json')
 avoid.update(tuple(map(tuple,x['formula'])) for x in a)
 rows=[]
 for p in sys.argv[2:]:
  f=Path(p);rows.extend([('ax-'+r['id'],r,f.name) for r in read(f)['data']])
 b=sample('AX',rows,oq,153792)
 (C/'roster.json').write_text(json.dumps(a+b,indent=1))

