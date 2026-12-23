from pathlib import Path
import sys,os,csv,math,json,time,hashlib
from collections import Counter,defaultdict
import numpy as np
BASE=Path(__file__).resolve().parents[1]
RAW=BASE/'raw';PP=RAW/'parent';CFG=BASE/'config';OUT=BASE/'results';D=PP/'raw';R=PP/'results'
sys.path.insert(0,str(PP/'src'))
from common import sha,read,get,save,emit,key,reduced
PLAN=get(CFG/'plan.json')
assert sha((CFG/'plan.json').read_bytes())==(CFG/'plan.sha256').read_text().split()[0]
def seal(p,base=BASE):
 for line in p.read_text().splitlines():
  h,path=line.split()
  assert sha((base/path).read_bytes())==h,path
def format_f(f):return ' '.join(k+(str(v) if v!=1 else '') for k,v in sorted(f.items()))
def fold(f):return int(sha(('risk151226/'+','.join(sorted(f))).encode()),16)%5
def banks():
 z=get(R/'acquired.json')
 return {'First':set(z['All'][:1000]),**{k:set(v)for k,v in z.items() if k.startswith('Random')},'All':set(z['All'])}
def lib():
 import predict as p
 t=get(D/'templates.json');a=get(D/'chemical_cost.json')
 p.byid={r['id']:p.source_info(r) for r in t};p.cost={(x,y):v for x in a for y,v in zip(a,a[x],strict=True)}
 return p
def event(y):return {1:'GAIN',-1:'LOSS',0:'TIE'}[y]
def need(base):return (int(base)*105+99)//100
def datafile():
 return Path(os.environ.get('EXPDIR',BASE.parent))/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
def jarvis(only):
 import zipfile
 path=datafile()
 assert sha(path.read_bytes())=='03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925'
 with zipfile.ZipFile(path) as z,z.open('jdft_3d-8-18-2021.json') as f:
  return {a['jid']:a['atoms'] for a in json.load(f) if a['jid'] in only}
def stats(c,u,base):
 d=u-c;n=len(c);a=int(c.sum());b=int(u.sum());win=int((d==1).sum());loss=int((d==-1).sum());mx=a+win
 return dict(N=n,C=a,U=b,both=b-win,neither=n-mx,gained=win,lost=loss,strong=base,required=need(base),oracle=mx,
             cap_relative_pct=round(100*(mx-base)/base,5),slack=mx-need(base),required_net=need(base)-a)
