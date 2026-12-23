"""Fresh isolated complete P96 reconstructions for the admitted mechanism."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from queue import Queue,Empty
from threading import Barrier
from time import monotonic,sleep
import json
import os
import signal
import subprocess
import sys

from registry import ROOT,EX,P406,P410,P400,P415,P370,P352,write_csv
from common_s01 import input_comp



def digest(value):
    return sha256(value.encode()).hexdigest()


def ref(path):
    return json.loads(path.read_text())


def seal_manifest(p,rows):
    with p.open('x') as handle:
        json.dump(rows,handle,indent=2)
        handle.write('\n')
    (p.with_suffix('.sha256')).write_text(sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(ROOT))+'\n')
    return rows


def socket_cores():
    affinity=os.sched_getaffinity(0)
    unique={}
    for core in sorted(affinity):
        topology=Path(f'/sys/devices/system/cpu/cpu{core}/topology')
        socket=(topology/'physical_package_id').read_text().strip()
        physical=(topology/'core_id').read_text().strip()
        unique.setdefault((socket,physical),core)
    first=next(iter(unique))[0]
    return [v for (s,c),v in unique.items() if first==s]


def heldout_exclusions():
    from csv import DictReader
    metadata=[]
    held=EX/P415/'P414_independent_online_confirmation/P414_Independent_Test_Manifest.csv'
    with held.open() as f:targets={r['target'] for r in DictReader(f)}
    metadata.append(dict(scope='unopened targets', source=str(held.relative_to(EX)), count=len(targets),
                         sha256=sha256(held.read_bytes()).hexdigest()))
    filenames=(EX/P410/'manifests/pilot_jobs.json',EX/P410/'manifests/formal_jobs.json',
               EX/P406/'manifests/independent.json',EX/P400/'manifests/b_new_holdout.json',
               EX/P400/'manifests/p397_historical64.json',EX/P352/'manifests/reserved64.json')
    compositions=set()
    for file in filenames:
        rows=ref(file);found=set()
        for row in rows:
            if file.parent.parent.name==P410:targets.add(row['target'])
            if row.get('raw'):
                try:found.add(input_comp(row['raw']))
                except StopIteration:continue
        compositions.update(found)
        metadata.append(dict(scope='frozen identity',source=str(file.relative_to(EX)),count=len(found),
                             sha256=sha256(file.read_bytes()).hexdigest()))
    return targets,compositions,metadata


def unlocked_dev():
    old=ref(EX/P406/'manifests/development.json')
    source=EX/'P338_P342_p96_dependency_solver_optimization'
    base=ref(source/'manifests/development.json')
    micro={r['case'] for r in ref(ROOT/'manifests/micro_roster.json')}
    blocked_targets,used,metadata=heldout_exclusions()
    used.update(input_comp(x['raw']) for x in base if x['case_id'] in micro)
    protected=used.copy()
    rows=[]
    sources=[('P406 development',old)]
    backup=[]
    for r in base:
        case=r['case_id']
        trace=source/'P338_d01_p6_fair_comparison/replays'/case/'cold/B0/solver_trace.json.gz'
        if case in micro or not r.get('raw') or not trace.is_file():continue
        backup.append(dict(id='P338-development:'+case,raw=r['raw'],seed=r['seed'],atoms=r['n'],
                           eligible=True,raw_sha=sha256(r['raw'].encode()).hexdigest(),historical_request=r['request']))
    sources.append(('P338 development',backup))
    for label,pool in sources:
        buckets=defaultdict(list)
        for x in pool:
            comp=input_comp(x['raw'])
            if x.get('target') not in blocked_targets and comp not in used:
                assert sha256(x['raw'].encode()).hexdigest()==x['raw_sha'],x['id']
                buckets[int(x['atoms'])//6].append(x | dict(composition=comp,source=label))
        for t in buckets.values():t.sort(key=lambda x:digest('P437 develop v1|'+x['id']))
        while any(buckets.values()) and len(rows)<12:
            for k in sorted(buckets):
                if buckets[k] and len(rows)<12:
                    out=buckets[k].pop(0)
                    if out['composition'] in used:continue
                    used.add(out['composition']);rows.append(out)
    assert len(rows)==12 and len({r['composition'] for r in rows})==12
    assert not {r['composition'] for r in rows}&protected
    write_csv(ROOT/'manifests/development_holdout_exclusions.csv',metadata)
    return seal_manifest(ROOT/'manifests/full_development.json',rows)


def unlock_independent():
    """Only the chosen algorithm and locked development pass can call this."""
    p116=EX/'P116_independent_target_generalization'
    paths=[ROOT/'manifests/full_development.json',EX/P406/'manifests/development.json',EX/P406/'manifests/independent.json',
           EX/P400/'manifests/p397_jobs.json',EX/P400/'manifests/p397_historical64.json',EX/P400/'manifests/b_new_holdout.json',
           EX/P410/'manifests/pilot_jobs.json',EX/P410/'manifests/formal_jobs.json',EX/P410/'manifests/robustness_jobs.json',
           EX/P352/'manifests/reserved64.json',
           EX/'P338_P342_p96_dependency_solver_optimization/manifests/development.json',
           EX/'P343_P347_gfnff_gradient_solver_discovery/manifests/independent_roster_from_P342.json',
           EX/'P381_P386_workload_aware_heterogeneous_scheduling/manifests/benchmark_roster.json']
    based=set(); note=[]
    for p in paths:
        rows=ref(p)
        assert isinstance(rows,list),p
        comps=set()
        for row in rows:
            s=row.get('raw') or row.get('slices')
            if s:comps.add(input_comp(s))
        assert comps,p
        based.update(comps)
        note.append(dict(path=str(p.relative_to(EX)),rows=len(rows),compositions=len(comps),sha256=sha256(p.read_bytes()).hexdigest()))
    from csv import DictReader
    with (EX/P415/'P414_independent_online_confirmation/P414_Independent_Test_Manifest.csv').open() as f:
        sealed_targets={r['target'] for r in DictReader(f)}
    data=p116/'data/test/generated.json'
    assert sha256(data.read_bytes()).hexdigest()=='dc65f5f38b231630228e4ea22da3904f6943dfec18a74199b5905c1ca4f870ad'
    usable=[]
    for r in ref(data):
        if r['policy']!='C2' or r['target_id'] in sealed_targets or r['terminal']!='EOS_FINISHED' or r['readout_status']!='OK' or not r['slices']:
            continue
        usable.append(dict(id=r['record_id'],raw=r['slices'],seed=r['reconstruction_seed'],eligible=True,
                           target=r['target_id'],composition=input_comp(r['slices']),checkpoint=r['training_seed']))
    result=[]
    for r in sorted(usable,key=lambda x:digest('P437 confirmation v1|'+x['id'])):
        if r['composition'] in based:continue
        based.add(r['composition']);result.append(r)
        if len(result)==30:break
    write_csv(ROOT/'manifests/independent_exclusions.csv',note)
    return seal_manifest(ROOT/'manifests/full_independent.json',result)


class Lane:
    def __init__(self,path,core):
        self.folder=path
        self.core=core
        self.process=None
        self.attempt=0

    def stop(self):
        p=self.process
        if p is None:return
        if p.poll() is None:
            p.stdin.close()
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid,signal.SIGKILL);p.wait()
        self.process=None

    def start(self):
        folder=self.folder/f'worker_{self.attempt}'
        self.attempt+=1
        folder.mkdir(parents=True)
        with (folder/'worker.log').open('x') as log:
            self.process=subprocess.Popen(['taskset','-c',str(self.core),sys.executable,'-u',str(ROOT/'src/full_worker.py'),str(folder)],
                          stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,cwd=folder,text=True,start_new_session=True)
        expires=monotonic()+420
        while not (folder/'ready').exists():
            if self.process.poll() is not None or monotonic()>expires:raise RuntimeError(f'worker readiness failed {folder}')
            sleep(.10)

    def job(self,r,arms,output):
        order=sorted(arms,key=lambda arm:digest('P437 pair order|'+r['id']+'|'+arm))
        summaries=[]
        for index,arm in enumerate(order):
            folder=output/digest(r['id'])[:22]/arm
            folder.mkdir(parents=True)
            result=folder/'receipt.json'
            began=monotonic()
            problem=None
            try:
                if self.process is None:self.start()
                began=monotonic()
                payload=dict(case_id=r['id'],raw=r['raw'],seed=r['seed'],index=0,eligible=r['eligible'],
                             arm=arm,folder=str(folder),order=index,verbose=True)
                self.process.stdin.write(json.dumps(payload)+'\n')
                self.process.stdin.flush()
                while not result.exists():
                    if self.process.poll() is not None:raise RuntimeError('worker terminated')
                    if monotonic()-began>94:raise TimeoutError('P96 per-job deadline')
                    sleep(.06)
            except (TimeoutError, OSError, RuntimeError) as exc:
                problem=repr(exc);self.stop()
            if problem:
                if not result.exists():result.write_text(json.dumps(dict(case=r['id'],arm=arm,status='WORKER_FAILURE',
                    wall_s=monotonic()-began,optimizer=[],result={},error=problem))+'\n')
                else:(folder/'worker_error.txt').write_text(problem+'\n')
            data=ref(result)
            print(r['id'],arm,data['status'],round(data.get('wall_s',0),3),flush=True)
            solver=data.get('optimizer',[])
            summaries.append(dict(case=r['id'],composition=r['composition'],arm=arm,status=data['status'],
                         receipt=str(result.relative_to(ROOT)),wall_s=data['wall_s'],rss_kib=data.get('peak_kib'),cpu_s=data.get('cpu_s'),
                         cif=data.get('cif_sha'),n_solvers=len(solver),pose=tuple(x['x_end_sha'] for x in solver),
                         trajectory=tuple(x['trace_sha'] for x in solver),gradient=tuple(x['grad_trace_sha'] for x in solver),
                         objective=tuple(x['objectives_sha'] for x in solver),stop=tuple(x['task'] for x in solver),
                         physical=sum(x['physical_scalar_evaluations'] for x in solver),stage2_s=sum(x['stage2_wall_s'] for x in solver),
                         final_geometry=data.get('result',{}).get('diagnostics',{}).get('geometry')))
        return summaries


def run(phase,methods,protocols,rows):
    output=ROOT/'full'/phase
    output.mkdir(parents=True)
    cores=socket_cores()[:4]
    deadline=monotonic()
    arms=[mode+'_'+name for mode in protocols for name in methods]
    (output/'configuration.json').write_text(json.dumps(dict(arms=arms,cores=cores,job_n=len(rows),gpu_h=0),indent=2)+'\n')
    ordered=sorted(rows,key=lambda x:digest('P437 scheduling v1|'+x['id']))
    gate=Barrier(len(cores),timeout=430)
    def lane(args):
        i,c=args
        l=Lane(output/'runtime'/f'lane{i}',c)
        acc=[]
        try:
            l.start()
            gate.wait()
            for r in ordered[i::len(cores)]:acc.extend(l.job(r,arms,output))
        except BaseException:
            gate.abort()
            raise
        finally:l.stop()
        return acc
    with ThreadPoolExecutor(len(cores)) as pool:
        all_rows=[r for x in pool.map(lane,enumerate(cores)) for r in x]
    write_csv(output/'paired_receipts.csv',all_rows)
    (output/'elapsed.json').write_text(json.dumps(dict(seconds=monotonic()-deadline,measurements=len(all_rows),gpu_h=0))+'\n')
    assert len(all_rows)==len(rows)*len(arms),(len(all_rows),len(rows),len(arms))


def main():
    mode=sys.argv[1]
    methods=sys.argv[2].split(',')
    if mode=='development':
        frozen=ROOT/'manifests/full_development.json'
        if frozen.exists():
            expected=frozen.with_suffix('.sha256').read_text().split()[0]
            assert sha256(frozen.read_bytes()).hexdigest()==expected
            rows=ref(frozen)
        else:
            rows=unlocked_dev()
    else:
        assert mode=='independent'
        gate=ref(ROOT/'manifests/full_development_gate.json')
        admitted=gate['admitted']
        assert admitted and any(s in admitted for s in methods),admitted
        rows=unlock_independent()
        if len(rows)<30:
            print('DATA_BLOCKED only',len(rows),'distinct fresh compositions',flush=True)
            return
    assert {'original','broadcast'}<=set(methods)
    run(mode,methods,['native','hard'],rows)


if __name__=='__main__':main()
