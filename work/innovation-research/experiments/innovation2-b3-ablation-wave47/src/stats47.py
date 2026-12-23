"""Shared inference. Every bootstrap draw keeps the entire composition on both sides."""
from pathlib import Path
import json,csv,hashlib
import numpy as np
from collections import Counter,defaultdict
HOME=Path(__file__).resolve().parents[1];RAW=HOME/'raw';CFG=HOME/'config';F=HOME.parent/'innovation2-b3-confirmation-wave46'
OUT=RAW/'stats';OUT.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def put(name,obj):
    (OUT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False,default=lambda x:x.tolist())+'\n')
def table(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
cases=read(CFG/'locked-inputs.json');arms='W N T G GR R B X Y Z M D'.split();prots=['native','hard']
assert [c['band'] for c in cases]==list('S'*28+'M'*28+'L'*28)
rng=np.random.default_rng(470505)
idx=np.column_stack([rng.integers(i,i+28,size=(50000,28),dtype=np.int32) for i in [0,28,56]])
# Multiplicity matrix for identical draws in every contrast.
counts=np.zeros((len(idx),84),dtype=np.float64)
np.add.at(counts,(np.arange(len(idx))[:,None],idx),1)
def effect(x,y):
    x=np.array(x);y=np.array(y)
    a=counts@x;b=counts@y
    lo,hi=np.quantile(1-b/a,[.025,.975])
    return dict(base_sum=x.sum(),test_sum=y.sum(),saving=x.sum()-y.sum(),effect=1-y.sum()/x.sum(),lo=lo,hi=hi,wins=int(sum(x>y)),n=len(x))
def interaction(x):
    lo,hi=np.quantile(counts@x,[.025,.975])
    return dict(difference_s=x.sum(),lo=lo,hi=hi)
comparisons=[('W','B'),('N','B'),('T','B'),('G','B'),('GR','R'),('GR','G'),('R','B'),('M','B'),('N','T'),('N','M'),('B','D'),('D','X'),('D','Y'),('Y','Z'),('X','Z'),('B','X'),('B','Y'),('B','Z'),('Y','X'),('W','X'),('N','X'),('T','X'),('W','Y'),('N','Y'),('W','Z'),('N','Z')]
def evaluate(data,metrics,protocol):
    out=[];inter=[]
    for field in metrics:
        v={a:np.array([data[i,a][field] for i in range(84)]) for a in arms}
        for a,b in comparisons:
            x=v[a];y=v[b]
            ratios={t:1-y[j:j+28].sum()/x[j:j+28].sum() for j,t in zip([0,28,56],'SML')}
            out.append(dict(protocol=protocol,field=field,base=a,test=b,**effect(x,y),**ratios))
        for label,dx in [('row_minus_batch:ordered_minus_reverse',(v['G']-v['B'])-(v['GR']-v['R'])),('full_minus_shared:scalar_minus_vector',(v['D']-v['X'])-(v['Y']-v['Z']))]:
            inter.append(dict(protocol=protocol,field=field,diff=label,**interaction(dx)))
    return out,inter
def checkseal():
    for fl,h in read(CFG/'seal.json')['files'].items():assert sha(HOME/fl)==h,fl
    for l in (CFG/'secondary.sha256').read_text().splitlines():assert sha(HOME/l[66:])==l[:64]
    assert sha(F/'W46_SHA256SUMS')==sha(CFG/'W46_SHA256SUMS')
    assert sha(CFG/'locked-inputs.json')==sha(F/'config/locked-inputs.json')
fields='states objective_sha x_end final_grad f_sha physical denied nit task warn fg'.split()
