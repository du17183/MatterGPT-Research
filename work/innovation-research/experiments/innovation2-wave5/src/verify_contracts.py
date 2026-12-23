"""Independent enumeration of exclusion probabilities and device masks."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path
from random import Random

import numpy as np
import torch

from device_graph import DeviceLoop
from exclusion_decode import Decoder, model_env
from residual_trie import Node, graph_key, parse, variants


def trie_contract():
    rng=Random(205214)
    count=0
    worst=0.
    for _ in range(320):
        p={}
        for level in range(3):
            for history in product(range(3),repeat=level):
                values=[rng.randint(1,100) for _ in range(3)]
                p[history]=[x/sum(values) for x in values]
        paths=list(product(range(3),repeat=3))
        banned=set(rng.sample(paths,rng.randrange(len(paths))))
        trie=Node()
        def probability(path):
            return np.prod([p[path[:i]][t] for i,t in enumerate(path)])
        for path in banned:
            trie.insert(path, [p[path[:i]][t] for i,t in enumerate(path)])
        direct=sum(probability(path) for path in banned)
        worst=max(worst,abs(direct-trie.blocked))
        assert abs(direct-trie.blocked)<1e-12
        for path in set(paths)-banned:
            node=trie
            likelihood=1.
            for i,choice in enumerate(path):
                w=np.asarray(p[path[:i]]).copy()
                if node is not None:
                    for t,f in node.factors().items():
                        w[t]*=f
                    node=node.step(choice)
                likelihood*=w[choice]/w.sum()
            expected=probability(path)/(1-direct)
            worst=max(worst,abs(likelihood-expected))
            assert abs(likelihood-expected)<1e-12
            count+=1
    script="+ o 0 1 +o- 1 0 -o+ 0 0 o+o 1 2 o+-".split()
    original=graph_key(script,"edges")
    assert all(graph_key(row,"edges")==original for row in variants(script,5))
    assert graph_key(script+["1","2","o+-"],"edges")!=original
    return dict(tree_trials=320,conditional_paths=count,worst_error=worst)


@torch.inference_mode()
def masks_contract(repo,ref):
    env=model_env(repo,ref,9301,incremental=True)
    dec=Decoder(env)
    gpu=DeviceLoop(dec,8)
    random=Random(236242)
    checked=0
    for test in range(360):
        count=random.randint(1,len(dec.g.indices))
        remaining=random.randint(0,18) if test%3 else random.randint(18,415)
        gpu.atom_count.fill_(count)
        gpu.count.fill_(416-remaining)
        states=[]
        bits=[]
        phase=[]
        u=[]
        v=[]
        for c in range(8):
            state=dec.Prefix(dec.g)
            state.n=count
            state.phase=random.choice(("edge","second","image"))
            state.u=random.randrange(count)
            state.v=random.randrange(count)
            entries=[random.random()<c/7 if i<count else False for i in range(len(dec.g.indices))]
            state.coverage_bits=sum(int(flag)<<i for i,flag in enumerate(entries))
            states.append(state)
            bits.append(entries)
            phase.append(("edge","second","image").index(state.phase))
            u.append(state.u)
            v.append(state.v)
        for field,data in ((gpu.cover,bits),(gpu.phase,phase),(gpu.fst,u),(gpu.snd,v)):
            field.copy_(torch.as_tensor(data,device="cuda"))
        generated=gpu.legal_mask().tolist()
        for row,state in zip(generated,states,strict=True):
            assert {i for i,y in enumerate(row) if y}==set(dec.mask.allowed_ids(state,remaining))
            checked+=1
    return dict(mask_states=checked,mismatches=0)


def main():
    a=ArgumentParser()
    for key in ("repo","ref","out"):
        a.add_argument(key,type=Path)
    args=a.parse_args()
    torch.set_num_threads(1)
    args.out.write_text(json.dumps(dict(trie=trie_contract(),c2=masks_contract(args.repo,args.ref)),indent=2)+"\n")

if __name__=="__main__":
    main()
