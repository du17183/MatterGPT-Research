from common import *
from concurrent.futures import ProcessPoolExecutor
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
import importlib.metadata as im
def extract(z):
 st=read_cif(z,table)
 ds=SpacegroupAnalyzer(st,symprec=.10,angle_tolerance=5).get_symmetry_dataset()
 eq=list(map(int,ds.equivalent_atoms))
 labels=[s.specie.symbol for s in st]
 assert all(labels[i]==labels[j] for i,j in enumerate(eq))
 return dict(id=z['id'],formula=z['formula'],lattice=st.lattice.matrix.tolist(),xyz=st.frac_coords.tolist(),symbols=labels,sg=int(ds.number),eq=eq,wyckoff=list(ds.wyckoffs))
if __name__=='__main__':
 a=E/'innovation2-batch12/data/clean_reserve.json';b=E/'innovation2-batch14/data/clean.csv'
 sp=get(a);ids=sp['train4k'];v=sp['validation']
 assert ids[:1000]==sp['train1k'] and not set(ids+v)&set(sp['unopened_mp'])
 data={int(z['row']):z for z in read(b) if z['split'] in ['validation','train4k']}
 assert len(data)==len(ids)+len(v)==4256
 for field in ['cif_sha','z0','material','formula','source']:
  assert len(set(z[field] for z in data.values()))==4256
 def record(i):
  z=data[i];return dict(id=i,index=int(z['source'].split(':')[-1]),material=z['material'],sha=z['cif_sha'],formula=dict(ast.literal_eval(z['formula'])))
 assert all(data[i]['split']=='train4k' for i in ids)
 table=source()
 train=list(map(record,ids));validation=list(map(record,v))
 save(D/'reference_identity.json',train);save(D/'target_identity.json',validation)
 save(D/'queries.json',[{'id':x['id'],'formula':x['formula']} for x in validation])
 save(D/'input_audit.json',dict(versions={k:im.version(k) for k in ['numpy','pymatgen','spglib','scipy']},python=sys.version,hashes={str(p.relative_to(E)):sha(p.read_bytes()) for p in [a,b,E/'innovation2-q09/data/mp20-public-train.csv']},split='B12 clean_reserve train1k/train4k/validation only, no unopened_mp evaluation'))
 with ProcessPoolExecutor(8) as pool:
  x=list(pool.map(extract,train,chunksize=16))
 save(D/'templates.json',x)
 print('Only reference CIF structures processed',len(x),Counter(len(set(q['eq'])) for q in x))
