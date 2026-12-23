"""Substitute exact checkpoint hydration inside the existing cold producer."""
import ast
from inspect import getsource
from pathlib import Path
import sys
from unittest.mock import patch

EXPS=Path(__file__).resolve().parents[2]
SPLIT=EXPS/'innovation2-wave8/src/split_device.py'


def exact_loader(legacy):
    source=getsource(legacy)
    tree=ast.parse(source)
    function,=tree.body
    ctor,=[i for i,n in enumerate(function.body) if isinstance(n,ast.Assign)
           and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='model']
    assign=function.body[ctor]
    function.body[ctor:ctor+1]=ast.parse(
        "with _patch.object(torch.nn.Linear, 'reset_parameters', _defer), "
        "_patch.object(torch.nn.Embedding, 'reset_parameters', _defer), "
        "_patch.object(mod.MatterGPT, '_init_weights', _defer):\n"
        "    " + ast.unparse(assign)).body
    load,=[n for n in function.body if isinstance(n,ast.Assign)
           and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='checkpoint']
    load.value.keywords.append(ast.keyword(arg='mmap',value=ast.Constant(True)))
    restore,=[n for n in function.body if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
              and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='load_state_dict']
    restore.value.keywords.append(ast.keyword(arg='assign',value=ast.Constant(True)))
    namespace=dict(legacy.__globals__)
    namespace.update(_patch=patch,_defer=lambda *_:None)
    exec(compile(ast.fix_missing_locations(tree),legacy.__code__.co_filename,'exec'),namespace)
    return namespace[legacy.__name__]


def main():
    sys.path.insert(0,str(SPLIT.parent))
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    fn,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in fn.body if isinstance(n,ast.Try)]
    point,=[i for i,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[point+1:point+1]=ast.parse('model_env = _load(model_env)').body
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__file__=str(SPLIT),__name__='__main__',_load=exact_loader))


if __name__=='__main__':
    main()
