"""Run frozen GPU_RECON online flow with a swappable P96 launch boundary."""
import ast
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
from time import perf_counter


class WarmLauncher:
    def __init__(self, core, entry, context_dir, env, fixed):
        self.log=context_dir/(f"lane-{core}.log")
        self.requests=0
        with self.log.open("ab") as fp:
            self.proc=subprocess.Popen(
                ["taskset","-c",core,sys.executable,"-Bu",str(entry),*fixed],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=fp,env=env,
                start_new_session=True,text=True)

    def run(self, args, log, timeout, started):
        p=self.proc
        self.requests+=1
        result=dict(start=started,worker_sequence=self.requests,worker_pid=p.pid,log=str(log))
        command=json.dumps(dict(id=self.requests,args=[str(x) for x in args],log=str(log)))+"\n"
        try:
            p.stdin.write(command)
            p.stdin.flush()
            if not select.select([p.stdout],[],[],timeout)[0]:
                self.stop()
                return dict(**result,end=perf_counter(),returncode=124,worker_error="EXTERNAL_TIMEOUT")
            answer=json.loads(p.stdout.readline())
            if answer["id"]!=self.requests or answer["pid"]!=p.pid:
                raise RuntimeError("Resident P96 receipt identity mismatch")
            if answer.get("traceback"):
                with log.open("a") as f:
                    f.write(answer["traceback"])
            return dict(**result,end=perf_counter(),returncode=answer["returncode"],
                        worker_max_rss_kib=answer["peak_rss_kib"],worker_error=answer.get("error"))
        except (OSError,ValueError,RuntimeError) as ex:
            self.stop()
            return dict(**result,end=perf_counter(),returncode=1,worker_error=str(ex))

    def stop(self):
        if self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid,signal.SIGTERM)
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid,signal.SIGKILL)
                self.proc.wait(timeout=3)
            except ProcessLookupError:
                pass
        self.proc.stdin.close()
        self.proc.stdout.close()

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.stop()
        finally:
            self.proc.stdout.close()


class Adapter:
    def __init__(self, gpu_recon, reference, out, mode):
        self.context=out/"resident_workers"
        self.child_script=Path(__file__).with_name("resident_worker.py")
        force=next(reference.glob("recovery_assets/restored/experiments/P407_*/runtime/nequip"))
        upstream=reference/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
        self.fixed=list(map(str,[gpu_recon/"source/p96_worker.py",gpu_recon.parents[1],upstream,gpu_recon,
                                 next(force.glob("NequIP-OAM-S-*.pth")),next(force.glob("NequIP-OAM-L-*.pth"))]))
        self.workers={}
        self.selector=None
        self.selector_mode=mode
        self.proxy=None
        if mode in ("proxy-pool","proxy-stream","stream-d4-cold","stream-d4-warm","pool-d4-warm"):
            from proxy_stream import Stream
            self.proxy=Stream(reference,out,mode not in ("proxy-pool","pool-d4-warm"))

    def selector_command(self, frozen, args, idx, log, timeout, env):
        core="10"
        if self.selector_mode=="stream-d4-cold":
            return frozen(("taskset","-c",core,*args),log,timeout,env)
        started=perf_counter()
        if self.selector is None:
            home=self.context.parent/"selector_resident"
            home.mkdir(exist_ok=True)
            worker=Path(__file__).with_name("resident_selector.py")
            self.selector=WarmLauncher(core,worker,home,env,[str(args[idx])])
        result=self.selector.run(args[idx+1:],log,timeout,started)
        if result["returncode"]:
            self.selector.stop()
            self.selector=None
        return result

    def wrap(self, frozen):
        def command(args,log,timeout,cpu_env=None):
            env=cpu_env if cpu_env is not None else frozen.__defaults__[0]
            if self.proxy:
                for i,word in enumerate(args[:-2]):
                    if Path(word).name=="local-candidate-pool.py" and args[i+1] in ("p0","alignn"):
                        return self.proxy.lane(args[i+1]).finish(Path(args[i+2]),log,timeout)
                    if "-d4-" in self.selector_mode and Path(word).name=="select_d4.py":
                        return self.selector_command(frozen,args,i,log,timeout,env)
            if len(args)<4 or Path(args[3]).name!="run_p96.sh":
                return frozen(args,log,timeout,env)
            start=perf_counter()
            core=args[2]
            self.context.mkdir(exist_ok=True)
            worker=self.workers.get(core)
            if worker is None or worker.proc.poll() is not None:
                if worker is not None:
                    worker.close()
                worker=WarmLauncher(core,self.child_script,self.context,env,self.fixed)
                self.workers[core]=worker
            r=worker.run(args[4:],log,timeout,start)
            if r["returncode"]:
                worker.stop()
                del self.workers[core]
            return r
        return command

    def wrap_endpoint(self, original):
        def rebuild(meta,d,idx,enqueue,slot):
            row=original(meta,d,idx,enqueue,slot)
            if self.proxy:
                self.proxy.publish(d,row)
            return row
        return rebuild

    def close(self):
        try:
            for worker in self.workers.values():
                worker.close()
        finally:
            try:
                if self.proxy:
                    self.proxy.close()
            finally:
                if self.selector:
                    self.selector.close()


def load_pipeline(path, warm):
    tree=ast.parse(path.read_bytes(),filename=str(path))
    if warm:
        for name,wrapper in (("cmdline","wrap"),("rebuild_one","wrap_endpoint")):
            matches=[i for i,stmt in enumerate(tree.body) if isinstance(stmt,ast.FunctionDef) and stmt.name==name]
            if len(matches)!=1:
                raise RuntimeError(f"The frozen {name} entry changed")
            tree.body.insert(matches[0]+1,ast.parse(f"{name}=_adapter.{wrapper}({name})").body[0])
    return compile(ast.fix_missing_locations(tree),str(path),"exec")


def main():
    if len(sys.argv)<6:
        raise SystemExit("Usage: pipeline_adapter.py GPU_RECON REFERENCE MODE GENERATION OUT [pipeline options]")
    source,reference=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    _,mode,generation,output=sys.argv[2:6]
    if mode not in ("cold","warm","proxy-pool","proxy-stream","stream-d4-cold","stream-d4-warm","pool-d4-warm"):
        raise ValueError(mode)
    path=source/"source/pipeline.py"
    sys.argv=[str(path),generation,output,*sys.argv[6:]]
    adapter=Adapter(source,reference,Path(output).resolve(),mode) if mode!="cold" else None
    try:
        exec(load_pipeline(path,adapter is not None),{"__file__":str(path),"__name__":"__main__","_adapter":adapter})
    finally:
        if adapter:
            adapter.close()


if __name__=="__main__":
    main()
