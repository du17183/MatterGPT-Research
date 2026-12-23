"""Keep six target rows in one CUDA batch while varying three atom declaration prompts."""
import ast
from pathlib import Path
import sys

from orbit_kernel import choose_permutations, normalize_opening, site_block, transport
from pool_selection import publish

EXPS = Path(__file__).resolve().parents[2]
SPLIT = EXPS/'innovation2-wave8/src/split_device.py'
DEVICE = EXPS/'innovation2-wave5/src/device_graph.py'

def matrix(decoder, ids):
    words=[decoder.g.itos[i] for i in ids]
    head=words[1:-1]
    label,species=site_block(head,decoder.g)
    identity=tuple(range(len(species)))
    options=choose_permutations(species)
    orders=[identity]*3+[options[j] if j<len(options) else identity for j in range(3)]
    lanes=[[ids[0],*[decoder.g.stoi[t] for t in label],
            *[decoder.g.stoi[species[i]] for i in order],ids[-1]] for order in orders]
    assert len(lanes)==len(orders)==6 and all(len(lane)==len(ids) for lane in lanes)
    return lanes,orders


def remap(row, decoder, order):
    if order==tuple(range(len(order))):
        return row
    row['permuted_prompt_slices']=row['slices']
    row['site_order']=order
    if row['status']=='EOS':
        words = transport(row['slices'].split(),decoder.g,order,unpermute=True)
        restored=normalize_opening(words,decoder.g)
        state=decoder.Prefix(decoder.g)
        forced_end=next(i for i,w in enumerate(restored) if w.isdecimal())+1
        for pos, word in enumerate(restored,1):
            if pos>forced_end:
                assert decoder.g.stoi[word] in decoder.mask.allowed_ids(state,416-pos)
            state.append(word)
        assert decoder.g.stoi['<'] in decoder.mask.allowed_ids(state,415-len(restored))
        row['slices']=' '.join(restored)
    return row


def edit_device():
    tree=ast.parse(DEVICE.read_bytes(),filename=str(DEVICE))
    cls,=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='DeviceLoop']
    method,=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='run']
    magic=method.body[0]
    assert isinstance(magic,ast.Assign) and isinstance(magic.value,ast.Call) and magic.value.func.attr=='setup'
    method.body[1:1]=ast.parse('prompts, site_orders = _matrix(self.d, prompt)').body
    tokens,=[i for i,n in enumerate(method.body) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
             and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='copy_'
             and isinstance(n.value.func.value,ast.Subscript)
             and n.value.func.value.value.attr=='tokens']
    method.body[tokens:tokens+1]=ast.parse(
        "prompt_matrix = torch.tensor(prompts, dtype=torch.long, device='cuda').T.contiguous()\n"
        "self.tokens[:len(prompt)].copy_(prompt_matrix)").body
    step,=[n for n in method.body if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple)
           and [t.id for t in n.target.elts]==['i','tok']]
    step.body=ast.parse('z = self.kv.step(i, prompt_matrix[i, :, None])').body
    for n in ast.walk(method):
        if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and ast.unparse(n.value.func)=='rows.append':
            original,=n.value.args
            n.value.args=[ast.Call(ast.Name('_remap',ast.Load()),
                                   [original,ast.parse('self.d',mode='eval').body,
                                    ast.parse('site_orders[i]',mode='eval').body],[])]
    scope=dict(__file__=str(DEVICE), __name__='orbit_device', _matrix=matrix,_remap=remap)
    exec(compile(ast.fix_missing_locations(tree),str(DEVICE),'exec'),scope)
    return scope


def main():
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    point,=[i for i,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[point+1:point+1]=ast.parse("DeviceLoop = _device()['DeviceLoop']").body
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    location,=[i for i,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[location:location]=ast.parse(
        "rows = _publish(rows, stats, args.out, j, 's0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__file__=str(SPLIT), __name__='__main__', _publish=publish, _device=edit_device))


if __name__=='__main__':
    main()
