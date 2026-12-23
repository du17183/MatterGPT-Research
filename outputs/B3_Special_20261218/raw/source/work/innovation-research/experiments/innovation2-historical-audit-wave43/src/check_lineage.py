"""Audit secondary cohorts and check file coverage. Reads archived evidence only."""
from collections import defaultdict, Counter
import csv
import numpy as np
from audit_archive import OUTPUT, DATA, ARCHIVE, PHASE, match, sha, read, dump, timing, DIGEST_FIELDS, cif

p400=next(ARCHIVE.glob('P396_P400_*'))
p410=next(DATA.glob('P407_P410_*'))

def inventory():
    by_phase={}
    for num in (348,363,396,401,407,411,416,438):
        folder=next(ARCHIVE.glob('P%d_*'%num))
        restored=DATA/folder.name
        manifest=restored/'SHA256SUMS'
        counts=Counter()
        if manifest.exists():
            for s in manifest.read_text().splitlines():
                expected,rel=s.split(maxsplit=1)
                path=restored/rel
                assert path.resolve().is_relative_to(restored.resolve()) and not path.is_symlink()
                assert sha(path.read_bytes())==expected
                counts['verified_files']+=1
                if path.name=='receipt.json':
                    counts['receipts']+=1
                if 'raw' in path.parts:
                    counts['raw_files']+=1
        local=sorted(f for f in folder.rglob('*') if f.is_file() and
                     f.suffix.lower() in ('.md','.c','.cpp','.py','.sh','.csv','.json','.h'))
        archived={str(f.relative_to(folder)):sha(f.read_bytes()) for f in local}
        by_phase[folder.name]=dict(restored_manifest_checked=dict(counts) or None,project_fingerprints=archived)
    dump('b3-file-audit.json',by_phase)
    return {k:dict(archive_files=len(v['project_fingerprints']),restored=v['restored_manifest_checked']) for k,v in by_phase.items()}

def estimate(arr,seed):
    idx=np.random.default_rng(seed).integers(0,len(arr),size=(20000,len(arr)))
    return timing(*np.array(arr).T,idx)

def prev400():
    rows=list(csv.DictReader((p400/'P400_B_Independent_Results.csv').open()))
    out={}
    for label,campaign,ctrl,arm in [('Native','p397_holdout','native_serial','native_ordered'),
        ('Hard','p397_holdout','hard_serial','hard_ordered'),('lean','p397_lean','legacy_native','native_ordered')]:
        pairs=defaultdict(dict)
        for row in rows:
            if row['campaign']==campaign:
                pairs[row['case']][row['arm']]=float(row['p96_s'])
        assert len(pairs)==30
        out[label]=estimate([[z[ctrl],z[arm]] for z in pairs.values()],397400)
    return out

def readpair(folder,mode='native'):
    paths=[folder/(mode+'_'+arm) for arm in ('serial','original')]
    a,b=[read(f/'receipt.json') for f in paths]
    assert a['case']==b['case'] and a['status']==b['status']
    assert a['result']['input_sha256']==b['result']['input_sha256']
    assert bool(a['optimizer'])==bool(b['optimizer'])
    if a['optimizer']:
        assert match(a['optimizer'],b['optimizer'],DIGEST_FIELDS)
    assert cif(paths[0],a)==cif(paths[1],b)
    return a,b

def robustness():
    groups=defaultdict(list)
    for n in (1,2,3):
        for folder in sorted((p410/'raw'/('repeat%d'%n)).glob('*/native_serial')):
            pair=readpair(folder.parent)
            groups[pair[0]['case']].append([[r['wall_s'],sum(t['stage2_wall_s'] for t in r['optimizer'])] for r in pair])
    assert len(groups)==12 and all(len(v)==3 for v in groups.values())
    arr=np.array([np.median(groups[row['id']],axis=0) for row in read(p410/'manifests/robustness_jobs.json')])
    budgets={}
    for d in sorted((p410/'raw').glob('limit_*')):
        f=next(d.glob('*/*_serial'))
        pair=readpair(f.parent,d.name[6:])
        opt=pair[0]['optimizer'][0]
        cap=opt['physical_budget']
        assert opt['physical_scalar_evaluations']<=cap
        budgets[cap]=dict(case=pair[0]['case'],trajectories_and_cif_equal=True,
           physical=opt['physical_scalar_evaluations'],denials=opt['rejected_complete_fg'],termination=opt['task'])
    return dict(p96=estimate(arr[:,:,0],407410),stage2=estimate(arr[:,:,1],407410),
              budget_sensitivity=budgets)

def disjoint():
    cohorts=dict(P400=read(p400/'manifests/b_new_holdout.json'),P406=read(PHASE/'manifests/independent.json'),
                 development=read(PHASE/'manifests/development.json'))
    assert not {r['composition'] for r in cohorts['P400']}&{r['composition'] for r in cohorts['P406']}
    sets={k:{u['target'] for u in v} for k,v in cohorts.items()}
    jobs=read(p410/'manifests/formal_jobs.json')
    ids={u['target'] for u in jobs}
    assert len(ids)==32
    remaining=ids-set.union(*sets.values())
    totals=defaultdict(lambda:np.zeros(2))
    counts=Counter()
    rows=[]
    for job in jobs:
        if not job['eligible']:continue
        t=job['target']
        f=p410/'raw/formal'/sha(job['id'].encode())
        a,b=readpair(f)
        assert job['id']==a['case']
        totals[job['decode'],t]+=[a['wall_s'],b['wall_s']]
        counts[job['decode'],t]+=1
    assert sum(counts.values())==1525
    for k in sorted(totals):
        mode,t=k
        rows.append(dict(decode=mode,target=t,prior_target_lists='|'.join(n for n,v in sets.items() if t in v),
                    eligible_pairs=counts[k],D01_seconds=totals[k][0],B3_seconds=totals[k][1]))
    with (OUTPUT/'p410-by-target.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    return dict(overlap={k:len(ids&v) for k,v in sets.items()},remaining_targets=sorted(remaining),
       exploratory_only={mode:dict(eligible=sum(counts[mode,t] for t in remaining),
              estimate=estimate([totals[mode,t] for t in sorted(remaining)],4300)) for mode in ('C0','C2')})

def direction():
    out={}
    for protocol in ('native','hard'):
        amounts=[]
        for row in read(PHASE/'manifests/independent.json'):
            a,b=readpair(PHASE/'raw'/('p405_'+protocol)/sha(row['id'].encode()),protocol)
            for r in (a,b):
                for s in r['optimizer']:
                    assert all(s.get(k) is not None for k in DIGEST_FIELDS)
                    assert not s['failure']
            amounts.append([[r['wall_s'],sum(s['stage2_wall_s'] for s in r['optimizer']),r['cpu_s']] for r in (a,b)])
        arr=np.array(amounts)
        out[protocol]=dict(stage2=estimate(arr[arr[:,0,1]>0,:,1],401406),
                           process_cpu=estimate(arr[:,:,2],401406),
                           paired_faster=int(sum(arr[:,0,0]>arr[:,1,0])),
                           other_wall_delta_s=float(np.diff(arr.sum(0)[:,0]-arr.sum(0)[:,1])[0]))
    return out

if __name__=='__main__':
    dump('b3-lineage.json',dict(inventory=inventory(),P400_table=prev400(),P406=direction(),
          P409=robustness(),P410_target_audit=disjoint()))
