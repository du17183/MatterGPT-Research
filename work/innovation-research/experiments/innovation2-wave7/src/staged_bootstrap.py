"""Overlap CPU stage initialization with the measured generator startup."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import RLock, Timer
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave2/src"))
from pipeline_adapter import Adapter, WarmLauncher
import proxy_stream
from proxy_stream import ProxyLane, Stream, invoke


class ScheduledProxy(ProxyLane):
    def __init__(self,kind,reference,out,early):
        self.early=early
        super().__init__(kind,reference,out)

    def launch(self):
        self.epoch+=1
        home=self.root/f"worker-{self.epoch}"
        home.mkdir(parents=True)
        stage=Path(proxy_stream.__file__).with_name("resident_proxy.py")
        env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
        core="12" if self.kind=="p0" else "14"
        (home/"launch.json").write_text(json.dumps(dict(time=perf_counter(),core=core))+"\n")
        p=subprocess.Popen(["taskset","-c",core,str(self.python),"-Bu",str(stage),self.kind,str(self.script),
            str(home),str(home/"worker.log")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env=env,start_new_session=True)
        p.stdin.write(json.dumps(self.resource)+"\n")
        p.stdin.flush()
        return p

    def serve(self):
        p=None
        try:
            if self.early:
                p=self.launch()
            while (item:=self.jobs.get()) is not None:
                folder,row,reply=item
                start=perf_counter()
                try:
                    if p is None:
                        p=self.launch()
                    value=invoke(p,dict(id=f'{folder.name}:{row["row_id"]}',geometry=row["geometry"]),120)
                    reply.set_result((value,start,perf_counter()))
                except (ValueError,RuntimeError,OSError) as exc:
                    self.stop(p)
                    p=None
                    reply.set_exception(exc)
        finally:
            self.stop(p)


class ScheduledStream(Stream):
    def __init__(self,ref,out,early):
        self.early=early
        super().__init__(ref,out,True)

    def lane(self,kind):
        with self.lock:
            if kind not in self.lanes:
                self.lanes[kind]=ScheduledProxy(kind,self.ref,self.out,self.early)
            return self.lanes[kind]


class Bootstrap(Adapter):
    def __init__(self,source,ref,out,mode):
        super().__init__(source,ref,out,"stream-d4-warm")
        self.ref=ref
        self.source=source
        self.mode=mode
        self.proxy=ScheduledStream(ref,out,mode!="lazy")
        self.guard=RLock()
        self.plans=[]
        self.errors=[]
        self.pulses=[]
        self.primer=Path(__file__).with_name("prime_worker.py")
        self.native_selector=self.child_script.with_name("resident_selector.py")
        self.first_pool_seen=False

    def when(self,delay,name,action):
        def launch():
            try:
                action()
            except (OSError,ValueError,RuntimeError) as exc:
                with self.guard:
                    self.errors.append((name,type(exc).__name__,str(exc)))
        t=Timer(delay,launch)
        self.plans.append(t)
        t.start()

    def pulse(self,kind):
        self.pulses.append(dict(stage=kind,at=perf_counter()))

    def start(self,cores,env):
        if self.mode=="lazy":
            return
        if self.mode=="fenced":
            self.worker_env=env
            return
        if self.mode=="proxy-eager":
            self.prepare_proxies(env)
            return
        slack=(0.,0.,0.) if self.mode=="eager" else (0.,2.,4.5)
        for i in cores:
            self.when(slack[0],f"p96-{i}",lambda c=str(i):self.lane(c,env))
        for kind in ("p0","alignn"):
            self.when(slack[1],kind,lambda k=kind:self.proxy.lane(k))
        self.when(slack[2],"selector",lambda:self.select_lane(env))

    def prepare_proxies(self,env):
        self.when(0.,"p0",lambda:self.proxy.lane("p0"))
        self.when(.5,"alignn",lambda:self.proxy.lane("alignn"))
        self.when(2.,"selector",lambda:self.select_lane(env))

    def lane(self,core,env):
        with self.guard:
            old=self.workers.get(core)
            if old is not None and old.proc.poll() is None:
                return old
            if old is not None and not old.proc.stdin.closed:
                old.close()
            self.context.mkdir(exist_ok=True,parents=True)
            if self.mode in ("lazy","fenced","proxy-eager"):
                entry,fixed=self.child_script,self.fixed
            else:
                home=self.context/(f"bootstrap-{core}-{len(self.pulses)}")
                entry,fixed=self.primer,["p96",str(home),*self.fixed]
            worker=WarmLauncher(core,entry,self.context,env,fixed)
            self.workers[core]=worker
            self.pulse(f"p96-{core}")
            return worker

    def select_lane(self,env):
        with self.guard:
            if self.selector is not None and self.selector.proc.poll() is None:
                return self.selector
            home=self.context.parent/"selector_resident"
            home.mkdir(exist_ok=True)
            selector=str(self.source/"source/select_d4.py")
            if self.mode=="lazy":
                entry,args=self.native_selector,[selector]
            else:
                entry=self.primer
                prime=home/f"bootstrap-{len(self.pulses)}"
                role="selector-full" if self.mode in ("fenced","proxy-eager") else "selector"
                args=[role,str(prime),selector,
                      str(self.ref/".rebuild_local/local-candidate-pool.py"),
                      str(self.ref/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2")]
            self.selector=WarmLauncher("10",entry,home,env,args)
            self.pulse("d4")
            return self.selector

    def selector_command(self,frozen,args,idx,log,timeout,env):
        t=perf_counter()
        worker=self.select_lane(env)
        outcome=worker.run(args[idx+1:],log,timeout,t)
        if outcome["returncode"]:
            with self.guard:
                worker.stop()
                self.selector=None
        return outcome

    def wrap(self,frozen):
        base=super().wrap(frozen)
        def command(args,log,timeout,cpu_env=None):
            if len(args)<4 or Path(args[3]).name!="run_p96.sh":
                return base(args,log,timeout,cpu_env)
            env=cpu_env if cpu_env is not None else frozen.__defaults__[0]
            started=perf_counter()
            core=args[2]
            worker=self.lane(core,env)
            result=worker.run(args[4:],log,timeout,started)
            if result["returncode"]:
                with self.guard:
                    worker.stop()
                    self.workers.pop(core,None)
            return result
        return command

    def wrap_endpoint(self,frozen):
        rebuild=super().wrap_endpoint(frozen)
        if self.mode!="fenced":
            return rebuild

        def fenced(meta,folder,index,enqueue,slot):
            with self.guard:
                if not self.first_pool_seen:
                    self.first_pool_seen=True
                    self.pulse("first-pool")
                    self.prepare_proxies(self.worker_env)
            return rebuild(meta,folder,index,enqueue,slot)
        return fenced

    def close(self):
        for t in self.plans:
            t.cancel()
            t.join()
        try:
            super().close()
        finally:
            if self.context.parent.is_dir():
                (self.context.parent/"startup_schedule.json").write_text(json.dumps(dict(mode=self.mode,
                     starts=self.pulses,errors=self.errors),indent=2)+"\n")


def main(dispatch=None, bootstrap_class=Bootstrap):
    source,reference=map(lambda p:Path(p).resolve(),sys.argv[1:3])
    mode,generation,output=sys.argv[3:6]
    if mode not in ("lazy","eager","staged","fenced","proxy-eager"): raise ValueError(mode)
    path=source/"source/pipeline.py"
    sys.argv=[str(path),generation,output,*sys.argv[6:]]
    adapter=bootstrap_class(source,reference,Path(output).resolve(),mode)
    tree=ast.parse(path.read_bytes(),filename=str(path))
    for name,wrapper in (("cmdline","wrap"),("rebuild_one","wrap_endpoint")):
        indices=[i for i,n in enumerate(tree.body) if isinstance(n,ast.FunctionDef) and n.name==name]
        assert len(indices)==1
        tree.body.insert(indices[0]+1,ast.parse(f"{name}=_adapter.{wrapper}({name})").body[0])
    i,=[i for i,n in enumerate(tree.body) if isinstance(n,ast.Assign) and
        [ast.unparse(k) for k in n.targets]==["started"]]
    tree.body.insert(i+1,ast.parse("_adapter.start(cores[:a.workers],env)").body[0])
    ns={"__file__":str(path),"__name__":"__main__","_adapter":adapter}
    if dispatch is not None:
        with_block,=[n for n in tree.body if isinstance(n,ast.With) and any(
            isinstance(x,ast.While) for x in n.body)]
        loop,=[n for n in with_block.body if isinstance(n,ast.While)]
        index,=[i for i,n in enumerate(loop.body) if isinstance(n,ast.For) and ast.unparse(n.target)=="slot"]
        loop.body[index]=ast.parse("_dispatch(a.workers,all_pools,running,submit,rebuild_one)").body[0]
        ns["_dispatch"]=dispatch
    try:
        exec(compile(ast.fix_missing_locations(tree),str(path),"exec"),ns)
    finally:
        adapter.close()


if __name__=="__main__":
    main()
