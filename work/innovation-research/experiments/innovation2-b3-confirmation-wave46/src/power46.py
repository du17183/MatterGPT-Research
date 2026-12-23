"""Prospective power for the intersection of two co-primary tests, using W45 data only."""
from pathlib import Path
import csv,json,hashlib,math
import numpy as np
from scipy.stats import chi2,t
from scipy.special import ndtr,roots_legendre
from functools import lru_cache
W=Path(__file__).resolve().parents[1]
pilot=W.parent/'innovation2-b3-reuse-wave45/raw/summary'
z,w=roots_legendre(256)
@lru_cache(None)
def crit(n):
    df=n-3
    return t.ppf(.975,df)*np.sqrt(chi2.ppf((z+1)/2,df)/df)
def power(d,s,n):
    h=d*np.sqrt(n)/s
    return float(np.dot(w/2,ndtr(h-crit(n))))
def sizes(d,s):
    return {str(target):next(n for n in range(12,3601,12) if power(d,s,n)>=target) for target in [.8,.9,.95]}
res={}
for prot,path in [('native',pilot/'medians.csv'),('hard',pilot/'strict-p96.csv')]:
    data={(r['arm'],int(r['index'])):r for r in csv.DictReader(path.open())}
    out=dict(hash=hashlib.sha256(path.read_bytes()).hexdigest())
    for k,effect in [('wall_s',.05),('core_s',.10)]:
        x,y=[np.array([float(data[a,i][k]) for i in range(48)]) for a in ['A1','A5']]
        d=x-y;s=np.sqrt(np.mean(d.reshape(3,16).var(axis=1,ddof=1)))
        out[k]=dict(mean=x.mean(),delta=d.mean(),effect=d.mean()/x.mean(),within_sd=s,sd=d.std(ddof=1),
                       design_alt=effect,n=sizes(x.mean()*effect,s),n_inflate20=sizes(x.mean()*effect,s*1.2),
                       power={str(n):[power(x.mean()*effect,s*p,n) for p in [1.,1.2]] for n in [48,60,72,84,96,108,120]})
    res[prot]=out
print(json.dumps(res,indent=2))
(W/'config/power.json').write_text(json.dumps(res,indent=2)+'\n')
