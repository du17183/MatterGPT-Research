"""Duplicate-conditioned temporary sampling windows in the frozen CUDA loop."""
import ast
from inspect import getsource,unwrap
import json
from pathlib import Path
import sys
from textwrap import dedent

import torch

from context import MODES,arc_keys,mask

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SPLIT=EXPS/'innovation2-wave8/src/split_device.py'
sys.path.insert(0,str(EXPS/'innovation2-routing-ablation/src'))
from pool_selection import publish

RULE=json.loads((ROOT/'config/rule.json').read_bytes())
_CHECKPOINT=MODES[RULE['mode']][0]


def instrument(method,kind):
    method=unwrap(method)
    tree=ast.parse(dedent(getsource(method)))
    fn=tree.body[0]
    if kind=='run':
        loop,=[x for x in fn.body if isinstance(x,ast.While)]
        loop.body[0:0]=ast.parse('if position-len(prompt)==_checkpoint:\n    self.observe(position,len(prompt))').body
    else:
        item,=[n for n in ast.walk(fn) if isinstance(n,ast.keyword) and n.arg=='attn_mask']
        item.value=ast.parse('(causal[None,:] & torch.where(((self.count+1<self.window_until)&(self.phase!=0))[:,None],self.visible[:,:cap],True))[None,:,None,None,:].expand(2,-1,-1,-1,-1).reshape(2*b,1,1,cap)',mode='eval').body
    scope=dict(method.__globals__)
    scope.update(_checkpoint=_CHECKPOINT)
    exec(compile(ast.fix_missing_locations(tree),method.__code__.co_filename,'exec'),scope)
    return scope[kind]


def adapter(base):
    run=instrument(base.run,'run')
    transformer=instrument(base.transformer,'transformer')

    class WindowDecoder(base):
        def __init__(self,decoder,n):
            super().__init__(decoder,n)
            self.window_until=torch.zeros((n,),device='cuda',dtype=torch.long)
            self.visible=torch.ones((n,self.kv.depth),device='cuda',dtype=torch.bool)

        @torch.inference_mode()
        def run(self,target,seed,mode):
            self.window_until.zero_()
            self.visible.fill_(True)
            self.windows=[]
            stats,rows=run(self,target,seed,mode)
            stats.update(windows=self.windows,window_duration=RULE['window'])
            return stats,rows

        def observe(self,pos,start):
            live=self.alive.tolist()
            partial=self.tokens[1:pos].T.tolist()
            kind=MODES[RULE['mode']][1]
            observed=[]
            for i,on in enumerate(live):
                if not on:
                    continue
                words=[self.d.g.itos[j] for j in partial[i]]
                arcs=arc_keys(words,kind)
                off=mask(arcs,observed,RULE['mode'],RULE['cap'])
                observed.append(arcs)
                if not off:
                    continue
                self.visible[i,off]=False
                self.window_until[i]=min(pos+RULE['window'],416)
                self.windows.append(dict(lane=i,start=pos-start,key_positions=off,prefix=' '.join(words)))

    WindowDecoder.transformer=transformer
    return WindowDecoder


def main():
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    index,=[j for j,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[index+1:index+1]=ast.parse('DeviceLoop = _adapter(DeviceLoop)').body
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    i,=[j for j,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[i:i]=ast.parse("rows = _publish(rows,stats,args.out,j,'s0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__file__=str(SPLIT),__name__='__main__',_publish=publish,_adapter=adapter))


if __name__=='__main__':
    main()
