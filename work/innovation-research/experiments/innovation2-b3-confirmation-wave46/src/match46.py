"""Descriptive native-vs-hard check, separate from the within-protocol criterion."""
from runtime44 import *
from reference65 import matcher, pair, THRESHOLD
from pymatgen.core import Structure
import csv
root=RAW/'stats'
r=list(csv.DictReader(open(root/'requests.csv')))
m=matcher();out=[]
for i in range(84):
    cases=[]
    for p in ('native','hard'):
        t=[v for v in r if v['protocol']==p and int(v['i'])==i and v['arm']=='A5']
        assert len(t)==3 and len(set(z['cif'] for z in t))==1
        cases.append(t[0])
    c,d=cases
    files=[HOME/v['record']/'structures/0000.cif' for v in cases]
    ok,asym=pair(m,*[Structure.from_file(f) for f in files])
    out.append(dict(id=c['id'],bytes_equal=files[0].read_bytes()==files[1].read_bytes(),match=bool(ok),asym=bool(asym),equal_state=c['states']==d['states']))
save(root/'across-protocol.json',dict(thresholds=THRESHOLD,N=len(out),summary={k:sum(v[k] for v in out) for k in ['bytes_equal','match','asym','equal_state']},pairs=out))
print(read(root/'across-protocol.json')['summary'],[v for v in out if not v['bytes_equal']])
