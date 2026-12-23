"""Warm CPU workers use sealed file-queue commands and exclusive per-run lanes."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from time import monotonic,sleep
import os,sys,subprocess,signal
from common438 import R,put,read,key

POOL=R/'runtime/workers'


def topology():
    group={}
    for c in sorted(os.sched_getaffinity(0)):
        p=Path(f'/sys/devices/system/cpu/cpu{c}/topology')
        socket=(p/'physical_package_id').read_text().strip();core=(p/'core_id').read_text().strip()
        group.setdefault((socket,core),c)
    first=next(iter(group))[0]
    return [c for (s,k),c in group.items() if s==first]


def currents():
    values={}
    for t in Path('/proc/stat').read_text().splitlines():
        f=t.split();
        if f and f[0].startswith('cpu') and f[0][3:].isdigit():
            n=list(map(int,f[1:9]));values[int(f[0][3:])]=(sum(n),n[3]+n[4])
    return values


def oversee():
    POOL.mkdir(exist_ok=False,parents=True)
    cpus=topology(); old=currents();sleep(.5);new=currents()
    idle={c:(new[c][1]-old[c][1])/max(1,new[c][0]-old[c][0]) for c in cpus}
    # Leave headroom for shared workloads and select independent physical cores.
    selected=sorted(cpus,key=lambda c:(-idle[c],c))[:8];n=4
    if (R/'manifests/resources_initial.json').is_file():
        selected=read(R/'manifests/resources_initial.json')['cpus']
        assert set(selected)<=set(cpus)
    put(R/'manifests/resources.json',dict(cpus=selected,lanes=n,idle_fraction={str(c):idle[c] for c in selected},
        estimated_seconds=[300,1450],gpu_hours=0,load=os.getloadavg(),numa='single socket',operator_cpu_limit=8,
        mem_available=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))))
    processes=[]
    started_at=monotonic()
    try:
        for i in range(n):
            lane=POOL/str(i);lane.mkdir();(lane/'inbox').mkdir()
            with (lane/'worker.log').open('x') as log:
                p=subprocess.Popen(['taskset','-c',str(selected[i]),sys.executable,'-u',str(R/'src/worker438.py'),str(lane)],
                                   cwd=lane,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            processes.append(p)
        while not (R/'runtime/stop_workers').exists():
            exited=[(i,p.returncode) for i,p in enumerate(processes) if p.poll() is not None]
            if exited:raise RuntimeError(f'worker unexpectedly stopped {exited}')
            if not (POOL/'ready').exists() and all((POOL/str(i)/'ready').exists() for i in range(n)):
                put(POOL/'ready.json',dict(cold_seconds=monotonic()-started_at,lanes=n))
                (POOL/'ready').touch()
                print('CPU workers ready',monotonic()-started_at,flush=True)
            if not (POOL/'ready').exists() and monotonic()-started_at>480:
                raise TimeoutError('warm pool preparation')
            sleep(.3)
    except BaseException as ex:
        put(POOL/'fatal.json',dict(error=repr(ex)))
        raise
    finally:
        for p in processes:
            if p.poll() is None:
                try:p.wait(3)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid,signal.SIGTERM)
                    try:p.wait(3)
                    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
        put(POOL/'released.json',dict(returncodes=[p.poll() for p in processes],gpu_hours=0))


def ready():
    start=monotonic()
    while not (POOL/'ready').exists():
        if (POOL/'fatal.json').exists():raise RuntimeError(read(POOL/'fatal.json'))
        if monotonic()-start>550:raise TimeoutError('worker pool never ready')
        sleep(.3)


def call(lane,job,arm,mode,cores,path,*,blas=1,repeat=0):
    out=path/key(job['id'])[:18]/f'{mode}_{arm}_r{repeat}'
    out.mkdir(parents=True)
    msg={**job,'arm':arm,'mode':mode,'cores':cores,'folder':str(out),'blas':blas,'repeat':repeat}
    put(POOL/str(lane)/'inbox'/f'{key(str(out))}.json',msg)
    result=out/'receipt.json'
    begin=monotonic()
    while not result.exists():
        if (POOL/'fatal.json').exists():raise RuntimeError(read(POOL/'fatal.json'))
        if monotonic()-begin>105:
            put(out/'controller_timeout.json',dict(case=job['id'],lane=lane,seconds=monotonic()-begin))
            raise TimeoutError(out)
        sleep(.04)
    r=read(result)
    print(path.name,job['id'],mode,arm,r['status'],round(r['wall_s'],3),flush=True)
    return dict(case=job['id'],composition=job['composition'],stratum=job['stratum'],arm=arm,mode=mode,repeat=repeat,
        receipt=str(result.relative_to(R)),**{k:r[k] for k in ('status','cif_sha','wall_s','cpu_s','cpus','blas','cold_job','force_calls','peak_rss_kib',
        'voluntary_switches','involuntary_switches','rss_start_kib','rss_end_kib','child_cpu_s')},
        physical=sum(z['physical_scalar_evaluations'] for z in r['optimizer']),
        stage2_s=sum(z['stage2_wall_s'] for z in r['optimizer']),
        median_fg_s=(r['optimizer'][0]['median_fg_s'] if len(r['optimizer'])==1 else None),
        solver_calls=len(r['optimizer']))


if __name__=='__main__':oversee()
