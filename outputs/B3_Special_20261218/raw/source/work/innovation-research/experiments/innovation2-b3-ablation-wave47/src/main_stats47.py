from runtime44 import *
from reference65 import matcher,pair,THRESHOLD
from pymatgen.core import Structure
from functools import lru_cache
from stats47 import *
checkseal()
refs=read(F/'raw/serial/summary.json')
with (F/'raw/stats/requests.csv').open() as fp:
    old={(r['protocol'],int(r['i'])):r for r in csv.DictReader(fp) if r['rep']=='0' and r['arm']=='A1'}
seq={};cifs={}
for lane,plan in read(CFG/'plan.json').items():
    root=RAW/lane;boot=read(root/'boot.json')
    assert all(x==read(CFG/'seal.json')['cores'][lane] for x in boot['cores'])
    assert all(x['num_threads']==1 for x in boot['libs'])
    assert read(root/'done.json')['n']==len(list(root.glob('*/receipt.json')))==len(plan)==1008
    leased=0
    for j,b in enumerate(plan):
        a=b['arm'];p=b['protocol'];i=b['i'];c=cases[i];name=c['id'];d=root/f"{j:04}_{a}_{p}_{name}"
        r=read(d/'receipt.json')
        leased+=int(a not in ('W','N','T'))
        assert r['leases']==leased and r['clean'] and r['gc'] and r['lane']==lane and r['index']==j
        assert all(r[k]==v for k,v in b.items()) and r['seed']==c['seed'] and r['id']==name
        result=r['result'];st=r['stage2'];m=st[0] if len(st)==1 else {}
        ok=bool(m and m['same'] and result.get('input_sha256')==c['identity']['input_sha'])
        path=d/'structures/0000.cif'
        h=sha(path) if path.is_file() else ''
        if h:
            assert h==result['cif_sha256']
            cifs[h]=path
        dim=c['identity']['d']
        phys=m.get('physical',0);fg=m.get('fg',0)
        rows_ok=bool(ok and phys==fg*(dim+1) and (a!='W' or r['worker_rows']==fg*dim))
        diag=(result.get('diagnostics') or {}).get('phase_seconds') or {}
        row={k:r[k] for k in ['protocol','i','arm','id','band','lane','index','pos','seed','wall_s','core_s','parent_s','worker_s','worker_rows','stamp','leases']}
        row.update(status=result['status'],d=dim,checked=int(ok),rows_ok=int(rows_ok),cif=h,gfn_s=diag.get('get_inner_p_target',0),relax_s=sum(v for k,v in diag.items() if k.startswith('relax')),solver_s=m.get('solver_s',0.),load=r['load'][0],overshoot=max(0,phys-15000),path=str(d.relative_to(HOME)))
        row.update({k:m.get(k) for k in fields})
        assert (p,i,a) not in seq
        seq[p,i,a]=row
assert len(seq)==2016
ma=matcher()
@lru_cache(None)
def structure(h):return Structure.from_file(cifs[h])
@lru_cache(None)
def same(x,y):
    if not x or not y:return 0,0
    u,v=pair(ma,structure(x),structure(y));return int(u),int(v)
def byteeq(r,t):
    return int(bool(r['cif']) and (HOME/r['path']/'structures/0000.cif').read_bytes()==(HOME/t['path']/'structures/0000.cif').read_bytes())
totals=[];effects=[];inter=[];links=[];cross=[];info={}
for p in prots:
    dat={(i,a):seq[p,i,a] for i in range(84) for a in arms}
    for i,c in enumerate(cases):
        ref=refs[i][p];w=dat[i,'W'];assert refs[i]['id']==w['id']
        assert len({dat[i,a]['lane'] for a in arms})==1
        for a in arms:
            t=dat[i,a];u,asym=same(t['cif'],w['cif'])
            t.update(solver_exact=int(all(t[k]==ref[k] for k in fields)),trajectory_match=int(t['states']==ref['states']),objective_match=int(t['objective_sha']==ref['objective_sha']),endpoint_match=int(all(t[k]==ref[k] for k in ['final_grad','x_end','f_sha'])),physical_match=int(t['physical']==ref['physical']),cif_exact=byteeq(t,w),structure_match=u,asym=asym,vs46_cif=int(bool(t['cif']) and t['cif']==old[p,i]['cif']))
        for a,b in comparisons:
            x=dat[i,a];y=dat[i,b];u,asym=same(x['cif'],y['cif'])
            links.append(dict(protocol=p,i=i,id=c['id'],base=a,test=b,same_solver=int(all(x[k]==y[k] and x[k]!=None for k in fields)),same_bytes=byteeq(x,y),match=u,asym=asym,delta_wall=x['wall_s']-y['wall_s'],delta_core=x['core_s']-y['core_s'],delta_solver=x['solver_s']-y['solver_s'],delta_gfn=x['gfn_s']-y['gfn_s'],delta_relax=x['relax_s']-y['relax_s']))
    for a in arms:
        g=[dat[i,a] for i in range(84)]
        z=dict(protocol=p,arm=a)
        z.update({k:sum(r[k] or 0 for r in g) for k in 'wall_s core_s solver_s gfn_s relax_s checked rows_ok physical fg denied overshoot solver_exact trajectory_match objective_match endpoint_match physical_match cif_exact structure_match asym vs46_cif worker_rows'.split()})
        z.update(n=len(g),with_cif=sum(bool(r['cif']) for r in g),max_rows=max(r['physical'] or 0 for r in g),wins_over_W=sum(r['wall_s']<dat[r['i'],'W']['wall_s'] for r in g))
        totals.append(z)
        info[p+a]=dict(status=dict(Counter(r['status'] for r in g)),mismatch=[r['id'] for r in g if not r['structure_match']],denied=[r['id'] for r in g if r['denied']])
    e,intx=evaluate(dat,['wall_s','core_s','solver_s'],p);effects+=e;inter+=intx
for i,c in enumerate(cases):
    for a in arms:
        x=seq['native',i,a];y=seq['hard',i,a]
        u,v=same(x['cif'],y['cif'])
        cross.append(dict(i=i,id=c['id'],arm=a,same_solver=int(all(x[k]==y[k] for k in fields)),same_bytes=byteeq(x,y),match=u,asym=v))
table('requests.csv',list(seq.values()));table('pairs.csv',links);table('protocols.csv',cross)
table('full-totals.csv',totals);table('full-effects.csv',effects);table('full-interactions.csv',inter)
put('full-detail.json',info)
print('all',len(seq),'statuses',Counter(r['status'] for r in seq.values()))
for a in totals:print(a['protocol'],a['arm'],*[round(a[k],3) for k in 'wall_s core_s solver_s solver_exact cif_exact structure_match overshoot'.split()])
