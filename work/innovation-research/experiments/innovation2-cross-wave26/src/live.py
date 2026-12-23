"""CUDA-resident, one-edge repetition repair inside normal C2 generation."""
import ast
from inspect import getsource,unwrap
import json
from math import log
from pathlib import Path
import sys
from textwrap import dedent

import torch

from repeat_policy import MODES

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SPLIT=EXPS/'innovation2-wave8/src/split_device.py'
sys.path.insert(0,str(EXPS/'innovation2-routing-ablation/src'))
from pool_selection import publish


def instrument(method,kind):
    method=unwrap(method)
    src=ast.parse(dedent(getsource(method)))
    fn=src.body[0]
    if kind=='run':
        loop,=[n for n in fn.body if isinstance(n,ast.While)]
        at=fn.body.index(loop)
        fn.body[at:at]=ast.parse('self.prompt_length.fill_(len(prompt))').body
    else:
        at,=[i for i,x in enumerate(fn.body) if isinstance(x,ast.Assign) and ast.unparse(x.targets[0])=='valid']
        fn.body[at:at]=ast.parse('t = self.repair(t,here,allowed_now,probability)').body
        at,=[i for i,x in enumerate(fn.body) if isinstance(x,ast.Assign) and ast.unparse(x.targets[0])=='image']
        fn.body[at+1:at+1]=ast.parse('self.record_edge(t,image)').body
    scope=dict(method.__globals__)
    exec(compile(ast.fix_missing_locations(src),method.__code__.co_filename,'exec'),scope)
    return scope[kind]


def adapter(base,rule):
    run=instrument(base.run,'run')
    step=instrument(base.step,'step')
    start,stop,cap,raw=MODES[rule['mode']]
    threshold=.9*log(rule['ratio'])

    class RepairDecoder(base):
        def __init__(self,d,size):
            super().__init__(d,size)
            self.n=len(self.nodes)
            self.sentinel=self.n*self.n*27
            code={'-':0,'o':1,'+':2}
            values=[9*code[w[0]]+3*code[w[1]]+code[w[2]] if w in d.g.labels else 13
                    for w in (d.g.itos[i] for i in range(len(d.g.stoi)))]
            self.codes=torch.tensor(values,device='cuda',dtype=torch.long)
            self.image_codes=self.codes[self.images][None,:]
            self.prompt_length=torch.zeros(1,device='cuda',dtype=torch.long)
            self.seen=torch.zeros((size,self.sentinel+1),device='cuda',dtype=torch.bool)
            self.old=torch.full((416,size),-1,device='cuda',dtype=torch.long)
            self.new=torch.full_like(self.old,-1)
            self.replacements=torch.zeros((size,),device='cuda',dtype=torch.long)

        @torch.inference_mode()
        def run(self,target,seed,mode):
            self.seen.zero_()
            self.old.fill_(-1)
            self.new.fill_(-1)
            self.replacements.zero_()
            self.prompt_length.fill_(416)
            stats,rows=run(self,target,seed,mode)
            changes=[]
            stamps=torch.nonzero(self.old>=0)
            for pos,i in stamps.tolist():
                old=int(self.old[pos,i])
                new=int(self.new[pos,i])
                changes.append(dict(lane=i,position_without_bos=pos-1,old=self.d.g.itos[old],new=self.d.g.itos[new]))
            stats.update(repeat_edits=changes,repair_mode=rule['mode'],ratio=rule['ratio'])
            return stats,rows

        def edge_index(self,a,b,m):
            uv=torch.minimum(a,b)*self.n+torch.maximum(a,b)
            move=torch.where(a>b,26-m,torch.where(a==b,torch.minimum(m,26-m),m))
            return 27*uv+move

        def repair(self,token,here,allowed,probability):
            next_edge=self.edge_index(self.fst,self.snd,self.codes[token])
            repeated=self.seen.gather(1,next_edge[:,None])[:,0]
            offset=self.count-self.prompt_length
            protected=(offset>=start)&(offset<stop)&(self.replacements<cap)
            try_repair=protected&allowed&(self.phase==2)&repeated
            alternatives=self.edge_index(self.fst[:,None],self.snd[:,None],self.image_codes)
            novel=~self.seen.gather(1,alternatives)
            logits=self.logits.index_select(1,self.images)
            original=self.logits.gather(1,token[:,None])
            legal=self.mask_register.index_select(1,self.images)
            candidate=novel&legal&((logits-original)>=threshold)
            candidate&=~((self.fst==self.snd)[:,None]&(self.image_codes==13))
            if not raw:
                candidate&=probability.index_select(1,self.images)>0
            has=candidate.any(1)
            action=logits.masked_fill(~candidate,-torch.inf).argmax(-1)
            alternate=self.images[action]
            change=try_repair&has
            self.replacements.add_(change.long())
            self.old.index_copy_(0,here,torch.where(change,token,-1)[None])
            self.new.index_copy_(0,here,torch.where(change,alternate,-1)[None])
            return torch.where(change,alternate,token)

        def record_edge(self,token,valid):
            key=self.edge_index(self.fst,self.snd,self.codes[token])
            key=torch.where(valid,key,self.sentinel)
            self.seen.scatter_(1,key[:,None],valid[:,None])

    RepairDecoder.step=step
    return RepairDecoder


def main():
    rule=json.loads((ROOT/'config/rule.json').read_bytes())
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    at,=[j for j,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[at+1:at+1]=ast.parse("DeviceLoop = _adapter(DeviceLoop,_rule)").body
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    loc,=[j for j,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[loc:loc]=ast.parse("rows = _publish(rows,stats,args.out,j,'s0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__name__='__main__',__file__=str(SPLIT),_adapter=adapter,_publish=publish,_rule=rule))


if __name__=='__main__':
    main()
