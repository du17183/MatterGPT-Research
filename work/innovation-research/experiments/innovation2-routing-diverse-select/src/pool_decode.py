"""Run the frozen split decoder with independently switchable proposal factors."""
import ast
import json
from pathlib import Path
import sys

from pool_selection import publish

DIR=Path(__file__).resolve().parent
ORIG=DIR.parents[1]/"innovation2-wave8/src/split_device.py"
sys.path.insert(0,str(ORIG.parent))
mode=sys.argv.pop(1)
assert mode in ("s1n3","s0n6g0","s1n6g0","s0n6g1","s1n6g1","native6","latency","diversity")
coefficients=None
if mode=="latency":
    coefficients=json.loads((DIR.parent/"config/cost-model.json").read_bytes())["coefficients"]
tree=ast.parse(ORIG.read_bytes(),filename=str(ORIG))
main,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main"]
body,=[n for n in main.body if isinstance(n,ast.Try)]
if mode.startswith("s1") or mode in ("latency","diversity"):
    graph,=[i for i,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=="device_graph"]
    body.body[graph+1:graph+1]=ast.parse("from coupling import couple\nDeviceLoop = couple(DeviceLoop)").body
finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=="finalize"]
dest,=[i for i,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="dest"]
finish.body[dest:dest]=ast.parse("rows = _publish(rows, stats, args.out, j, _mode, _coefficients)").body
exec(compile(ast.fix_missing_locations(tree),str(ORIG),"exec"),
     {"__file__":str(ORIG),"__name__":"__main__","_publish":publish,"_mode":mode,"_coefficients":coefficients})
