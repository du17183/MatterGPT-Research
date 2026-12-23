"""Hash-pinned dependency slicing for the frozen SLICES native validation call."""
import ast
import builtins
from hashlib import sha256
import importlib
import json
from pathlib import Path
import symtable
import sys

EXPS=Path(__file__).resolve().parents[2]
HIST=EXPS/'innovation2-wave8/src'
sys.path.insert(0,str(HIST))
from grammar_snapshot import assets

DEPENDENCY_HASHES={
    'tobascco_net.py':'627f686e780a95dba00840ef01b93ffdde6b88e6c9ae5182031293e30c479c91',
    'config.py':'29e83222c7c78a5288025297d6b5d7f9416224998b670dc94d2e35a67ea87ec5',
}

IMPORTS={
    'Element': ('pymatgen.core.periodic_table','Element'),
    'nx': ('networkx',None),
    'tree': ('networkx.algorithms','tree'),
    'np': ('numpy',None),
    'Net': ('slices.tobascco_net','Net'),
    'PERIODIC_DATA': ('slices.config','PERIODIC_DATA'),
    'get_space_group_num_from_letter_enc': ('slices.utils_wyckoff','get_space_group_num_from_letter_enc'),
    'lru_cache': ('functools','lru_cache'),
}


def globals_required(tree):
    table=symtable.symtable(ast.unparse(tree),'<native dependency slice>','exec')

    def walk(node):
        names={r.get_name() for r in node.get_symbols() if r.is_global() and r.is_referenced()}
        for child in node.get_children():
            names.update(walk(child))
        return names

    return walk(table)-set(vars(builtins))


def sliced(repo,ref):
    grammar_file,_,source,stamps=assets(repo,ref)
    expected=json.loads((HIST.parent/'config/c2-snapshot.json').read_bytes())['stamps']
    if stamps!=expected:
        raise RuntimeError('Frozen native source hash changed')
    for name, digest in DEPENDENCY_HASHES.items():
        if sha256((source/'slices'/name).read_bytes()).hexdigest()!=digest:
            raise RuntimeError(f'Frozen native dependency changed: {name}')
    sys.path.insert(0,str(source))
    body=ast.parse((source/'slices/core.py').read_bytes())
    core,=[i for i in body.body if isinstance(i,ast.ClassDef) and i.name=='SLICES']
    methods={n.name:n for n in core.body if isinstance(n,ast.FunctionDef)}
    reachable={'check_SLICES'}
    pending=list(reachable)
    while pending:
        node=methods[pending.pop()]
        for item in ast.walk(node):
            if (isinstance(item,ast.Call) and isinstance(item.func,ast.Attribute)
                and isinstance(item.func.value,ast.Name) and item.func.value.id=='self'):
                name=item.func.attr
                if name not in methods:
                    raise RuntimeError(f'Unknown reachable SLICES method {name}')
                if name not in reachable:
                    reachable.add(name)
                    pending.append(name)
    grammar=ast.parse(grammar_file.read_bytes())
    group,=[i for i in grammar.body if isinstance(i,ast.ClassDef) and i.name=='Grammar']
    validator,=[i for i in group.body if isinstance(i,ast.FunctionDef) and i.name=='native']
    core.body=[node for node in methods.values() if node.name in reachable]
    group.body=[validator]
    holder=ast.Module(body=[core,group],type_ignores=[])
    globals_to_load=globals_required(holder)
    if globals_to_load-IMPORTS.keys():
        raise RuntimeError(f'Unexpected imported names: {globals_to_load-IMPORTS.keys()}')
    namespace={}
    for name in sorted(globals_to_load):
        owner,component=IMPORTS[name]
        src=importlib.import_module(owner)
        namespace[name]=getattr(src,component) if component else src
    location=str(source/'slices/core.py')
    exec(compile(ast.fix_missing_locations(holder),location,'exec'),namespace)
    checker=namespace['Grammar']()
    checker.parser=namespace['SLICES']()
    return checker,dict(stamps=stamps,additional_sources=DEPENDENCY_HASHES,methods=sorted(reachable),
                         globals=sorted(globals_to_load))


def main():
    from time import perf_counter
    import os
    _,repo,ref,ready=map(Path,sys.argv)
    control=os.fdopen(os.dup(1),'w',buffering=1)
    os.dup2(2,1)
    g,metadata=sliced(repo,ref)
    tmp=ready.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(pid=os.getpid(),ready=perf_counter(),**metadata))+'\n')
    tmp.replace(ready)
    for data in sys.stdin:
        request=json.loads(data)
        control.write(json.dumps(dict(id=request['id'],flags=[g.native(text) for text in request['texts']]))+'\n')
    control.close()


if __name__=='__main__':
    main()
