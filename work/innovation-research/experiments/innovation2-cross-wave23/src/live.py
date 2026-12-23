"""Duplicate-conditioned temporary sampling windows in the frozen CUDA loop."""
import ast
from inspect import getsource,unwrap
import json
from pathlib import Path
import sys
from textwrap import dedent

import torch

from window import CHECKPOINTS,choose,summaries

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SPLIT=EXPS/'innovation2-wave8/src/split_device.py'
sys.path.insert(0,str(EXPS/'innovation2-routing-ablation/src'))
from pool_selection import publish

RULE=json.loads((ROOT/'config/rule.json').read_bytes())


def instrument(method,kind):
    method=unwrap(method)
    tree=ast.parse(dedent(getsource(method)))
    fn=tree.body[0]
    if kind=='run':
        loop,=[x for x in fn.body if isinstance(x,ast.While)]
        loop.body[0:0]=ast.parse('if position-len(prompt) in _checkpoints:\n    self.observe(position,len(prompt))').body
    else:
        start,=[i for i,n in enumerate(fn.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='z'
                and 'self.logits' in ast.unparse(n.value)]
        text=('expanded = (self.count<self.window_until)&(self.phase!=0)\n'
              "temperature = torch.where(expanded,_temperature,.9)\n"
              "tail = torch.where(expanded,_top_p,.9)\n"
              'z = (self.logits/temperature[:,None]).masked_fill(~safe,-torch.inf)')
        fn.body[start:start+1]=ast.parse(text).body
        item,=[n for n in fn.body if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='beyond'
               and isinstance(n.value,ast.Compare)]
        item.value.comparators=[ast.parse('tail[:,None]',mode='eval').body]
    scope=dict(method.__globals__)
    scope.update(_checkpoints=CHECKPOINTS,_temperature=RULE['temperature'],_top_p=RULE['top_p'])
    exec(compile(ast.fix_missing_locations(tree),method.__code__.co_filename,'exec'),scope)
    return scope[kind]


def adapter(base):
    run=instrument(base.run,'run')
    step=instrument(base.step,'step')

    class WindowDecoder(base):
        def __init__(self,decoder,n):
            super().__init__(decoder,n)
            self.window_until=torch.zeros((n,),device='cuda',dtype=torch.long)

        @torch.inference_mode()
        def run(self,target,seed,mode):
            self.window_until.zero_()
            self.windows=[]
            self.changed=set()
            self.previous={}
            stats,rows=run(self,target,seed,mode)
            stats.update(windows=self.windows,window_duration=RULE['window'])
            return stats,rows

        def observe(self,pos,start):
            live=self.alive.tolist()
            if all(not x or i in self.changed or i==0 for i,x in enumerate(live)):
                return
            partial=self.tokens[1:pos].T.tolist()
            words={i:[self.d.g.itos[j] for j in partial[i]] for i,a in enumerate(live) if a}
            signatures={i:summaries(w) for i,w in words.items()}
            activated=choose(signatures,self.previous,RULE['signal'])
            self.previous=signatures
            for i,(peer,similarity) in activated.items():
                if i in self.changed:
                    continue
                self.changed.add(i)
                self.window_until[i]=min(pos+RULE['window'],416)
                self.windows.append(dict(lane=i,start=pos-start,anchor=peer,similarity=similarity,
                                         prefix=' '.join(words[i])))

    WindowDecoder.step=step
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
