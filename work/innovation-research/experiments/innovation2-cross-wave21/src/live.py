"""Insert supported middle-edge decisions into the unmodified CUDA generation loop."""
import ast
from inspect import getsource, unwrap
import json
from pathlib import Path
import sys
from textwrap import dedent

import torch

from middle import MODES,choose,frontier

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SPLIT=EXPS/'innovation2-wave8/src/split_device.py'
sys.path.insert(0,str(EXPS/'innovation2-routing-ablation/src'))
from pool_selection import publish


def instrument(method):
    method=unwrap(method)
    tree=ast.parse(dedent(getsource(method)))
    body=tree.body[0].body
    loop,=[x for x in body if isinstance(x,ast.While)]
    hook=ast.parse("if position-len(prompt) in self.points:\n    self.intervene(position,x.n)")
    loop.body[0:0]=hook.body
    scope=dict(method.__globals__)
    exec(compile(ast.fix_missing_locations(tree),method.__code__.co_filename,'exec'),scope)
    return scope['run']


def adapter(base,policy):
    live=instrument(base.run)
    mode=policy['mode']
    ratio=policy['ratio']
    points=MODES[mode][0]

    class MiddleDecoder(base):
        def run(self,target,seed,mode):
            self.points=points
            self.edits=[]
            self.excluded=set()
            self.eligible_visits=0
            self.node_labels={i:self.d.g.itos[i] for i in self.images.tolist()}
            stats,rows=live(self,target,seed,mode)
            stats.update(mid_mode=policy['mode'],mid_ratio=ratio,mid_edits=self.edits,mid_eligible_visits=self.eligible_visits)
            return stats,rows

        def intervene(self,pos,n):
            active=[i for i,alive in enumerate(self.alive.tolist()) if alive and i not in self.excluded]
            if not active:
                return
            self.eligible_visits+=len(active)
            # At each checkpoint the two edge endpoints are already sampled.
            # The actual C2 legal mask decides whether an image can be emitted.
            phase=self.phase.tolist()
            assert all(phase[i]==2 for i in active)
            valid=self.legal_mask().index_select(1,self.images)
            ids=self.images.tolist()
            image_logits=(self.logits.index_select(1,self.images)/.9).masked_fill(~valid,-torch.inf)
            vals,order=image_logits.sort(-1,descending=True)
            beyond=vals.softmax(-1).cumsum(-1)>.9
            beyond=torch.cat((torch.zeros_like(beyond[:,:1]),beyond[:,:-1]),dim=-1)
            p=image_logits.masked_fill(beyond.scatter(1,order,beyond),-torch.inf).softmax(-1)
            probabilities=p.tolist()
            partial=self.tokens[1:pos].T.tolist()
            u=self.uniforms[:,pos-1].tolist()
            fronts,support,original,prefixes={},{},{},{}
            for i in active:
                ps={label:v for label,v in zip(ids,probabilities[i],strict=True) if v>0}
                if not ps:
                    continue
                target=u[i]*sum(ps.values())
                accumulated=0.
                pick=next(reversed(ps))
                for j,v in ps.items():
                    accumulated+=v
                    if accumulated>target:
                        pick=j
                        break
                words=[self.d.g.itos[j] for j in partial[i]]
                prefixes[i]=words
                fronts[i]=frontier(words,n)
                support[i]=ps
                original[i]=pick
            proposals=choose(fronts,support,self.node_labels,original,mode,ratio)
            for i,(pick,gain,collision) in proposals.items():
                ps=support[i]
                before=sum(v for j,v in ps.items() if j<pick)
                uniform=(before+ps[pick]/2)/sum(ps.values())
                self.uniforms[i,pos-1]=uniform
                self.excluded.add(i)
                self.edits.append(dict(lane=i,prefix=' '.join(prefixes[i]),old_label=self.node_labels[original[i]],
                    new_label=self.node_labels[pick],original_p=ps[original[i]],replacement_p=ps[pick],
                    uniform_old=u[i],uniform_new=uniform,residue_gain=gain,collision=collision))

    return MiddleDecoder


def main(arm):
    policy=json.loads((ROOT/'config/rules.json').read_bytes())[arm]
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    method,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    body,=[n for n in method.body if isinstance(n,ast.Try)]
    i,=[j for j,n in enumerate(body.body) if isinstance(n,ast.ImportFrom) and n.module=='device_graph']
    body.body[i+1:i+1]=ast.parse('DeviceLoop = _adapter(DeviceLoop,_policy)').body
    finish,=[n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='finalize']
    i,=[j for j,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='dest']
    finish.body[i:i]=ast.parse("rows = _publish(rows,stats,args.out,j,'s0n6g1')").body
    sys.path.insert(0,str(SPLIT.parent))
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),'exec'),
         dict(__file__=str(SPLIT),__name__='__main__',_publish=publish,_policy=policy,_adapter=adapter))


if __name__=='__main__':
    main(sys.argv.pop(1))
