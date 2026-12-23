"""Controlled variants for static C2 tables and exact asynchronous native checking."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic,sleep

HERE=Path(__file__).resolve().parent
EXPERIMENTS=HERE.parents[1]
W8=EXPERIMENTS/"innovation2-wave8"
sys.path.insert(0,str(W8/"src"))
import grammar_snapshot
import split_device


def inline_native(repo,ref):
    code,_,upstream,_=grammar_snapshot.assets(repo,ref)
    sys.path[:0]=[str(code.parent),str(upstream)]
    spec=importlib.util.spec_from_file_location("_r3_inline_frozen_constraints",code)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    parser=mod.Grammar.__new__(mod.Grammar)
    parser.parser=mod.SLICES(relax_model="none")
    return parser.native


class LiveValidator(split_device.Validator):
    active=None
    def __init__(self,repo,ref,out):
        self.seq=0
        self.out=out
        self.log=(out/"validator.log").open("wb")
        env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OMP_NUM_THREADS="1",
                 OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1")
        self.proc=subprocess.Popen(["taskset","-c","14",sys.executable,"-Bu",str(HERE/"live_native.py"),
            str(repo),str(ref),str(out/"validator_ready.json")],env=env,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,text=True)
        LiveValidator.active=self


def cold_install(repo,ref,frozen,validate):
    # Import the tensor runtime while the validator derives the unmaterialized table.
    import torch
    v=LiveValidator.active
    live=v.out/"cold-c2-table.json"
    until=monotonic()+30.
    while not live.exists():
        if v.proc.poll() is not None:
            raise RuntimeError("Native interpreter failed while building the cold grammar table")
        if monotonic()>until:
            raise TimeoutError("Cold grammar table did not become available")
        sleep(.01)
    if json.loads(live.read_bytes())!=json.loads(frozen.read_bytes()):
        raise ValueError("Cold C2 table differs from the frozen materialization")
    grammar_snapshot.install(repo,ref,live,validate)


def option(name):
    i=sys.argv.index(name)
    value=int(sys.argv[i+1])
    del sys.argv[i:i+2]
    assert value in (0,1)
    return value


def main():
    table=option("--materialization")
    parallel=option("--parallel-validation")
    repo,ref=map(Path,sys.argv[1:3])
    if parallel:
        if not table:
            split_device.Validator=LiveValidator
            split_device.install=cold_install
        split_device.main()
        return
    sys.path.insert(0,str(EXPERIMENTS/"innovation2-wave5/src"))
    if table:
        import torch
        native=inline_native(repo,ref)
        grammar_snapshot.install(repo,ref,W8/"config/c2-snapshot.json",native)
    import device_graph
    device_graph.main()


if __name__=="__main__":
    main()
