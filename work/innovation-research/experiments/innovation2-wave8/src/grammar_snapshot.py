"""Materialize and validate the exact frozen C2 lookup tables."""
import ast
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType


def assets(repo,ref):
    archive=repo/"archive/project"
    upstream=ref/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src"
    code=archive/"p15_20261122/src/constraints.py"
    vocab=next((archive/"experiments").glob("P100_*/manifests/vocabulary.json"))
    stamps={str(k.name):sha256(k.read_bytes()).hexdigest() for k in (
        code,vocab,upstream/"slices/core.py",upstream/"slices/utils_wyckoff.py")}
    return code,vocab,upstream,stamps


def original(repo,ref):
    code,vocab,upstream,stamps=assets(repo,ref)
    sys.path[:0]=[str(code.parent),str(upstream)]
    from constraints import Grammar
    return Grammar(json.loads(vocab.read_bytes())),stamps


def build(repo,ref,out):
    g,stamps=original(repo,ref)
    data=dict(stamps=stamps,stoi=g.stoi,elements=sorted(g.elements),labels=sorted(g.labels),
              indices=g.indices,headers=sorted(g.headers),header_distance=g.header_distance,
              header_children={k:sorted(v) for k,v in g.header_children.items()})
    out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")


def install(repo,ref,snapshot,validate):
    code,_,_,stamps=assets(repo,ref)
    data=json.loads(snapshot.read_bytes())
    if data["stamps"]!=stamps:
        raise RuntimeError("The static C2 snapshot no longer matches the native decoder and vocabulary")
    module=ModuleType("constraints")
    module.__file__=str(code)
    original_tree=ast.parse(code.read_bytes(),filename=str(code))
    selected=[n for n in original_tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and
              getattr(n,"name",None) in ("State","normalized")]
    if len(selected)!=2:
        raise RuntimeError("Frozen C2 state boundary changed")
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(code),"exec"),module.__dict__)

    class Grammar:
        def __init__(self,stoi):
            if stoi!=data["stoi"]:
                raise ValueError("Frozen and materialized vocabularies differ")
            self.stoi=stoi
            self.itos={i:w for w,i in stoi.items()}
            self.elements=set(data["elements"])
            self.labels=set(data["labels"])
            self.indices=data["indices"]
            self.headers=set(data["headers"])
            self.header_distance=data["header_distance"]
            self.header_children=defaultdict(set,{k:set(v) for k,v in data["header_children"].items()})

        def native(self,text):
            return validate(text)

    if "constraints" in sys.modules:
        raise RuntimeError("C2 must be installed before the frozen GPU generator imports its state")
    module.Grammar=Grammar
    sys.modules[module.__name__]=module


if __name__=="__main__":
    _,repo,ref,out=map(Path,sys.argv)
    build(repo,ref,out)
