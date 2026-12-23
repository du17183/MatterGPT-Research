from slices import core
from pymatgen.core import Structure,Element
from pathlib import Path
import csv,os,json,math,hashlib,collections,random,warnings
warnings.filterwarnings("ignore")
L=Path(os.environ['LAST']);old=json.load(open(L/'config/historical.json'))
def key(at):
 c=collections.Counter(at);g=math.gcd(*c.values())
 return tuple(sorted((a,b//g) for a,b in c.items()))
ids=set(old['ids']);used={tuple(map(tuple,k)) for k in old['formula']}
def reserve(r):
 ids.add(r['id']);used.add(tuple(map(tuple,r['formula'])))
for r in json.load(open(L/'config/roster.json')):reserve(r)
for r in json.load(open(Path(os.environ['OLD'])/'replication/config/roster.json')):reserve(r)
for p in Path(os.environ['P']).glob('raw/*/*.nbf'):
 ids.add(p.stem);used.add(key(p.read_text().splitlines()[1].split()))
print('exclude',len(used),len(ids))
D=L/'downloads';C=Path('config');out=Path('data/hold');out.mkdir(exist_ok=True)
mp=D/'mp_test.csv';ax=sorted(D.glob('alex*.json'))
def sha(b):return hashlib.sha256(b).hexdigest()
json.dump({p.name:sha(p.read_bytes()) for p in [mp,*ax]},open(C/'sources.json','w'),indent=2)
def get_ax(r):
 a=r['attributes']
 return Structure(a['lattice_vectors'],a['species_at_sites'],a['cartesian_site_positions'],coords_are_cartesian=True,to_unit_cell=True)
parser=core.SLICES(relax_model='none')
panel=[]
for db,seed in [('MP',839519),('AX',839521)]:
 rows=[(r['material_id'],r,mp.name) for r in csv.DictReader(mp.open())] if db=='MP' else [('ax-'+r['id'],r,p.name) for p in ax for r in json.load(p.open())['data']]
 random.Random(seed).shuffle(rows);counts=collections.Counter();rej=collections.Counter();reserveq=[]
 for j,(uid,r,file) in enumerate(rows):
  if min(counts[b] for b in 'SML')>=8:break
  if uid in ids:continue
  try:
   s=Structure.from_str(r['cif'],fmt='cif',primitive=False) if db=='MP' else get_ax(r)
   if not s.is_ordered or not 3<=len(s)<=16:continue
   at=[a.specie.symbol for a in s];k=key(at)
   if len(k)<2 or k in used or max(Element(a).Z for a in at)>86:continue
   raw=parser.structure2SLICES(s)
   parser.from_SLICES(raw,strategy=4,fix_duplicate_edge=True)
   if len(parser.atom_types)!=len(at) or key(Element.from_Z(int(a)).symbol for a in parser.atom_types)!=k or not len(parser.edge_indices):continue
   nbf=parser.get_nbf_blist()[0]
  except Exception as ex:rej[type(ex).__name__]+=1;continue
  band='S' if len(s)<=5 else 'M' if len(s)<=10 else 'L'
  counts[band]+=1;ids.add(uid);used.add(k)
  reserveq.append((dict(id=uid,db=db,source=file,i=j,band=band,quota=counts[band]<=8,p=len(s),n=int(nbf.split()[0]),formula=k,raw=raw,nbf=sha(nbf.encode())),nbf))
 print(db,len(rows),counts,rej,flush=True)
 for r,nbf in sorted(reserveq,key=lambda z:(not z[0]['quota'],z[0]['i']))[:24]:
  panel.append(r);(out/(r['id']+'.nbf')).write_text(nbf)
print('selected',len(panel),collections.Counter((r['db'],r['band']) for r in panel),flush=True)
(C/'roster.json').write_text(json.dumps(panel,indent=2))

