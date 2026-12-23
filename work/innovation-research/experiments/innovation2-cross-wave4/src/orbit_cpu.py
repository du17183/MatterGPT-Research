"""Run frozen conditional replay with different atom-declaration order per candidate lane."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

from orbit import ROOT, EXPS, choose_permutations, edges_only, normalize_opening, site_block, transport
sys.path.insert(0,str(EXPS/'innovation2-q10/src'))
from counterfactual import CpuPacked, Grammar, Masks, q01, load_cpu, read, snapshot, SYSTEMS
from canonical_voltage import canonical
from pool_selection import structure


def replay(setup, engine, panel, grammar, masks):
    model, hidden, _, _, PrefixState, filtered, draw, _ = setup
    target=panel.target
    archived=panel.rows
    before=archived[0]['slices'].split()
    head,_=edges_only(before)
    label,species=site_block(head,grammar)
    n=len(species)
    identity=tuple(range(n))
    changes=choose_permutations(species)
    permuted=[identity]*3+[changes[i] if i<len(changes) else identity for i in range(3)]
    orders=[identity]*6+permuted
    prompts=[list(label)+[species[i] for i in order]+['0'] for order in orders]
    conditioned=torch.tensor([[target['property']]]*len(orders),dtype=torch.float32)
    symmetry=F.one_hot(torch.tensor([SYSTEMS.index(target['phase'])]*len(orders)),7).float()
    state=[PrefixState(grammar) for _ in orders]
    tapes=np.random.default_rng(archived[0]['sampling_seed']).random((6,416))
    for row,tape in zip(archived,tapes,strict=True):
        assert row['tape_sha']==sha256(tape.astype('<f8').tobytes()).hexdigest()
    bos,eos=grammar.stoi['>'],grammar.stoi['<']
    first=len(prompts[0])+1
    engine.prefill(conditioned,symmetry)
    hidden.clear()
    indices=[[bos]+[grammar.stoi[w] for w in line] for line in prompts]
    for i,column in enumerate(zip(*indices,strict=True)):
        if i:
            for current,token in zip(state,column,strict=True):
                current.append(grammar.itos[token])
        logits=engine.step(i,torch.tensor(column,dtype=torch.long)[:,None])[:,0]
        hidden.clear()
    assert all(s.phase=='second' and s.u==0 for s in state)
    active=list(range(len(orders)))
    status=['LENGTH_LIMIT']*len(orders)
    words=[line.copy() for line in prompts]
    for step in range(first,416):
        legal=torch.zeros((len(active),len(grammar.stoi)),dtype=torch.bool)
        for i,s in enumerate(active):
            permitted=masks.allowed_ids(state[s],416-step)
            legal[i,list(permitted) or [eos]]=True
        probabilities=filtered(logits.masked_fill(~legal,-torch.inf)/.9,50,.9).softmax(-1)
        tokens=draw(probabilities,torch.tensor([tapes[s%6,step-1] for s in active],dtype=torch.float64)).tolist()
        next_active=[]
        next_tokens=[]
        for s,t in zip(active,tokens,strict=True):
            if t==eos:
                status[s]='EOS'
            else:
                word=grammar.itos[t]
                state[s].append(word)
                words[s].append(word)
                next_active.append(s)
                next_tokens.append(t)
        active=next_active
        if not active or step==415:
            break
        logits=engine.step(step,torch.tensor(next_tokens,dtype=torch.long)[:,None],torch.tensor(active))[:,0]
        hidden.clear()
    records=[]
    for i, (sequence, stop, order) in enumerate(zip(words,status,orders,strict=True)):
        if stop=='EOS':
            restored=normalize_opening(transport(sequence,grammar,order,unpermute=True),grammar)
            key,components,rank=structure(restored)
            good=components==1 and rank==3
        else:
            restored=sequence
            key=None
            good=False
        records.append(dict(lane=i%6,perm=list(order),original_order=i<6,status=stop,
                            sequence=' '.join(sequence),restored_slices=' '.join(restored),
                            key=repr(canonical(key)) if good else None,
                            topology_compatible=good))
    for a,b in zip(records[:3],records[6:9],strict=True):
        assert a['sequence']==b['sequence'] and a['status']==b['status']
    return dict(target=target['structure_group'], checkpoint=archived[0]['seed'],
                seed=archived[0]['sampling_seed'], original_unique=panel.selected['unique'],
                matched_archive_count=sum(r['sequence']==a['slices'] and r['status']==a['status']
                                          for r,a in zip(records[:6],archived,strict=True)),
                candidates=records)


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(3)
    torch.set_num_interop_threads(1)
    grammar=Grammar(read(snapshot)['stoi'])
    masks=Masks(grammar)
    chosen=defaultdict(list)
    for panel in q01():
        seed=panel.rows[0]['seed']
        if len(chosen[seed])<8:
            chosen[seed].append(panel)
    counts=Counter()
    raw=[]
    sources={}
    with torch.inference_mode():
        for seed,panel in sorted(chosen.items()):
            setup=load_cpu(seed)
            sources[seed]=setup[-1]
            engine=CpuPacked(setup[0],12,'packed')
            for row in panel:
                record=replay(setup,engine,row,grammar,masks)
                old={r['key'] for r in record['candidates'][:6] if r['key'] is not None}
                new={r['key'] for r in record['candidates'][6:] if r['key'] is not None}
                record.update(old_graph_classes=len(old), new_graph_classes=len(new),
                              novel_graphs=len(new-old), missing_d4_slots=3-record['original_unique'])
                counts.update(pools=1, matched_archive=record['matched_archive_count'],
                              pools_with_novel=int(bool(new-old)), original_classes=len(old),
                              alternative_classes=len(new), proxy_missing_coverage=min(len(new-old),record['missing_d4_slots']),
                              original_valid=sum(r['topology_compatible'] for r in record['candidates'][:6]),
                              alternative_valid=sum(r['topology_compatible'] for r in record['candidates'][6:]))
                raw.append(record)
                print(seed,record['target'],record['matched_archive_count'],(len(old),len(new),len(new-old)),flush=True)
            del engine,setup
    output=dict(summary=counts,pools=raw,checkpoints=sources)
    (ROOT/'raw/prompt-counterfactual.json').write_text(json.dumps(output,indent=2)+'\n')
    print(counts)


if __name__=='__main__':
    main()
