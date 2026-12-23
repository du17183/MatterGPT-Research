"""Fork CPU proxy and selector siblings from the authenticated P96 startup."""
import json
import os
from pathlib import Path
import resource
import socket
import sys
from time import perf_counter,sleep
import traceback

from adaptive_runtime import Adaptive,MeasuredProxy,MeasuredStream,PROXY_NAMES
import resident_proxy_ready
from prime_worker import GeometryContext,adapted_worker,prime_geometry,request_log,run as run_primer
from shared_geometry import SharedLane,worker_service
from staged_bootstrap import main as pipeline


def bind_stage(address,core,handler,argv):
    os.sched_setaffinity(0,{core})
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
        listener.bind(str(address))
        listener.listen(1)
        conn,_=listener.accept()
        with conn:
            os.dup2(conn.fileno(),0)
            os.dup2(conn.fileno(),1)
            sys.argv=argv
            return handler()


def p0_main():
    mod=resident_proxy_ready.resident_proxy
    mod.setup=resident_proxy_ready.setup
    return mod.main()


def launch_child(func,*args):
    pid=os.fork()
    if pid!=0:
        return pid
    try:
        code=func(*args)
    except BaseException:
        traceback.print_exc()
        code=1
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
    os._exit(code or 0)


def geometry_child(address,core,*args):
    if int(core) in PROXY_NAMES or int(core)==16:
        os.nice(8)
    return worker_service(address,core,*args)


def broker(addresses,receipt,cores,worker,fixed):
    home=receipt.parent
    home.mkdir()
    output=home.parent.parent
    work=GeometryContext()
    old_cwd=Path.cwd()
    old_path=sys.path.copy()
    start=perf_counter()
    with request_log(home/"prepare.log"):
        prime_geometry(home,worker,fixed,work)
    work.restore()
    os.chdir(old_cwd)
    sys.path[:]=old_path
    body=adapted_worker(worker)
    threads=len(list(Path("/proc/self/task").iterdir()))
    if threads!=1:
        raise RuntimeError(f"Fork requires one broker OS thread, observed {threads}")
    children={}
    for core in cores:
        children[core]=launch_child(geometry_child,addresses/f"c{core}",core,worker,fixed,work,body)
    _,upstream,source,*_=map(Path,fixed)
    ref=upstream.parents[3]
    frozen=ref/".rebuild_local/local-candidate-pool.py"
    p0=output/"p0-resident"/"worker-1"
    side={}
    side["p0"]=launch_child(bind_stage,addresses/"proxy-p0",12,p0_main,
        ["tree-p0","p0",str(frozen),str(p0),str(p0/"worker.log")])
    side["d4"]=launch_child(bind_stage,addresses/"selector",16,run_primer,
        ["tree-d4","selector-full",str(output/"selector_resident/tree"),str(source/"source/select_d4.py"),
         str(frozen),str(upstream)])
    data=dict(start=start,ready=perf_counter(),workers=children,side=side,threads=threads,
              parent_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    temp=receipt.with_suffix(".tmp")
    temp.write_text(json.dumps(data,indent=2)+"\n")
    temp.replace(receipt)
    for pid in (*children.values(),*side.values()):
        os.waitpid(pid,0)
    return 0


class ProxyConnection:
    def __init__(self,connection):
        self.connection=connection
        self.stdin=connection.makefile("w",encoding="utf-8")
        self.stdout=connection.makefile("r",encoding="utf-8")

    def close(self):
        self.stdin.close()
        self.stdout.close()
        self.connection.close()


class TreeP0(MeasuredProxy):
    def __init__(self,ref,out,address,broker):
        self.address=address
        self.broker=broker
        super().__init__("p0",ref,out,True)

    def launch(self):
        if self.epoch==0:
            deadline=perf_counter()+1.2
            home=self.root/"worker-1"
            while self.broker.poll() is None and perf_counter()<deadline:
                if not self.address.is_socket():
                    sleep(.025)
                    continue
                home.mkdir(exist_ok=True,parents=True)
                connection=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
                try:
                    connection.connect(str(self.address))
                except (FileNotFoundError,ConnectionRefusedError):
                    connection.close()
                    sleep(.025)
                    continue
                self.epoch=1
                (home/"launch.json").write_text(json.dumps(dict(time=perf_counter(),core="12",source="inherited"))+"\n")
                worker=ProxyConnection(connection)
                worker.stdin.write(json.dumps(self.resource)+"\n")
                worker.stdin.flush()
                return worker
            if home.is_dir() and not any(home.iterdir()):
                home.rmdir()
        return super().launch()

    @staticmethod
    def stop(worker):
        if isinstance(worker,ProxyConnection):
            worker.close()
        else:
            MeasuredProxy.stop(worker)


class TreeStream(MeasuredStream):
    def __init__(self,ref,out,root,broker):
        self.address=root/"proxy-p0"
        self.broker=broker
        super().__init__(ref,out,True)

    def lane(self,kind):
        if kind!="p0":
            return super().lane(kind)
        with self.lock:
            if kind not in self.lanes:
                self.lanes[kind]=TreeP0(self.ref,self.out,self.address,self.broker)
            return self.lanes[kind]


class TreeSelector(SharedLane):
    def close(self):
        self.stop()


class WarmTree(Adaptive):
    broker_entry=Path(__file__)

    def start(self,cores,env):
        super().start(cores,env)
        self.proxy=TreeStream(self.ref,self.context.parent,Path(self.addresses.name),self.broker)
        self.early=False

    def advance_before_release(self,ready):
        if ready and not self.early and (self.generation/"model_ready.json").is_file():
            self.early=True
            self.proxy.lane("p0")
            self.proxy.lane("alignn")
            self.trace.append(dict(action="early_proxy_pair",at=perf_counter()-self.started))

    def select_lane(self,env):
        with self.guard:
            if self.selector is not None and not getattr(self.selector,"closed",False) and self.selector.proc.poll() is None:
                return self.selector
            address=Path(self.addresses.name)/"selector"
            if self.device_done and address.is_socket():
                lane=TreeSelector("16",self.broker,address,lambda:Adaptive.select_lane(self,env))
                self.pulse("d4")
                if lane.connect():
                    self.selector=lane
                    self.trace.append(dict(action="selector",core=16,source="inherited",at=perf_counter()-self.started))
                    return lane
            return super().select_lane(env)

    def close(self):
        try:
            if self.proxy is not None:
                proxy,self.proxy=self.proxy,None
                proxy.close()
            if self.selector is not None:
                selector,self.selector=self.selector,None
                selector.close()
        finally:
            super().close()


def main():
    if sys.argv[1]=="broker":
        _,_,addresses,receipt,cores,worker,*fixed=sys.argv
        return broker(Path(addresses),Path(receipt),cores.split(","),Path(worker),fixed)
    generation=Path(sys.argv[4]).resolve()
    instance=None

    def factory(source,ref,out,mode):
        nonlocal instance
        instance=WarmTree(source,ref,out,mode,generation,"adaptive")
        return instance

    def dispatch(*args):
        instance.dispatch(*args)

    return pipeline(dispatch=dispatch,bootstrap_class=factory)


if __name__=="__main__":
    raise SystemExit(main())
