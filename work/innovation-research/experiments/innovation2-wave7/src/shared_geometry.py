"""Share one initialized CPU geometry context with the frozen exact worker lanes."""
import json
import os
from pathlib import Path
import resource
import signal
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter,sleep
import traceback

from prime_worker import GeometryContext,adapted_worker,prime_geometry,request_log
from staged_bootstrap import Bootstrap,main as pipeline


def worker_service(address,core,worker,fixed,context,code):
    os.sched_setaffinity(0,{int(core)})
    cwd=Path.cwd()
    paths=sys.path.copy()
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
        listener.bind(str(address))
        listener.listen(1)
        connection,_=listener.accept()
        with connection,connection.makefile("rwb") as control:
            for message in control:
                job=json.loads(message)
                result=dict(id=job["id"],pid=os.getpid(),returncode=0)
                try:
                    with request_log(Path(job["log"])):
                        sys.argv=[str(worker),*fixed,*job["args"]]
                        ns={"__file__":str(worker),"__name__":"__main__","_get_geometry":context.get}
                        try:
                            exec(code,ns)
                        except SystemExit as exc:
                            if exc.code not in (None,0):
                                raise
                except (Exception,SystemExit) as exc:
                    result.update(returncode=1,error=repr(exc),traceback=traceback.format_exc())
                finally:
                    context.restore()
                    sys.path[:]=paths
                    os.chdir(cwd)
                result["peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                control.write((json.dumps(result)+"\n").encode())
                control.flush()
                if result["returncode"]:
                    return 1
    return 0


def broker(addresses,receipt,cores,worker,fixed):
    out=receipt.parent
    out.mkdir()
    context=GeometryContext()
    original_cwd=Path.cwd()
    original_path=sys.path.copy()
    t=perf_counter()
    with request_log(out/"prepare.log"):
        prime_geometry(out,worker,fixed,context)
    context.restore()
    sys.path[:]=original_path
    os.chdir(original_cwd)
    code=adapted_worker(worker)
    threads=len(list(Path("/proc/self/task").iterdir()))
    if threads!=1:
        raise RuntimeError(f"Geometry broker expected one OS thread during fork, observed {threads}")
    children={}
    for core in cores:
        pid=os.fork()
        if pid==0:
            try:
                return worker_service(addresses/f"c{core}",core,worker,fixed,context,code)
            except BaseException:
                traceback.print_exc()
                return 1
        children[core]=pid
    receipt.write_text(json.dumps(dict(start=t,ready=perf_counter(),workers=children,
        parent_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,threads=threads),indent=2)+"\n")
    for pid in children.values():
        os.waitpid(pid,0)
    return 0


class SharedLane:
    def __init__(self,core,process,address,fallback):
        self.core=core
        self.proc=process
        self.address=str(address)
        self.fallback=fallback
        self.requests=0
        self.conn=None
        self.control=None
        self.closed=False

    def connect(self):
        t=perf_counter()
        while self.proc.poll() is None and perf_counter()-t<35:
            sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
            try:
                sock.connect(self.address)
            except (FileNotFoundError,ConnectionRefusedError):
                sock.close()
                sleep(.02)
                continue
            self.conn=sock
            self.control=sock.makefile("rwb")
            return True
        return False

    def run(self,args,log,timeout,started):
        if self.conn is None and not self.connect():
            self.stop()
            return self.fallback().run(args,log,timeout,started)
        self.conn.settimeout(timeout)
        self.requests+=1
        base=dict(start=started,worker_sequence=self.requests,log=str(log))
        try:
            req=dict(id=self.requests,args=list(map(str,args)),log=str(log))
            self.control.write((json.dumps(req)+"\n").encode())
            self.control.flush()
            answer=json.loads(self.control.readline())
            if answer["id"]!=self.requests:
                raise RuntimeError("Unexpected geometry broker receipt sequence")
            if answer.get("traceback"):
                with log.open("a") as stream:
                    stream.write(answer["traceback"])
            return dict(**base,end=perf_counter(),worker_pid=answer["pid"],returncode=answer["returncode"],
                        worker_max_rss_kib=answer["peak_rss_kib"],worker_error=answer.get("error"))
        except (OSError,RuntimeError,ValueError) as exc:
            self.stop()
            return dict(**base,end=perf_counter(),returncode=1,worker_error=str(exc))

    def stop(self):
        self.closed=True
        if self.control is not None:
            self.control.close()
        if self.conn is not None:
            self.conn.close()


class SharedBootstrap(Bootstrap):
    def start(self,cores,env):
        super().start(cores,env)
        self.addresses=TemporaryDirectory(prefix="slices-cow-")
        self.shared={}
        home=self.context/"shared"
        self.context.mkdir(exist_ok=True,parents=True)
        cpuenv=dict(env,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",CUDA_VISIBLE_DEVICES="")
        with (self.context/"broker.log").open("ab") as log:
            self.broker=subprocess.Popen(["taskset","-c",str(cores[-1]),sys.executable,"-Bu",str(Path(__file__)),
                "broker",self.addresses.name,str(home/"ready.json"),",".join(map(str,cores)),*self.fixed],
                env=cpuenv,stdout=log,stderr=log,start_new_session=True)

    def lane(self,core,env):
        with self.guard:
            parent=super()
            if self.broker.poll() is not None or (core in self.shared and self.shared[core].closed):
                return parent.lane(core,env)
            if core not in self.shared:
                address=Path(self.addresses.name)/f"c{core}"
                self.shared[core]=SharedLane(core,self.broker,address,lambda:parent.lane(core,env))
            return self.shared[core]

    def close(self):
        for lane in getattr(self,"shared",{}).values():
            lane.stop()
        if hasattr(self,"broker"):
            try:
                self.broker.wait(timeout=2)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(self.broker.pid,signal.SIGTERM)
                except ProcessLookupError:
                    pass
                self.broker.wait(timeout=3)
            finally:
                self.addresses.cleanup()
        super().close()


class PacedSharedBootstrap(SharedBootstrap):
    def start(self,cores,env):
        super().start(cores,env)
        self.first_pool_seen=True
        self.when(1.5,"p0",lambda:self.proxy.lane("p0"))
        self.when(2.5,"alignn",lambda:self.proxy.lane("alignn"))
        self.when(3.5,"selector",lambda:self.select_lane(env))


def main():
    if sys.argv[1]=="broker":
        _,_,addresses,receipt,cores,worker,*fixed=sys.argv
        return broker(Path(addresses),Path(receipt),cores.split(","),Path(worker),fixed)
    if sys.argv[1]=="paced":
        sys.argv.pop(1)
        return pipeline(bootstrap_class=PacedSharedBootstrap)
    return pipeline(bootstrap_class=SharedBootstrap)


if __name__=="__main__":
    raise SystemExit(main())
