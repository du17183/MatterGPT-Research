import json,csv,hashlib,os,sys,math,re,collections,gzip
from pathlib import Path
import numpy as np,spglib
import warnings
warnings.filterwarnings('ignore')
E=Path(os.environ['E'])
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(text):
 w=text.split();j=next(i for i,t in enumerate(w) if t.isdecimal())
 i=next(i for i,t in enumerate(w[:j]) if t[0].isupper() and len(t)<=2)
 at=w[i:j];assert len(w[j:])%3==0 and len(at)>0
 return ' '.join(w[i:]),'-'.join(sorted(set(at))),at
def label(txt,at):
 p=[s.strip().split() for s in txt.splitlines() if s.strip()]
 v={a[0]:a[1] for a in p if len(a)==2 and a[0].startswith('_cell_')}
 a,b,c=[float(v['_cell_length_'+k]) for k in 'abc'];al,be,ga=[math.radians(float(v['_cell_angle_'+k])) for k in ['alpha','beta','gamma']]
 u=math.cos(be);z=(math.cos(al)-u*math.cos(ga))/math.sin(ga)
 L=[[a,0,0],[b*math.cos(ga),b*math.sin(ga),0],[c*u,c*z,c*math.sqrt(1-u*u-z*z)]]
 k=p.index(['_atom_site_occupancy'])
 lines=p[k+1:];el=[q[0] for q in lines]
 if collections.Counter(el)!=collections.Counter(at):raise ValueError('elements')
 assert all(len(q)==7 and float(q[-1])==1 and int(q[2])==1 for q in lines)
 assert [q[0] for q in p[k-6:k+1]]==['_atom_site_'+s for s in ['type_symbol','label','symmetry_multiplicity','fract_x','fract_y','fract_z','occupancy']]
 cell=(L, np.array([q[3:6] for q in lines],float),[sorted(set(at)).index(q)+1 for q in el])
 ys=[]
 for tol in [.01,.1]:
  sym=spglib.get_symmetry(cell,symprec=tol,angle_tolerance=-1.)
  if sym is None:ys.append(-1)
  else:ys.append(int(not np.any((sym['rotations']==-np.eye(3)).all(axis=(1,2)))))
 return ys
if __name__=='__main__':
 mode=sys.argv[1]
 scopes={'dev':['q01-oracle','q07']+['cross-wave'+str(i) for i in range(1,41)]+['graph-edit-wave41','pretrained-edit-wave42'],'B':['batch%02d'%i for i in range(1,12)],'F':['batch14','batch15'],'W':['wave48','wave49']}
 old=set()
 for s in list(scopes)[:list(scopes).index(mode)]:old.update(t['chem'] for t in csv.DictReader(open('data/'+s+'.csv')))
 seen={};groups=collections.Counter();counts=collections.Counter();bad=[];cache={};idx=[]
 with gzip.open('raw/'+mode+'.jsonl.gz','wt') as out:
  for source in scopes[mode]:
   base=E/('innovation2-'+source)/'raw'
   for p in sorted(base.glob('*/pool_*/queue.json')):
    q=json.load(open(p))
    for t in sorted(q,key=lambda t:t['draw']):
     path=p.parent/('draw-%03d'%t['draw'])
     cif=path/'p96/structures/0000.cif';counts['queue']+=1
     if not cif.exists():counts['no_cif']+=1;continue
     rel=str(path.relative_to(E))
     try:
      r=json.load(open(path/'receipt.json'))
      if r['result']['status']!='UNIQUE_CIF':counts['other_status']+=1;continue
      txt=t['slices'];body,chem,at=parse(txt);uid=sha(body.encode())
      if sha(txt.encode())!=r['input_sha256'] or r['case']!=t['request_id']:raise ValueError('input_hash_id')
      if chem in old:counts['overlap']+=1;continue
      data=cif.read_bytes();h=sha(data)
      if h!=r['result']['cif_sha256']:raise ValueError('cif_hash')
      if h not in cache:cache[h]=label(data.decode(),at)
      ys=cache[h]
      if ys[0]<0:counts['unknown']+=1;continue
     except Exception as er:
      msg=type(er).__name__+' '+str(er)[:65];counts['invalid']+=1;bad.append([rel,msg]);continue
     counts['verified']+=1
     first=uid not in seen
     if first:
      seen[uid]=dict(uid=uid,source=source,chem=chem,body=body,y=ys[0],ys=ys[1],cif=h,header=txt.split(body)[0].strip() if body in txt else '',path=rel)
      print(json.dumps({'uid':uid,'slices':txt,'cif':data.decode(),'case':r['case'],'input_sha256':r['input_sha256'],'cif_sha256':r['result']['cif_sha256']}),file=out)
     idx.append([uid,rel,h,*ys,int(first),int(seen[uid]['y']!=ys[0])])
   print(mode,source,len(seen),counts,flush=True)
 def write(label,head,rows):
  with open(label,'w') as f:w=csv.writer(f);w.writerow(head.split());w.writerows(rows)
 write('data/'+mode+'.csv','uid source chem body y ys cif header path',[r.values() for r in seen.values()])
 write('results/'+mode+'_all.csv','uid path cif y ys kept differs',idx)
 write('results/'+mode+'_bad.csv','path why',bad)
 counts.update({'unique':len(seen),'chemical_systems':len(set(r['chem'] for r in seen.values())),'noncentro':sum(r['y'] for r in seen.values()),'conflicts':sum(i[-1] for i in idx)})
 print(mode,counts,flush=True);json.dump(counts,open('results/'+mode+'_audit.json','w'),indent=2)

