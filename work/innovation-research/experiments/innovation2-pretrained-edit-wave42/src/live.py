"""Insert isolated teacher work at the stable boundary of the frozen decoder."""
import ast
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
SPLIT=ROOT.parent/"innovation2-wave8/src/split_device.py"


def main(arm):
    assert arm in ("a3","a4")
    sys.path.insert(0,str(SPLIT.parent))
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    mainfn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
    body=next(n for n in mainfn.body if isinstance(n,ast.Try))
    env=next(i for i,n in enumerate(body.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="env")
    body.body[env+1:env+1]=ast.parse("from edit_engine import regenerate, finalize as finalize_edits").body
    finish=next(n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=="finalize")
    dest=next(i for i,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="dest")
    finish.body[dest:dest]=ast.parse("rows = finalize_edits(rows,stats,v,args.out,j,_arm)").body
    work=next(n for n in body.body if isinstance(n,ast.With) and "ThreadPoolExecutor" in ast.unparse(n.items[0].context_expr))
    loop=next(n for n in work.body if isinstance(n,ast.For))
    loop.body[1:1]=ast.parse("regenerate(device,rows,stats)").body
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),"exec"),
         dict(__file__=str(SPLIT),__name__="__main__",_arm=arm))


if __name__=="__main__":
    main(sys.argv.pop(1))
