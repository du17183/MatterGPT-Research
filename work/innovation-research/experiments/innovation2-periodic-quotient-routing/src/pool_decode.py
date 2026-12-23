"""Retain the split decoder, optionally couple draws, and route three of six."""
import ast
from pathlib import Path
import sys

from pool_selection import publish

ORIG=Path(__file__).resolve().parents[2]/"innovation2-wave8/src/split_device.py"
sys.path.insert(0,str(ORIG.parent))
mode=sys.argv.pop(1)
assert mode in ("matched6","reserve6","proposed")
tree=ast.parse(ORIG.read_bytes(),filename=str(ORIG))
main,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main"]
body,=[n for n in main.body if isinstance(n,ast.Try)]
if mode=="proposed":
    graph,=[i for i,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=="device_graph"]
    body.body[graph+1:graph+1]=ast.parse("from coupling import couple\nDeviceLoop = couple(DeviceLoop)").body
finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=="finalize"]
dest,=[i for i,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="dest"]
finish.body[dest:dest]=ast.parse("rows = _publish(rows, stats, args.out, j, _mode)").body
exec(compile(ast.fix_missing_locations(tree),str(ORIG),"exec"),
     {"__file__":str(ORIG),"__name__":"__main__","_publish":publish,"_mode":mode})
