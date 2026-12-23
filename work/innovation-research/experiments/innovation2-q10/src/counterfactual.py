"""Audit same-composition causality with frozen P115, archived tapes and unchanged C2."""
from collections import defaultdict
from hashlib import sha256
from inspect import getsource
import os
from statistics import mean
import sys

import numpy as np
import torch
from torch.nn import functional as F

from common import EXP, Q08, ROOT, save

sys.path[:0]=[str(Q08/'src'),str(EXP/'innovation2-eos-equivalence/src')]
from graphs import graph
from upper import Grammar, Masks, SYSTEMS, distributions, load_cpu, q01, read, snapshot
from paired_decode import Packed

source=getsource(Packed)
assert source.count('device="cuda"')==1
scope=dict(Packed.__init__.__globals__)
exec(compile(source.replace('device="cuda"','device="cpu"'),Packed.__init__.__code__.co_filename,'exec'),scope)
CpuPacked=scope['Packed']


def assignments(panels):
    original=[p.target['property'] for p in panels]
    constant=mean(original)
    shuffled=np.random.default_rng(100141).permutation(len(original)).tolist()
    assert len(panels)==15
    paired=[(i+1 if i%2==0 else i-1) if i<14 else 14 for i in range(15)]
    return {p.target['structure_group']:dict(original=e, lower=e-.35,higher=e+.35, fixed=constant,
             swapped=original[paired[i]],shuffled=original[shuffled[i]],removed=e)
            for i,(p,e) in enumerate(zip(panels,original,strict=True))}


def variation(phase, candidate, baseline, truth, grammar, mask):
    pref=mask.g
    state=PrefixState(pref)
    eos=grammar.stoi['<']
    first=next(i for i,w in enumerate(truth) if w.isdecimal())+1
    tv0=[]
    tv=[]
    before_nll=after_nll=0.
    for i,w in enumerate([*truth,'<']):
        if i>=first:
            legal=sorted(mask.allowed_ids(state,415-i))
            t=grammar.stoi[w]
            assert t in legal
            a,b=distributions(baseline[i],legal)
            c,d=distributions(candidate[i],legal)
            tv0.append(float((a-c).abs().sum()*.5))
            tv.append(float((b-d).abs().sum()*.5))
            before_nll-=float(a[t].log())
            after_nll-=float(c[t].log())
        if grammar.stoi[w]!=eos:
            state.append(w)
    return dict(role='fixed_archived_prefix',phase=phase,positions=len(tv),tv_before_top_kp=mean(tv0),
                tv_after_top_kp=mean(tv),baseline_nll=before_nll/len(tv),intervention_nll=after_nll/len(tv))


@torch.inference_mode()
def audit_panel(setup,engine,panel,cases,g,mask):
    model,hidden,_,_,_,filtered,draw,_=setup
    original=[row['slices'].split() for row in panel.rows[:2]]
    count=len(cases)
    bos,eos=g.stoi['>'],g.stoi['<']
    cut=next(i for i,x in enumerate(original[0]) if x.isdecimal())+1
    assert original[0][:cut]==original[1][:cut] and original[0][cut-1]=='0'
    target=panel.target
    labels=list(cases)
    N=2*count
    tapes=np.random.default_rng(panel.rows[0]['sampling_seed']).random((6,416))[:2]
    for row,tape in zip(panel.rows[:2],tapes,strict=True):
        assert sha256(tape.astype('<f8').tobytes()).hexdigest()==row['tape_sha']
    values=torch.tensor([[cases[c]] for c in labels for _ in range(2)],dtype=torch.float32)
    sym=F.one_hot(torch.tensor([SYSTEMS.index(target['phase'])]*N),7).float()
    off=torch.tensor([c=='removed' for c in labels for _ in range(2)])
    def zero_property_token(_,__,y):
        y[off]=0.
        return y
    hook=model.prop_nn.register_forward_hook(zero_property_token)
    try:
        engine.prefill(values,sym)
        width=max(len(s)+1 for s in original)
        seqs=[[bos,*[g.stoi[w] for w in line]]+[eos]*(width-len(line)-1) for line in original]
        all_logits=model(torch.tensor(seqs*count),prop=values,sym=sym)[0]
        hidden.clear()
    finally:
        hook.remove()
    states=[PrefixState(g) for _ in range(N)]
    prompt=[bos,*[g.stoi[w] for w in original[0][:cut]]]
    generated=[original[i%2][:cut] for i in range(N)]
    for i,t in enumerate(prompt):
        if i:
            for s in states:
                s.append(g.itos[t])
        logits=engine.step(i,torch.full((N,1),t,dtype=torch.long))[:,0]
        hidden.clear()
    parity=float((all_logits[:,cut]-logits).abs().max())
    assert parity<1e-3
    active=list(range(N))
    status=['LENGTH_LIMIT']*N
    for j in range(len(prompt),416):
        legal=torch.zeros((len(active),len(g.stoi)),dtype=torch.bool)
        for i,s in enumerate(active):
            permitted=mask.allowed_ids(states[s],416-j)
            legal[i,list(permitted) or [eos]]=True
        probs=filtered(logits.masked_fill(~legal,-torch.inf)/.9,50,.9).softmax(-1)
        next_token=draw(probs,torch.tensor([tapes[s%2,j-1] for s in active],dtype=torch.float64)).tolist()
        surviving=[]
        tokens=[]
        for s,tok in zip(active,next_token,strict=True):
            if tok==eos:
                status[s]='EOS'
            else:
                w=g.itos[tok]
                states[s].append(w)
                generated[s].append(w)
                surviving.append(s)
                tokens.append(tok)
        if not surviving or j==415:
            break
        active=surviving
        logits=engine.step(j,torch.tensor(tokens,dtype=torch.long)[:,None],torch.tensor(active))[:,0]
        hidden.clear()
    outputs=[]
    for i,seq in enumerate(generated):
        arm=labels[i//2]
        branch=graph(' '.join(seq)) if status[i]=='EOS' else None
        outputs.append(dict(arm=arm,tape=i%2,property_input=cases[arm],status=status[i],slices=' '.join(seq),
             branch_graph_key=branch['z0'] if branch else None,rank=branch['rank'] if branch else None,
             components=branch['components'] if branch else None,archived_token_match=seq==original[i%2],
             fixed_prefix_metrics=variation(target['phase'],all_logits[i],all_logits[i%2],original[i%2],g,mask)))
    return dict(target=target['structure_group'],composition=target['composition'],checkpoint=panel.rows[0]['seed'],
                original_conditions=target,decode_pair_parity_max=parity,rows=outputs)


def main():
    global PrefixState
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    g=Grammar(read(snapshot)['stoi'])
    mask=Masks(g)
    sets=defaultdict(list)
    for panel in q01():
        seed=panel.rows[0]['seed']
        if len(sets[seed])<5:
            sets[seed].append(panel)
    panels=[p for _,batch in sorted(sets.items()) for p in batch]
    assigned=assignments(panels)
    traces=[]
    receipts={}
    for seed,batch in sorted(sets.items()):
        setup=load_cpu(seed)
        PrefixState=setup[4]
        receipts[seed]=setup[-1]
        packed=CpuPacked(setup[0],14,'packed')
        for panel in batch:
            traces.append(audit_panel(setup,packed,panel,assigned[panel.target['structure_group']],g,mask))
            print(seed,traces[-1]['target'],[r['archived_token_match'] for r in traces[-1]['rows'][:2]],flush=True)
        del packed,setup
    save(ROOT/'raw/counterfactual.json',dict(checkpoints=receipts,conditions=assigned,panels=traces))


if __name__=='__main__':
    main()
