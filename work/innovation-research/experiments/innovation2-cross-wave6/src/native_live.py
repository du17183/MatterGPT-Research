"""Change the producer's native worker entry point without changing validation functions."""
import ast
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SPLIT=EXPS/'innovation2-wave8/src/split_device.py'
sys.path[:0]=[str(SPLIT.parent),str(EXPS/'innovation2-cross-wave5/src')]
from loader_live import exact_loader


def main():
    use_loader='--exact-load' in sys.argv
    if use_loader:
        sys.argv.remove('--exact-load')
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    worker,=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Validator']
    init,=[n for n in worker.body if isinstance(n,ast.FunctionDef) and n.name=='__init__']
    native,=[n for n in init.body if isinstance(n,ast.Assign)
             and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='native']
    native.value=ast.Name('_sliced_native',ast.Load())
    if use_loader:
        fn,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
        body,=[n for n in fn.body if isinstance(n,ast.Try)]
        point,=[i for i,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
        body.body[point+1:point+1]=ast.parse('model_env = _load(model_env)').body
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__file__=str(SPLIT),__name__='__main__',_sliced_native=ROOT/'src/slice_native.py',
              _load=exact_loader))


if __name__=='__main__':
    main()
