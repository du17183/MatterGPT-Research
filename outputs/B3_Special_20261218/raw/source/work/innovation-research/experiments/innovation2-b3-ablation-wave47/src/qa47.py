from pathlib import Path
import json,csv,math,collections,hashlib
root=Path(__file__).resolve().parents[1]
r=root/'raw';s=r/'stats'
read=lambda p:json.loads(p.read_bytes())
table=lambda a:list(csv.DictReader(open(s/(a+'.csv'))))
p=read(root/'config/plan.json')
for a in 'W N T G GR R B M D X Y Z'.split():
    for pr in ('native','hard'):
        q=collections.Counter(j['pos'] for v in p.values() for j in v if j['arm']==a and j['protocol']==pr)
        assert q=={x:7 for x in range(12)}
n=table('requests')
assert len(n)==2016 and all(v['rows_ok']==v['checked']=='1' and v['status']=='UNIQUE_CIF' and bool(v['cif']) for v in n)
assert not any(int(v['overshoot']) for v in n if v['protocol']=='hard')
for a in ['W','T','G','B','X','Y','Z','D']:
    rows=[v for v in n if v['arm']==a]
    assert len(rows)==168 and all(v['solver_exact']==v['cif_exact']==v['structure_match']==v['vs46_cif']=='1' for v in rows)
mh=[z for f in (r/'matched').glob('*.json') for z in read(f)]
assert len(mh)==2016
for v in mh:
    assert v['reference' if v['arm'][1]=='C' else 'vs_N']==1
    assert not (v['protocol']=='hard' and v['physical']>15000)
for row in table('matched-effects'):
    for k in ['base','test']:
        a=row[k];cut=[v for v in mh if v['arm']==a and v['protocol']==row['protocol']]
        u=collections.defaultdict(list)
        for z in cut:u[z['i']].append(z[row['field']])
        assert len(u)==84 and all(len(vals)==3 for vals in u.values())
        assert math.isclose(math.fsum(sorted(vals)[1] for vals in u.values()),float(row[k+'_sum']),rel_tol=1e-12)
bound=table('boundary')
assert len(bound)==2100 and not any(int(v['over']) for v in bound if v['arm']!='soft')
for v in bound:
    if v['arm'] in ('W','T'):assert v['equal']=='1'
    if v['level']=='pre' and v['arm']!='soft':assert v['physical']=='0' and v['denied']=='1'
for f in ('matched','secondary','prior-control','edge-fix'):
    for l in (root/'config'/(f+'.sha256')).read_text().splitlines():assert hashlib.sha256((root/l[66:]).read_bytes()).hexdigest()==l[:64]
print('sealed controls, allocation, P96, D01, CIF, matched medians and boundary checks OK')
