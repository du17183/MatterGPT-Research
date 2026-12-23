"""Use observed readiness and idle proxy cores to schedule exactly-once P96 jobs."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave7/src"))
import shared_geometry
from shared_geometry import SharedBootstrap
from staged_bootstrap import Bootstrap,ScheduledProxy,ScheduledStream,WarmLauncher,main as pipeline

PRIMARY_CORE_COUNT=6
PROXY_CORES={"p0":12,"alignn":14}
PROXY_NAMES={core:name for name,core in PROXY_CORES.items()}


class MeasuredProxy(ScheduledProxy):
    def launch(self):
        self.epoch+=1
        home=self.root/f"worker-{self.epoch}"
        home.mkdir(parents=True)
        env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
        core=str(PROXY_CORES[self.kind])
        stage=Path(__file__).with_name("resident_proxy_ready.py")
        (home/"launch.json").write_text(json.dumps(dict(time=perf_counter(),core=core))+"\n")
        p=subprocess.Popen(["taskset","-c",core,str(self.python),"-Bu",str(stage),self.kind,str(self.script),
            str(home),str(home/"worker.log")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env=env,start_new_session=True)
        p.stdin.write(json.dumps(self.resource)+"\n")
        p.stdin.flush()
        return p

    def ready_for_loan(self):
        return self.is_ready() and self.backlog()==0

    def is_ready(self):
        return self.epoch>=1 and (self.root/f"worker-{self.epoch}/ready.json").exists()

    def backlog(self):
        with self.lock:
            return sum(not reply.done() for _,reply in self.locations.values())


class MeasuredStream(ScheduledStream):
    def lane(self,kind):
        with self.lock:
            if kind not in self.lanes:
                self.lanes[kind]=MeasuredProxy(kind,self.ref,self.out,True)
            return self.lanes[kind]


class Adaptive(SharedBootstrap):
    broker_entry=Path(__file__)
    geometry_slots=8

    def __init__(self,source,ref,out,mode,generation,policy):
        super().__init__(source,ref,out,mode)
        self.generation=generation
        self.policy=policy
        self.proxy=MeasuredStream(ref,out,True)
        self.routes={}
        self.trace=[]
        self.first_pool=None
        self.device_done=False

    def start(self,cores,env):
        self.worker_env=env
        self.cores=tuple(cores)
        self.started=perf_counter()
        if len(cores)!=self.geometry_slots or tuple(cores[6:8])!=(12,14):
            raise RuntimeError(f"Expected six P96 cores and two proxy cores, received {cores}")
        self.addresses=TemporaryDirectory(prefix="slices-adaptive-")
        self.shared={}
        self.context.mkdir(parents=True,exist_ok=True)
        self.ready=self.context/"shared/ready.json"
        cpuenv=dict(env,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",CUDA_VISIBLE_DEVICES="")
        with (self.context/"broker.log").open("ab") as log:
            self.broker=subprocess.Popen(["taskset","-c",str(cores[PRIMARY_CORE_COUNT-1]),sys.executable,
                "-Bu",str(self.broker_entry),"broker",self.addresses.name,str(self.ready),
                ",".join(map(str,cores)),*self.fixed],env=cpuenv,stdout=log,stderr=log,start_new_session=True)

    def prepare_proxies(self,env):
        # The frozen wrapper reports first pool here. The event loop issues preparation.
        pass

    def select_lane(self,env):
        if self.policy=="route":
            return super().select_lane(env)
        with self.guard:
            if self.selector is not None and self.selector.proc.poll() is None:
                return self.selector
            home=self.context.parent/"selector_resident"
            home.mkdir(exist_ok=True)
            target=self.source/"source/select_d4.py"
            args=["selector-full",str(home/f"bootstrap-{len(self.pulses)}"),str(target),
                str(self.ref/".rebuild_local/local-candidate-pool.py"),
                str(self.ref/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2")]
            core="16" if self.device_done else "10"
            self.selector=WarmLauncher(core,self.primer,home,env,args)
            self.pulse("d4")
            self.trace.append(dict(action="selector",core=int(core),at=perf_counter()-self.started))
            return self.selector

    def lane(self,core,env):
        if self.routes.get(int(core))=="private":
            return Bootstrap.lane(self,core,env)
        return super().lane(core,env)

    def advance_before_release(self,ready):
        pass

    def eligible_loan(self,slot,core,ready,pending,running):
        if self.policy=="route" or not ready or not self.device_done:
            return False
        return self.proxy.lanes[PROXY_NAMES[core]].ready_for_loan()

    def dispatch(self,count,pools,running,executor,rebuild):
        ready=self.ready.is_file() and self.broker.poll() is None
        if not self.device_done and (self.context.parent/"generation_process.json").is_file():
            self.device_done=True
            self.trace.append(dict(action="generation_finished",at=perf_counter()-self.started))
        if not pools:
            self.advance_before_release(ready)
            return
        now=perf_counter()
        if self.first_pool is None:
            self.first_pool=now
            self.trace.append(dict(action="first_release",at=now-self.started,broker_ready=ready))
        waited=now-self.first_pool
        self.proxy.lane("p0")
        if ready or waited>=.55:
            self.proxy.lane("alignn")
        if self.policy!="route" and self.device_done and self.selector is None:
            self.select_lane(self.worker_env)
        if self.policy=="route" and waited>=2 and self.selector is None:
            self.select_lane(self.worker_env)

        pending=sum(len(info["meta"]["requests"])-info["cursor"] for info in pools.values())
        active_private=sum(slot in running and self.routes.get(self.cores[slot])=="private" for slot in range(count))
        for slot,core in enumerate(self.cores):
            if slot in running:
                continue
            loan=slot>=PRIMARY_CORE_COUNT
            if loan and not self.eligible_loan(slot,core,ready,pending,running):
                continue
            if ready:
                route="shared"
            elif self.broker.poll() is not None or waited>=4:
                route="private"
            elif waited>=1.25 and slot<2 and active_private<2:
                route="private"
            else:
                continue
            for folder,info in pools.items():
                index=info["cursor"]
                if index>=len(info["meta"]["requests"]):
                    continue
                self.routes[core]=route
                fut=executor.submit(rebuild,info["meta"],folder,index,info["enqueue"],slot)
                info["futures"].append(fut)
                info["cursor"]+=1
                running[slot]=fut
                if route=="private":
                    active_private+=1
                job=info["meta"]["requests"][index]
                self.trace.append(dict(action="dispatch",at=perf_counter()-self.started,
                    pool=folder.name,draw=index,request=job["request_id"],core=core,
                    route=route,lent=loan,broker_ready=ready))
                pending-=1
                break

    def close(self):
        try:
            super().close()
        finally:
            if self.context.parent.is_dir():
                (self.context.parent/"adaptive_trace.json").write_text(json.dumps(self.trace,indent=2)+"\n")


def broker():
    original=shared_geometry.worker_service
    def low_priority(address,core,*args):
        if int(core) in PROXY_NAMES:
            os.nice(8)
        return original(address,core,*args)
    shared_geometry.worker_service=low_priority
    return shared_geometry.main()


def main():
    if sys.argv[1]=="broker":
        return broker()
    policy=sys.argv.pop(1)
    if policy not in ("adaptive","route"):
        raise ValueError(policy)
    adapter=None
    generation=Path(sys.argv[4]).resolve()

    def factory(source,ref,out,mode):
        nonlocal adapter
        adapter=Adaptive(source,ref,out,mode,generation,policy)
        return adapter

    def dispatch(*args):
        adapter.dispatch(*args)

    return pipeline(dispatch=dispatch,bootstrap_class=factory)


if __name__=="__main__":
    raise SystemExit(main())
