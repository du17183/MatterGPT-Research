"""Cooperative continuations around the unmodified P370 B6 numerical worker."""
import json
import os
from pathlib import Path
import runpy
import signal
import sys
import faulthandler
from types import SimpleNamespace
from time import monotonic

from p400_common import OUT

incoming=sys.stdin
channel=os.fdopen(int(os.environ["S01_EVENT_FD"]),"w",buffering=1) if "S01_EVENT_FD" in os.environ else None
current={}
state={"stage":0}


def emit(event,**extra):
    channel.write(json.dumps(dict(event=event,worker=os.getpid(),time=monotonic(),case=current.get("case_id"),**extra))+"\n")


def job_stream():
    for line in incoming:
        current.clear()
        current.update(json.loads(line))
        state["stage"]=0
        emit("stage_start",stage=0)
        yield line


def handoff(stage):
    if stage<=state["stage"] or not current.get("staged"):
        return
    active,interval=signal.setitimer(signal.ITIMER_REAL,0)
    started=monotonic()
    emit("handoff",stage=state["stage"],next_stage=stage)
    command=incoming.readline()
    if not command:
        raise RuntimeError("Scheduler ended while P96 continuation was pending")
    permit=json.loads(command)
    if permit!={"resume":current["case_id"],"stage":stage}:
        raise RuntimeError(f"Invalid continuation permit: {permit}")
    state["stage"]=stage
    if active:
        signal.setitimer(signal.ITIMER_REAL,active,interval)
    emit("stage_start",stage=stage,paused_wall_s=monotonic()-started)


def enter_template(config):
    # The parent preloads one canonical CPU object. Workers are independent COW processes.
    global incoming,channel
    pids=[]
    descriptors={int(slot[k]) for slot in config for k in ("read_fd","write_fd")}
    for slot in config:
        pid=os.fork()
        if pid:
            pids.append(pid)
            continue
        try:
            os.setsid()
            os.sched_setaffinity(0,{slot["cpu"]})
            for descriptor in descriptors-{slot["read_fd"],slot["write_fd"]}:
                os.close(descriptor)
            incoming=os.fdopen(slot["read_fd"],"r")
            channel=os.fdopen(slot["write_fd"],"w",buffering=1)
            with open(slot["folder"]+"/worker.log","a") as log:
                os.dup2(log.fileno(),1)
                os.dup2(log.fileno(),2)
            os.chdir(slot["folder"])
        except BaseException:
            import traceback
            traceback.print_exc()
            os._exit(1)
        return
    for descriptor in descriptors:
        os.close(descriptor)
    while pids:
        child,status=os.wait()
        if child in pids:pids.remove(child)
    os._exit(0)


def worker(folder,template=None):
    import replay95
    from slices.tobascco_net import Net

    old_setup=replay95.setup

    def setup(path,limit):
        original,watch=old_setup(path,limit)
        dec=original.DECODER
        original_metric=Net.get_metric_tensor
        def metric(net,*args,**options):
            if watch.active:
                handoff(1)
            return original_metric(net,*args,**options)
        Net.get_metric_tensor=metric
        for name in ("relax","relax_large_cell1","relax_large_cell2"):
            call=getattr(dec,name)
            def refine(*args,_call=call,**kwargs):
                if watch.active:
                    handoff(2)
                return _call(*args,**kwargs)
            setattr(dec,name,refine)
        return original,watch

    replay95.setup=setup
    tool=runpy.run_path(str(OUT/"reproduction/profile_sources/p96_worker_audited.py"))
    namespace=tool["worker"].__globals__
    if template is not None:
        namespace["faulthandler"]=SimpleNamespace(dump_traceback_later=lambda *a,**k: None,
                                                 cancel_dump_traceback_later=lambda: None)
    old_dump=namespace["dump"]
    def publish(path,receipt):
        old_dump(path,receipt)
        if path.name=="startup.json":
            if template is not None:
                enter_template(template)
            emit("ready",rss_kib=receipt["peak_kib"])
        if path.name=="receipt.json":
            emit("done",stage=state["stage"],path=str(path),status=receipt["status"],rss_kib=receipt["peak_kib"])
    namespace["dump"]=publish
    sys.stdin=job_stream()
    tool["worker"](folder)


if __name__=="__main__":
    worker(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv)>2 else None)
