"""Seal source hashes and a composition-disjoint pilot before opening results."""
from collections import defaultdict,Counter
from csv import DictReader
from pathlib import Path
import math
from functools import reduce
from common438 import R,EX,PROJECT,FROZEN,P410,P415,P437,key,digest,read,put,table,csvs

P338=EX/'P338_P342_p96_dependency_solver_optimization'
P352=EX/'P348_P352_structure_aware_differentiation'
P400=EX/'P396_P400_final_second_contribution_validation'
P116=EX/'P116_independent_target_generalization'


def composition(raw):
    words=raw.split(); first=next(i for i,x in enumerate(words) if x.isdecimal())
    start=words[:first]; start=start[start.index('o')+1:] if 'o' in start else start
    z=Counter(start);g=reduce(math.gcd,z.values());return ','.join(f'{x}:{n//g}' for x,n in sorted(z.items()))


def seal_sources():
    targets={FROZEN:['src/kernel.py','src/objective_budget_validated.py','P403_physical_evaluation_budget/P403_Budget_Controller.py','P406_README.md'],
             P410:['P410_final_thesis_experiments/P410_GO_STOP_Decision.md'],
             P415:['P415_final_contribution_decision/P415_GO_STOP_Decision.md'],
             P437:['src/ordered_kernels.py','src/ordered_metric.c','src/systems.py','P437_final_decision/P437_GO_STOP_Decision.md','full/development/effects.csv']}
    rows=[]
    for root,names in targets.items():
        archive={p.removeprefix('./'):h for s in (root/'SHA256SUMS').read_text().splitlines() if '  ' in s for h,p in [s.split('  ',1)]}
        for n in names:
            p=root/n;h=digest(p);assert archive.get(n)==h,(p,h,archive.get(n))
            rows.append(dict(file=str(p.relative_to(PROJECT)),sha256=h,identity='frozen seal'))
    for p in [PROJECT/'repositories/SLICES-v4.0.2/src/slices/core.py',PROJECT/'scripts/evaluate.py',
       EX/'P96_component_aware_backend_repair/src/reconstruction_backend.py',P352/'build/batch_reduce.so',
       P352/'src/derivatives.py',EX/'P95_reconstruction_property_bottleneck_attribution/src/replay95.py']:
        rows.append(dict(file=str(p.relative_to(PROJECT)),sha256=digest(p),identity='runtime source'))
    table(R/'manifests/source_identity.csv',rows)


def exclusions():
    paths=[FROZEN/'manifests/development.json',FROZEN/'manifests/independent.json',P410/'manifests/pilot_jobs.json',P410/'manifests/formal_jobs.json',
           P437/'manifests/full_development.json',P400/'manifests/b_new_holdout.json',P400/'manifests/p397_historical64.json',P352/'manifests/reserved64.json']
    comps=set();targets=set();evidence=[]
    p=P415/'P414_independent_online_confirmation/P414_Independent_Test_Manifest.csv'
    held={r['target'] for r in csvs(p)};targets.update(held)
    evidence.append(dict(file=str(p.relative_to(PROJECT)),sha256=digest(p),rows=len(held),type='target'))
    for p in paths:
        rows=read(p); count=0
        for r in rows:
            if p.is_relative_to(P410):targets.add(r['target'])
            if p.is_relative_to(P437) and r.get('target'):targets.add(r['target'])
            if r.get('raw'):
                try:code=composition(r['raw'])
                except (StopIteration,TypeError):continue
                comps.add(code);count+=1
        evidence.append(dict(file=str(p.relative_to(PROJECT)),sha256=digest(p),rows=len(rows),used=count,type='composition'))
    return comps,targets,evidence


def archive_pool(blocked,targets):
    path=P116/'data/test/generated.json'
    assert digest(path)=='dc65f5f38b231630228e4ea22da3904f6943dfec18a74199b5905c1ca4f870ad'
    candidates=[]
    for r in read(path):
        if r['policy']!='C2' or r['target_id'] in targets or r['terminal']!='EOS_FINISHED' or r['readout_status']!='OK' or not r['slices']:continue
        raw=r['slices'];comp=composition(raw)
        if comp in blocked:continue
        n=sum(x[0].isupper() for x in raw.split()[raw.split().index('o')+1:next(i for i,t in enumerate(raw.split()) if t.isdecimal())])
        if n<3:continue
        candidates.append(dict(id=r['record_id'],target=r['target_id'],raw=raw,seed=r['reconstruction_seed'],eligible=True,composition=comp,
                           n=n,stratum='large' if n>=14 else 'middle' if n>=8 else 'small',source='P116 request-only archive'))
    return candidates


def pilot():
    seal_sources()
    blocked,targets,log=exclusions();group=defaultdict(list)
    history=P338/'manifests/development.json';guarded=read(history)
    # Earlier Stage 2 mechanism probes are excluded from the timing pilot.
    probe_ids={r['case'] for r in read(P437/'manifests/micro_roster.json')}
    for r in guarded:
        name=r['case_id'];raw=r.get('raw');p=P338/'P338_d01_p6_fair_comparison/replays'/name/'cold/B0/solver_trace.json.gz'
        if name in probe_ids or not raw or not p.is_file():continue
        comp=composition(raw)
        if comp not in blocked:
            group[r['stratum']].append(dict(id='P338-development:'+name,raw=raw,seed=r['seed'],eligible=True,
                composition=comp,n=r['n'],stratum=r['stratum'],source='P338 development trace metadata'))
    rows=[];used=set(blocked)
    def take(items,n):
        n0=len(rows)
        for r in sorted(items,key=lambda x:key('P438 pilot v1|'+x['id'])):
            if len(rows)>=12 or len(rows)-n0>=n:break
            if r['composition'] in used:continue
            used.add(r['composition']);rows.append(r|{'raw_sha':key(r['raw'])})
    for kind,limit in [('fast',4),('slow',4),('failure',1)]:take(group[kind],limit)
    from_archive=defaultdict(list)
    for r in archive_pool(used,targets):from_archive[r['stratum']].append(r)
    for kind in ('small','middle','large'):take(from_archive[kind],1)
    take([x for y in from_archive.values() for x in y],12-len(rows))
    assert len(rows)==12 and len({r['composition'] for r in rows})==12
    table(R/'manifests/exclusions.csv',log)
    put(R/'manifests/pilot.json',rows)
    print('Pilot identities:',[(r['source'],r['stratum'],r['n']) for r in rows],flush=True)


if __name__=='__main__':pilot()
