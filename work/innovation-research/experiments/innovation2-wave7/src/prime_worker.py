"""Initialize existing CPU stages before their first real request."""
import ast
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave2/src"))
from resident_worker import GeometryContext, adapted_worker, request_log


def prelude(path, boundary, nested_selector_imports=False):
    tree=ast.parse(path.read_bytes(),filename=str(path))
    hits=[i for i,node in enumerate(tree.body) if isinstance(node,ast.Assign)
          and any(ast.unparse(name)==boundary for name in node.targets)]
    if len(hits)!=1:
        raise ValueError(f"Frozen boundary {boundary} changed")
    tree.body=tree.body[:hits[0]]
    if boundary=="decoder":
        for node in tree.body:
            if isinstance(node,ast.Assign) and any(ast.unparse(t)=="backend.geometry" for t in node.targets):
                node.value=ast.copy_location(ast.parse("_get_geometry(CpuGeometry,out,backend.config)",mode="eval").body,node.value)
    if nested_selector_imports:
        tree.body.extend(ast.parse("from pymatgen.core import Structure\n"
                                   "from geometry38 import profile, metric\n"
                                   "from reference65 import matcher, pair").body)
    return compile(ast.fix_missing_locations(tree),str(path),"exec")


def prime_geometry(home,worker,fixed,graph):
    fake=home/"startup.json"
    fake.write_text('[{"status":"EOS","native_parse":true}]\n')
    code=prelude(worker,"decoder")
    sys.argv=[str(worker),*fixed,str(fake),str(home/"prelude"),"b3","0"]
    exec(code,{"__file__":str(worker),"__name__":"__main__","_get_geometry":graph.get})


def run():
    role, home, worker, *fixed=sys.argv[1:]
    home,worker=Path(home),Path(worker)
    home.mkdir(parents=True,exist_ok=False)
    graph=GeometryContext()
    original_path=sys.path.copy()
    original_cwd=Path.cwd()
    started=perf_counter()
    try:
        with request_log(home/"startup.log"):
            if role=="p96":
                prime_geometry(home,worker,fixed,graph)
            else:
                code=prelude(worker,"metrics111.D",nested_selector_imports=role=="selector-full")
                sys.argv=[str(worker),*fixed,str(home/"prelude"),"--select","3"]
                exec(code,{"__file__":str(worker),"__name__":"__main__"})
        (home/"warm.json").write_text(json.dumps(dict(role=role,start=started,end=perf_counter(),
                    peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))+"\n")
    finally:
        sys.path[:]=original_path
        os.chdir(original_cwd)
    body=adapted_worker(worker) if role=="p96" else compile(worker.read_bytes(),str(worker),"exec")
    for line in sys.stdin:
        cmd=json.loads(line)
        receipt=dict(id=cmd["id"],pid=os.getpid(),returncode=0)
        try:
            with request_log(Path(cmd["log"])):
                sys.argv=[str(worker),*(fixed if role=="p96" else []),*cmd["args"]]
                try:
                    exec(body,{"__file__":str(worker),"__name__":"__main__","_get_geometry":graph.get})
                except SystemExit as exc:
                    if exc.code not in (None,0): raise
        except (Exception,SystemExit) as exc:
            receipt.update(returncode=1,error=repr(exc),traceback=traceback.format_exc())
        finally:
            graph.restore()
            sys.path[:]=original_path
            os.chdir(original_cwd)
        receipt["peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(json.dumps(receipt),flush=True)
        if receipt["returncode"]:return 1
    return 0


if __name__=="__main__":
    raise SystemExit(run())
