"""Readiness-aware admission on the same physical CPU set as the controls."""
import os
from pathlib import Path
import sys
from time import perf_counter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"innovation2-wave8/src"))
from adaptive_runtime import Adaptive,PRIMARY_CORE_COUNT,PROXY_NAMES,shared_geometry
from staged_bootstrap import main as pipeline


class Readiness(Adaptive):
    broker_entry=Path(__file__)
    geometry_slots=9

    def __init__(self,*args):
        super().__init__(*args)
        self.selecting=False

    def selector_command(self,*args,**kwargs):
        self.selecting=True
        try:
            return super().selector_command(*args,**kwargs)
        finally:
            self.selecting=False

    def can_lend(self,core,slot,pending,running):
        if not self.device_done or not pending:
            return False
        if core==16:
            selector_ready=any((self.context.parent/"selector_resident").glob("*/warm.json"))
            return not self.selecting and (selector_ready or pending>=3)
        lane=self.proxy.lanes[PROXY_NAMES[core]]
        if lane.is_ready():
            return lane.backlog()<=3+min(pending//2,3)
        other=7 if slot==6 else 6
        return pending>=4 and other not in running

    def dispatch(self,count,pools,running,executor,rebuild):
        status=self.broker.poll()
        ready=status is None and self.ready.is_file()
        now=perf_counter()
        if not self.device_done and (self.context.parent/"generation_process.json").is_file():
            self.device_done=True
            self.trace.append(dict(action="generation_finished",at=now-self.started))
        if not pools:
            return
        if self.first_pool is None:
            self.first_pool=now
            self.trace.append(dict(action="first_release",at=now-self.started,broker_ready=ready))
        self.proxy.lane("p0")
        if ready or now-self.first_pool>=.55:
            self.proxy.lane("alignn")
        if self.device_done and self.selector is None:
            self.select_lane(self.worker_env)

        pending=sum(len(info["meta"]["requests"])-info["cursor"] for info in pools.values())
        # A cold private worker incurs its own several-second initialization.
        # Wait for a live shared broker until both a release-relative and
        # a process-relative deadline expire, or bypass it if it has exited.
        overdue=(now-self.started>=6 and now-self.first_pool>=3)
        if not ready and status is None and not overdue:
            return
        for slot,core in enumerate(self.cores):
            if slot in running or not pending:
                continue
            lent=slot>=PRIMARY_CORE_COUNT
            if lent and (not ready or not self.can_lend(core,slot,pending,running)):
                continue
            for folder,info in pools.items():
                index=info["cursor"]
                rows=info["meta"]["requests"]
                if index>=len(rows):
                    continue
                route="shared" if ready else "private"
                self.routes[core]=route
                task=executor.submit(rebuild,info["meta"],folder,index,info["enqueue"],slot)
                info["futures"].append(task)
                info["cursor"]+=1
                running[slot]=task
                self.trace.append(dict(action="dispatch",at=perf_counter()-self.started,
                    pool=folder.name,draw=index,request=rows[index]["request_id"],core=core,
                    route=route,lent=lent,broker_ready=ready))
                pending-=1
                break


def broker():
    original=shared_geometry.worker_service
    def lower_priority(address,core,*args):
        if int(core) in (12,14,16):
            os.nice(8)
        return original(address,core,*args)
    shared_geometry.worker_service=lower_priority
    return shared_geometry.main()


def main():
    if sys.argv[1]=="broker":
        return broker()
    generation=Path(sys.argv[4]).resolve()
    state=None

    def make(source,ref,out,mode):
        nonlocal state
        state=Readiness(source,ref,out,mode,generation,"adaptive")
        return state

    def dispatch(*args):
        state.dispatch(*args)

    return pipeline(dispatch=dispatch,bootstrap_class=make)


if __name__=="__main__":
    raise SystemExit(main())
