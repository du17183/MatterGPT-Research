"""Roster only; do not materialize held-out response values. Prior IDs include previous side experiments."""
import hashlib,zipfile,json,math,csv,collections,sys,os
from pathlib import Path
B=Path(__file__).resolve().parents[1];E=Path(os.getenv('EXPDIR',B.parent));A=B/'raw';C=B/'config';R=B/'results'
def sha(v):return hashlib.sha256(v).hexdigest()
def H(v):return sha(v.encode())
def load(p):return json.loads(p.read_bytes())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
def read(p):
 with p.open()as f:return list(csv.DictReader(f))
def emit(p,v):
 with p.open('w',newline='') as f:
  a=csv.DictWriter(f,fieldnames=v[0].keys());a.writeheader();a.writerows(v)
def key(x):
 d=collections.Counter(x);g=math.gcd(*d.values());return tuple((k,v//g)for k,v in sorted(d.items()))
def source():
 f=E/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
 assert sha(f.read_bytes())=='03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925'
 with zipfile.ZipFile(f)as z:return json.load(z.open('jdft_3d-8-18-2021.json'))
def paired(x):
 return all(isinstance(x[k],(int,float))and math.isfinite(x[k])for k in ['optb88vdw_bandgap','mbj_bandgap'])
def extract():
 d=source();priors={}
 def reg(name):
  p=E/('innovation2-'+name);priors[name]=sha(p.read_bytes());return p
 a=load(reg('batch15/data/excluded.json'));ban=set(a['jid']);bf=set(tuple(map(tuple,v)) for v in a['formula'])
 ban.update(r['target'] for r in read(reg('batch15/data/panel.csv')))
 ban.update(r['id']for r in load(reg('generalization-audit/raw/external_queries.json')))
 ban.update(r['jid']for r in read(reg('hnf-audit/raw/ext_sources.csv')))
 ban.update(r['id']for r in read(reg('recovery-strain/raw/exclusion.csv')))
 bank={v['id']for v in read(reg('recovery-strain/raw/reference.csv'))}
 bf.update(key(r['atom_symbols']) for r in load(reg('batch16/raw/P116/targets.json')))
 keys={v['jid']:key(v['atoms']['elements']) for v in d}
 for v in d:
  if v['jid'] in ban:bf.add(key(v['atoms']['elements']))
 oldsys={tuple(dict(k)) for k in bf};bankf={keys[t]for t in bank};banksys={tuple(dict(k))for k in bankf}
 jids=collections.Counter(v['jid']for v in d)
 out=[];N=0
 for x in d:
  if not paired(x):continue
  N+=1;i=x['jid']
  if jids[i]!=1:continue
  c=keys[i];system=tuple(dict(c));a=x['atoms'];n=len(a['elements'])
  out.append(dict(id=i,formula=str(c),system='-'.join(system),old=int(system in oldsys),lib=int(system in banksys),libformula=int(c in bankf),used=int(i in bank),atom=n,
   spg=int(x['spg_number']),density=float(x['density']),energy=x['formation_energy_peratom'],opt=x['optb88vdw_bandgap']))
 emit(A/'roster.csv',out)
 stats=dict(total=len(d),paired=N,retained=len(out),duplicates=sorted(i for i,n in jids.items() if n>1 and any(t['jid']==i and paired(t) for t in d)),archive='03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925',prior_files=priors)
 for k in ['old','lib','libformula','used']:
  z=[u for u in out if not u['old']and not u[k]]
  stats[k]=[len(z),len({u['formula']for u in z}),len({u['system']for u in z})]
 print({k:v for k,v in stats.items() if k!='prior_files'});save(A/'roster.json',stats)
if __name__=='__main__':extract()
