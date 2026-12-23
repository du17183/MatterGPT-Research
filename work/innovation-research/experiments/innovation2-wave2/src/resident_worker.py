"""Run the frozen P96 CLI with the historical single lane geometry residency."""
import ast
from contextlib import contextmanager
import json
import os
from pathlib import Path
import resource
import sys
import traceback

GEOMETRY_METHODS=("relax","relax_large_cell1","relax_large_cell2")


class GeometryContext:
    def __init__(self):
        self.geometry=None
        self.methods={}

    def get(self, factory, out, config):
        if self.geometry is None:
            self.geometry=factory(out,config)
            decoder=self.geometry.original.DECODER
            self.methods={name:getattr(decoder,name) for name in GEOMETRY_METHODS}
        return self.geometry

    def restore(self):
        if self.geometry is not None:
            for name,fn in self.methods.items():
                setattr(self.geometry.original.DECODER,name,fn)


def adapted_worker(path):
    tree=ast.parse(path.read_bytes(),filename=str(path))
    matches=[]
    for node in tree.body:
        if not isinstance(node,ast.Assign) or len(node.targets)!=1:
            continue
        if ast.unparse(node.targets[0])=="backend.geometry" and ast.unparse(node.value)=="CpuGeometry(out, backend.config)":
            matches.append(node)
    if len(matches)!=1:
        raise RuntimeError("The frozen P96 geometry handoff changed")
    node=matches[0]
    node.value=ast.copy_location(ast.parse("_get_geometry(CpuGeometry, out, backend.config)",mode="eval").body,node.value)
    return compile(ast.fix_missing_locations(tree),str(path),"exec")


@contextmanager
def request_log(path):
    sys.stdout.flush()
    sys.stderr.flush()
    saved=(os.dup(1),os.dup(2))
    with path.open("wb") as stream:
        try:
            os.dup2(stream.fileno(),1)
            os.dup2(stream.fileno(),2)
            yield
        finally:
            sys.stdout.flush()
            sys.stderr.flush()
            for position,fd in enumerate(saved,1):
                os.dup2(fd,position)
                os.close(fd)


def serve(worker, fixed):
    code=adapted_worker(worker)
    context=GeometryContext()
    original_cwd=Path.cwd()
    original_path=sys.path.copy()
    for command in sys.stdin:
        task=json.loads(command)
        result={"id":task["id"],"returncode":0,"pid":os.getpid()}
        try:
            with request_log(Path(task["log"])):
                sys.argv=[str(worker),*fixed,*task["args"]]
                namespace={"__file__":str(worker),"__name__":"__main__","_get_geometry":context.get}
                try:
                    exec(code,namespace)
                except SystemExit as ex:
                    if ex.code not in (None,0):
                        raise
        except (Exception,SystemExit) as ex:
            result.update(returncode=1,error=repr(ex),traceback=traceback.format_exc())
        finally:
            context.restore()
            sys.path[:]=original_path
            os.chdir(original_cwd)
        result["peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(json.dumps(result),flush=True)
        if result["returncode"]:
            return 1
    return 0


if __name__=="__main__":
    raise SystemExit(serve(Path(sys.argv[1]),sys.argv[2:]))
