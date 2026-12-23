"""Real subprocess-event scheduler. Each P96 continuation resumes in its owning process."""
import json
import os
from pathlib import Path
from queue import Empty,Queue
import random
import signal
import subprocess
import sys
import threading
from time import monotonic,process_time,sleep

from P382_Backpressure_Controller import allowed
from P382_Resource_Allocator import Allocator
from P382_Workload_Predictor import estimate
from common_s01 import OUT,dump,read

STAGED=OUT/"src/staged_worker.py"


class SlotProcess:
    def __init__(self,inlet):
        self.stdin=os.fdopen(inlet,"w",buffering=1)
        self.pid=None
        self.exited=False

    def poll(self):
        return 0 if self.exited else None

    def wait(self,timeout):
        until=monotonic()+timeout
        while not self.exited and monotonic()<until:
            sleep(.01)
        if not self.exited:
            raise subprocess.TimeoutExpired("worker",timeout)


class Worker:
    def __init__(self,root,label,cpu,events):
        self.folder=root/f"worker_{label}"
        self.folder.mkdir(parents=True)
        self.job=None
        self.pending=None
        self.stage=0
        self.queued=0.
        self.started=None
        self.active=[]
        self.rss=0
        self.events=events
        rd,wd=os.pipe()
        child_read,parent_write=os.pipe()
        self.pass_fds=(child_read,wd)
        self.spec=dict(folder=str(self.folder),cpu=cpu,read_fd=child_read,write_fd=wd)
        self.p=SlotProcess(parent_write)
        self.thread=threading.Thread(target=self.reader,args=(rd,),daemon=True)
        self.thread.start()
        self.boot=monotonic()
        self.ready=None

    def reader(self,fd):
        try:
            with os.fdopen(fd) as f:
                for line in f:
                    self.events.put((self,json.loads(line)))
        finally:
            self.p.exited=True
            self.events.put((self,dict(event="eof",time=monotonic())))

    def send(self,data):
        print(json.dumps(data),file=self.p.stdin,flush=True)

    def terminate(self):
        if not self.p.stdin.closed:
            self.p.stdin.close()
        if self.p.pid and self.p.poll() is None:
            try:self.p.wait(.4)
            except subprocess.TimeoutExpired:
                try:os.killpg(self.p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:self.p.wait(2)
                except subprocess.TimeoutExpired:
                    try:os.killpg(self.p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    self.p.wait(3)
        self.thread.join(timeout=1)


class Pool:
    def __init__(self,root,cores,residents):
        self.cores=cores
        self.queue=Queue()
        self.root=root
        self.boot=monotonic()
        self.workers=[]
        self.template=None
        try:
            for i in range(residents):
                self.workers.append(Worker(root,i,cores[i%len(cores)],self.queue))
            shared=root/"template"
            shared.mkdir()
            config=root/"worker_launch.json"
            dump(config,[w.spec for w in self.workers])
            descriptors=tuple(d for w in self.workers for d in w.pass_fds)
            with (shared/"template.log").open("w") as log:
                self.template=subprocess.Popen([sys.executable,"-u",str(STAGED),str(shared),str(config)],
                    stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,pass_fds=descriptors,start_new_session=True,cwd=shared)
            for d in descriptors:os.close(d)
            while any(w.ready is None for w in self.workers):
                w,e=self.queue.get(timeout=420)
                if e["event"]=="ready":
                    w.ready=e["time"]
                    w.p.pid=e["worker"]
                    w.rss=e["rss_kib"]
                elif e["event"]=="eof":
                    raise RuntimeError(f"Worker failed during startup: {w.folder}; template {shared}")
        except BaseException:
            self.close()
            raise
        self.cold_wall=monotonic()-self.boot

    def close(self):
        for w in self.workers:
            w.terminate()
        if self.template is not None and self.template.poll() is None:
            try:self.template.wait(3)
            except subprocess.TimeoutExpired:
                os.killpg(self.template.pid,signal.SIGTERM)
                self.template.wait(5)

    def run(self,plan,run,policy,cores,*,staged=True,mem_limit_gib=12,refine_limit=2):
        run.mkdir(parents=True)
        cap=min(len(self.workers),int(mem_limit_gib/2))
        cores=cores[:min(len(cores),cap)]
        assert cores and len(plan)==len({r["case_id"] for r in plan})
        meter=Allocator(cores,min(refine_limit,len(cores)))
        live=[w for w in self.workers[:cap] if w.p.poll() is None]
        pending=[dict(r, arrival=i) for i,r in enumerate(plan)]
        start=monotonic()
        cpu_start=process_time()
        events=[]
        summaries=[]
        dyn=policy in {"B7","A1","A2","A3","A4","A5","A6"}
        age_enabled=policy!="A6"
        flags=dict(stages=policy!="A1",update=policy!="A3",uncertain=policy!="A5")
        predicted=sorted(x["refinement_upper"] for x in plan)
        credit=max(.25,3*predicted[len(predicted)//2])
        overhead=0.
        aging=0
        resource_waits=0
        peak=0
        observed_rss=0

        def log(action,**info):
            events.append(dict(t=monotonic()-start,kind=action,policy=policy,**info))

        for task in pending:
            log("submit",case=task["case_id"])
            log("queue_enter",case=task["case_id"],stage=0)

        def rank(task,stage,age,observed):
            arrival=task["arrival"]
            if policy in {"B0","B1"}:return (arrival,)
            if policy=="B2":return (task["n"],arrival)
            if policy=="B3":return (task["history_wall"],arrival)
            if policy in {"B4","A7"}:return (task["raw_total"],arrival)
            if policy=="B5":return (-task["raw_total"],arrival)
            if policy in {"B6","A8"}:return (0 if stage else 1,arrival)
            remaining,downstream=estimate(task,stage,observed,**flags)
            # Prefer critical tails when the refine queue allows, and preserve old arrivals.
            match=0. if policy=="A2" else (.20 if stage==2 else 0.)
            if age_enabled and age>=5:
                return (0,-age,arrival)
            return (1,-remaining-match*downstream-.08*age,arrival)

        def rss_kib(w):
            try:
                with open(f"/proc/{w.p.pid}/status") as f:
                    return next((int(line.split()[1]) for line in f if line.startswith("VmRSS:")),0)
            except OSError:return 0

        last_mem_check=start-1
        while len(summaries)<len(plan):
            stamp=monotonic()
            while True:
                try:w,e=self.queue.get_nowait()
                except Empty:break
                event=e["event"]
                if w not in live:
                    continue
                if event=="stage_start":
                    w.started=e["time"]
                    log("stage_start",case=e["case"],stage=e["stage"],worker=w.p.pid,source_t=e["time"]-start,paused_wall_s=e.get("paused_wall_s",0))
                elif event in ("handoff","done","eof"):
                    if w.job is None:
                        continue
                    active=0. if w.started is None else max(0,e["time"]-w.started)
                    if w.started is not None:
                        w.active.append(active)
                    meter.free(w.p.pid)
                    log("release",case=w.job["case_id"],stage=e.get("stage"),worker=w.p.pid,active_wall_s=active)
                    if event=="handoff":
                        w.pending=e["next_stage"]
                        w.queued=e["time"]
                        w.started=None
                        log("queue_enter",case=w.job["case_id"],stage=w.pending)
                    else:
                        rec=read(Path(e["path"])) if event=="done" else {"status":"WORKER_DIED"}
                        summaries.append(dict(case=w.job["case_id"],status=rec["status"],cif_sha=rec.get("cif_sha"),
                            cif=rec.get("cif"), receipt=e.get("path"),active_s=sum(w.active),latency_s=e["time"]-start,
                            request_cpu_s=rec.get("cpu_s"),cores=len(cores),first_wait_s=w.job["first_wait_s"]))
                        w.job=None;w.pending=None;w.started=None;w.active=[]
                        log("finish",case=summaries[-1]["case"],status=rec["status"])
                        if event=="eof":
                            live.remove(w)
            stamp=monotonic()
            if stamp-last_mem_check>=.25:
                observed_rss=max(observed_rss,sum(rss_kib(w) for w in self.workers))
                last_mem_check=stamp
                if observed_rss>mem_limit_gib*1024**2:
                    log("memory_guard",rss_sum_kib=observed_rss)
                    dump(run/"trace.json",events)
                    raise RuntimeError("RSS envelope exceeded")
            for w in list(live):
                if w.job and w.started is not None and stamp-w.started+sum(w.active)>90:
                    meter.free(w.p.pid)
                    try:os.killpg(w.p.pid,signal.SIGTERM)
                    except ProcessLookupError:pass
                    w.terminate();live.remove(w)
                    deadline=Path(w.job["folder"])/"deadline.json"
                    dump(deadline,dict(status="TIMEOUT",case=w.job["case_id"],limit="90 active seconds",evidence="isolated worker reaped"))
                    summaries.append(dict(case=w.job["case_id"],status="TIMEOUT",cif_sha=None,cif=None,receipt=str(deadline),
                        active_s=sum(w.active)+stamp-w.started,latency_s=stamp-start,request_cpu_s=None,
                        cores=len(cores),first_wait_s=w.job["first_wait_s"]))
                    log("finish",case=w.job["case_id"],status="TIMEOUT")
            if not live:
                for task in pending:
                    summaries.append(dict(case=task["case_id"],status="INFRASTRUCTURE_NOT_EXECUTED",cif_sha=None,
                                          latency_s=monotonic()-start,cores=len(cores),active_s=0))
                break
            t0=monotonic()
            WIP=[w for w in live if w.job is not None]
            peak=max(peak,len(WIP))
            continuing=[w for w in WIP if w.pending is not None]
            choices=[(rank(w.job,w.pending,stamp-w.queued,w.active),w,w.job,w.pending) for w in continuing if meter.permitted(w.pending)]
            idle=next((w for w in live if w.job is None),None)
            blocked=False
            if pending and idle and meter.permitted(0):
                pressure=sum(estimate(w.job,w.pending if w.pending is not None else w.stage,w.active,**flags)[1]
                             for w in WIP if w.stage < 2 or w.pending is not None)
                local=[]
                for task in pending:
                    q,reason=allowed(policy,stamp-start,len(WIP),pressure,credit,estimate(task,0,[],**flags)[1],
                                     len(live),len(cores),bool(continuing),age_enabled)
                    if q:local.append((rank(task,0,stamp-start,[]),idle,task,0,reason))
                    else:blocked=True
                if local:
                    k,w,task,stage,rule=min(local,key=lambda x:x[0])
                    choices.append((k,w,task,stage))
                    if rule=="age_override":aging+=1
            if continuing and not choices or blocked:resource_waits+=1
            chosen=min(choices,key=lambda a:a[0]) if choices else None
            overhead+=monotonic()-t0
            if chosen:
                _,w,task,stage=chosen
                location=meter.reserve(w.p.pid,stage)
                if stage:
                    w.pending=None
                    permit={"resume":task["case_id"],"stage":stage}
                else:
                    pending.remove(task)
                    sub=run/task["case_id"]
                    sub.mkdir()
                    permit=dict(case_id=task["case_id"],raw=task["raw"],seed=task["seed"],index=task["index"],
                                arm="B6",batch_policy="ordered_c",folder=str(sub),order=task["arrival"],staged=staged)
                    task.update(first_wait_s=monotonic()-start,folder=str(sub))
                    w.job=task
                log("dispatch",case=task["case_id"],stage=stage,core=location,worker=w.p.pid)
                w.stage=stage
                w.started=monotonic()
                w.send(permit)
            elif len(summaries)<len(plan):
                sleep(.008)
        total=monotonic()-start
        assert {x["case"] for x in summaries}=={x["case_id"] for x in plan}
        dump(run/"trace.json",events)
        record=dict(policy=policy,makespan_s=total,controller_cpu_s=process_time()-cpu_start,decision_s=overhead,
            actual_results=summaries,age_trigger_count=aging,resource_wait_polls=resource_waits,peak_resident=peak,
            cold_start_s=self.cold_wall,rss_peak_sum_kib=observed_rss,cores=cores,refine_limit=meter.refine_limit,
            configured_workers=len(self.workers),eligible_resident_cap=cap,mem_limit_gib=mem_limit_gib,
            final_completed=len(summaries), distinct_bytes=len({x["cif_sha"] for x in summaries if x["cif_sha"] and x["status"]=="UNIQUE_CIF"}))
        dump(run/"batch.json",record)
        print(run.name,round(total,3),len(summaries),flush=True)
        return record
