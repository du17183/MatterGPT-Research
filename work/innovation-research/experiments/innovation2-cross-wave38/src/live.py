"""Apply a graph-derived residual direction inside frozen Transformer inference."""
import ast
from inspect import getsource,unwrap
from pathlib import Path
import sys
from textwrap import dedent

import torch

from steering import LAYER,POINTS,SCALE,vectors

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SPLIT=EXPS/'innovation2-wave8/src/split_device.py'
sys.path.insert(0,str(EXPS/'innovation2-routing-ablation/src'))
from pool_selection import publish


def compile_method(method,tree,extra):
    scope=dict(method.__globals__,**extra)
    exec(compile(ast.fix_missing_locations(tree),method.__code__.co_filename,'exec'),scope)
    return scope[method.__name__]


def run_instrument(method):
    method=unwrap(method)
    tree=ast.parse(dedent(getsource(method)))
    loop,=[n for n in tree.body[0].body if isinstance(n,ast.While)]
    hook=ast.parse("if position-len(prompt) in _points:\n    self.update_direction(position,x.n)")
    loop.body[0:0]=hook.body
    return compile_method(method,tree,{'_points':(*POINTS,POINTS[-1]+24)})


def block_instrument(method):
    tree=ast.parse(dedent(getsource(method)))
    loop,=[n for n in tree.body[0].body if isinstance(n,ast.For)]
    loop.target=ast.parse("layer_number,(weights,cache)",mode='eval').body
    for node in ast.walk(loop.target):
        if isinstance(node,(ast.Tuple,ast.Name)):
            node.ctx=ast.Store()
    loop.iter=ast.Call(func=ast.Name(id='enumerate',ctx=ast.Load()),args=[loop.iter],keywords=[])
    loop.body.extend(ast.parse(
        'if layer_number==_layer:\n'
        '    x=x + _scale*torch.linalg.vector_norm(x,dim=-1,keepdim=True)*self.direction[None]'
    ).body)
    return compile_method(method,tree,{'_layer':LAYER,'_scale':SCALE})


def adapter(base):
    run=run_instrument(base.run)

    class ResidualDecoder(base):
        transformer=block_instrument(base.transformer)

        def __init__(self,decoder,batch):
            super().__init__(decoder,batch)
            self.direction=self.model.tok_emb.weight.new_zeros((batch,self.model.tok_emb.embedding_dim))

        @torch.inference_mode()
        def run(self,target,seed,mode):
            self.direction.zero_()
            self.epochs=[]
            stats,rows=run(self,target,seed,mode)
            stats['residual_epochs']=self.epochs
            return stats,rows

        def update_direction(self,pos,n):
            offsets={e['position'] for e in self.epochs}
            assert pos not in offsets
            active=[i for i,a in enumerate(self.alive.tolist()) if a]
            words=self.tokens[1:pos].T.tolist()
            prefixes={i:[self.d.g.itos[j] for j in words[i]] for i in active}
            cut=next(j for j,w in enumerate([self.d.g.itos[t] for t in words[0]]) if w.isdecimal())
            offset=pos-cut-2
            if offset not in POINTS:
                self.direction.zero_()
                return
            steer,lanes=vectors(prefixes,cut,n,self.d.v,self.model.tok_emb.weight,self.size)
            self.direction.copy_(steer)
            if lanes:
                self.epochs.append(dict(position=pos,offset=offset,lanes=lanes))

    return ResidualDecoder


def main():
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    i,=[j for j,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[i+1:i+1]=ast.parse('DeviceLoop = _adapter(DeviceLoop)').body
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    i,=[j for j,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[i:i]=ast.parse("rows = _publish(rows,stats,args.out,j,'s0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    scope=dict(__file__=str(SPLIT),__name__='__main__',_publish=publish,_adapter=adapter)
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),scope)


if __name__=='__main__':
    sys.argv.pop(1)
    main()
