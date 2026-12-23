"""Run all real ablations and process-cold controls using a clean shared import template."""
import array
import json
import os
from pathlib import Path
from queue import Queue
import random
import socket
import subprocess
import sys
from time import monotonic,sleep

from common_s01 import OUT,MAN,read,key
from bench import BASE,ABL,ARMS,ordered
from P382_Online_Scheduler import Pool,Worker


class Remote:
    def __init__(self,pid):
        self.pid=pid

    def poll(self):
        try:
            if Path(f"/proc/{self.pid}/stat").read_text().split(") ",1)[1][0]=="Z":
                return 0
        except (OSError,IndexError):
            return 0
        return None

    def wait(self,timeout):
        t=monotonic()+timeout
        while self.poll() is None and monotonic()<t:
            sleep(.02)
        if self.poll() is None:
            raise subprocess.TimeoutExpired("s01-template",timeout)


class BrokerPool(Pool):
    def __init__(self,root,cores,residents,address):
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
            ds=array.array("i",[d for w in self.workers for d in w.pass_fds])
            params=json.dumps(dict(root=str(shared),workers=[w.spec for w in self.workers])).encode()
            with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as c:
                c.connect("\0"+address)
                c.sendmsg([params],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,ds)])
                self.template=Remote(int(c.recv(32)))
            for d in ds:os.close(d)
            while any(w.ready is None for w in self.workers):
                w,e=self.queue.get(timeout=420)
                if e["event"]=="ready":
                    w.ready=e["time"];w.p.pid=e["worker"];w.rss=e["rss_kib"]
                elif e["event"]=="eof":
                    raise RuntimeError(f"Fresh CPU calculator stopped in cohort {shared}")
        except BaseException:
            self.close()
            raise
        self.cold_wall=monotonic()-self.boot


def main():
    import signal
    assert all(all(v.values()) for v in read(BASE/"frozen_correctness.json").values())
    plan=read(MAN/"benchmark_roster.json")
    m=read(MAN/"cpu_map.json")
    cores=m["active_slots"]
    os.sched_setaffinity(0,{m["coordinator_hint"]})
    address="p386-"+key((str(OUT),os.getpid()))[:28]
    broker_file=OUT/"src/cold_broker.py"
    with (OUT/"logs/cold_broker.log").open("w") as log:
        broker=subprocess.Popen([sys.executable,"-u",str(broker_file),address,str(os.getpid())],stdout=log,stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL,start_new_session=True)
    try:
        deadline=monotonic()+480
        while True:
            if (MAN/"cold_broker_import.json").is_file():break
            if broker.poll() is not None or monotonic()>deadline:
                raise RuntimeError("CPU-only library cold startup failed")
            sleep(.2)
        pool=BrokerPool(ABL/"warm_pool",cores[:4],6,address)
        try:
            tape=ordered("alternating",plan)
            policies=["B7",*[f"A{i}" for i in range(1,9)]]
            random.Random(384).shuffle(policies)
            for policy in policies:
                pool.run(tape,ABL/f"ablation__mixed__{policy}",policy,cores[:4])
            for n in (2,6):
                for policy in ("B5","B7"):
                    pool.run(tape,ABL/f"cpu__{n}__{policy}",policy,cores[:n])
            for policy in ("B1","B7"):
                pool.run(tape,ABL/f"memory__8GiB__{policy}",policy,cores[:4],mem_limit_gib=8)
            for group,d in (("small",sorted(plan,key=lambda r:r["n"])[:7]),
                            ("large",sorted(plan,key=lambda r:-r["n"])[:7]),
                            ("angle_proxy",sorted(plan,key=lambda r:-r["angle_proxy"])[:7]),
                            ("slow_fail",sorted(plan,key=lambda r:(r["stratum"]=="fast",-r["history_wall"]))[:8])):
                for policy in ("B5","B7"):
                    pool.run(d,ABL/f"workload__{group}__{policy}",policy,cores[:4])
        finally:pool.close()
        order=list(ARMS);random.Random(383).shuffle(order)
        for policy in order:
            pool=BrokerPool(BASE/f"cold_pool_{policy}",cores[:4],6,address)
            try:pool.run(ordered("original",plan),BASE/f"cold__original__{policy}",policy,cores[:4])
            finally:pool.close()
    finally:
        if broker.poll() is None:
            try:
                with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as c:
                    c.connect("\0"+address)
                    c.send(b'{"stop":true}')
                broker.wait(5)
            except (OSError,subprocess.TimeoutExpired):
                os.killpg(broker.pid,signal.SIGTERM)
                broker.wait(4)


if __name__=="__main__":
    main()
