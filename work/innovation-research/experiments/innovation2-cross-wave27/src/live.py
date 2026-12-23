"""Duplicate-conditioned temporary sampling windows in the frozen CUDA loop."""
import ast
from inspect import getsource,unwrap
import json
from pathlib import Path
import sys
from textwrap import dedent

import torch

from tail_floor import CHECKPOINTS,adjusted,choose,summaries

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
        fn.body[start+1:start+1]=ast.parse('_raw = z.softmax(-1)').body
        at,=[i for i,n in enumerate(fn.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='probability']
        fn.body[at+1:at+1]=ast.parse(
            'expanded = (self.count<self.window_until)&(self.phase!=0)\n'
            '_original_probability = probability\n'
            'probability = torch.where(expanded[:,None], _adjusted(probability,_raw,_floor), probability)').body
        at,=[i for i,n in enumerate(fn.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='t']
        fn.body[at+1:at+1]=ast.parse(
            'changed = expanded & allowed_now & (t != self.d.draw(_original_probability,uniform))\n'
            'self.window_until.masked_fill_(changed,0)\n'
            'self.first_changes.add_(changed.long())').body
    scope=dict(method.__globals__)
    scope.update(_checkpoints=CHECKPOINTS,_floor=RULE['floor'],_adjusted=adjusted)
    exec(compile(ast.fix_missing_locations(tree),method.__code__.co_filename,'exec'),scope)
    return scope[kind]


def adapter(base):
    run=instrument(base.run,'run')
    step=instrument(base.step,'step')

    class WindowDecoder(base):
        def __init__(self,decoder,n):
            super().__init__(decoder,n)
            self.window_until=torch.zeros((n,),device='cuda',dtype=torch.long)
            self.first_changes=torch.zeros_like(self.window_until)

        @torch.inference_mode()
        def run(self,target,seed,mode):
            self.window_until.zero_()
            self.first_changes.zero_()
            self.windows=[]
            self.changed=set()
            self.previous={}
            stats,rows=run(self,target,seed,mode)
            stats.update(windows=self.windows,window_duration=RULE['window'],observed_first_changes=self.first_changes.tolist())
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
