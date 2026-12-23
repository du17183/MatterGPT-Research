"""Graph, C2, cache and isolation checks against direct frozen CPU execution."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
W37=EXPS/'innovation2-cross-wave37'
sys.path[:0]=[str(W37/'src'),str(EXPS/'innovation2-cross-wave19/src'),
             str(EXPS/'innovation2-eos-equivalence/src')]
from crossover import POINTS, certificate, coverage, shortlist
from variants import certify_splice, enumerate_splices
from probe_parallel import get_packed
from prompt_parallel import prefill_parallel
from upper import Grammar,Masks,Prefix,SYSTEMS,canonical,distributions,load_cpu,read,snapshot,structure

NUM=read(ROOT/'config/protocol.json')['cpu_numerics']


def audit_c2(words, mask):
    state=Prefix(mask.g)
    for i,w in enumerate(words):
        assert w in mask.g.stoi and mask.g.stoi[w] in mask.allowed_ids(state,415-i), (i,w)
        state.append(w)
    return state


def quantify(a,b,atol):
    err=(a-b).abs()
    den=torch.maximum(b.abs(),torch.tensor(NUM['relative_report_floor'],dtype=b.dtype))
    return dict(absolute_max=float(err.max()),relative_max=float((err/den).max()),
                passed=bool(torch.allclose(a,b,rtol=NUM['rtol'],atol=atol)))


def graph_evidence(before,after):
    cut=next(i for i,w in enumerate(before) if w.isdecimal())
    assert before[:cut]==after[:cut] and len(before)==len(after)
    a,ca,ra=structure(before)
    b,cb,rb=structure(after)
    first=next(i for i,(x,y) in enumerate(zip(before,after,strict=True)) if x!=y)
    ea,eb=Counter(a[1]),Counter(b[1])
    ea,eb=(Counter(entry) for entry in (ea,eb))
    return dict(cut=cut,first_changed_slices_index=first,
                first_changed_cache_depth=first+2,strict_graph_changed=a!=b,
                canonical_graph_changed=canonical(a)!=canonical(b),
                before_components=ca,after_components=cb,before_rank=ra,after_rank=rb,
                before_coverage=len(coverage(before,cut)),after_coverage=len(coverage(after,cut)),
                removed=[[list(k),v] for k,v in (ea-eb).items()],
                added=[[list(k),v] for k,v in (eb-ea).items()],
                before_self_loop=sum(v for (i,j,_),v in ea.items() if i==j),
                after_self_loop=sum(v for (i,j,_),v in eb.items() if i==j),
                before_parallel_periodic=sum(v-1 for v in ea.values()),
                after_parallel_periodic=sum(v-1 for v in eb.values()),
                before_multiedge=sum(v-1 for v in Counter((i,j) for i,j,_ in a[1]).values()),
                after_multiedge=sum(v-1 for v in Counter((i,j) for i,j,_ in b[1]).values()))


def load_patches(mask):
    tasks=defaultdict(list)
    cases=[]
    for group in 'abc':
        roster=read(W37/f'config/roster-dev-{group}.json')
        seed=read(W37/'config/live-seal.json')['rosters'][f'dev-{group}']['checkpoint']
        def dump(arm):
            return W37/'raw'/f'live-dev-{group}-{arm}-generate'
        generated=read(dump('splice')/'results.json')['measurements']
        for i,(entry,target) in enumerate(zip(generated,roster,strict=True)):
            old=read(dump('six')/f'proposal-ledger/{i:03d}.json')['proposals']
            new=read(dump('splice')/f'proposal-ledger/{i:03d}.json')['proposals']
            assert len(old)==len(new)==6
            for rows in (old,new):
                for row in rows:
                    symbols=row['slices'].split()
                    if row['status']=='EOS':
                        assert audit_c2([*symbols,'<'],mask).phase=='ended'
                    else:
                        audit_c2(symbols,mask)
            for patch in entry['prefix_splices']:
                info=dict(patch)
                lane=patch['lane']
                prior=patch['prefix_before'].split()
                patched=patch['prefix_after'].split()
                donor=patch['donor_prefix'].split()
                off,source=patch['offset'],patch['donor_offset']
                assert prior[:off]==patched[:off] and patched[off:]==donor[source:source+12]
                assert prior==old[lane]['slices'].split()[:len(prior)]
                assert patched==new[lane]['slices'].split()[:len(patched)]
                ev=graph_evidence(prior,patched)
                ev.update(cohort=group,target=target['structure_group'],lane=lane,donor=patch['donor'],
                          raw_before=prior,raw_after=patched,source_fragment=donor[source:source+12],
                          receiver_fragment=prior[off:off+12])
                cut=ev['cut']
                state=audit_c2(patched,mask)
                archived=certificate(patched,cut,off,mask,Prefix)
                assert state.phase=='edge' and archived is not None and state.coverage_bits==archived.coverage_bits
                assert state.coverage_bits==patch['coverage'] and len(coverage(prior,cut))<=state.coverage_bits.bit_count()
                assert ev['after_rank']>=ev['before_rank'] and ev['after_components']<=ev['before_components']
                tasks[seed].append((target,prior,patched,lane,new[lane]['slices'].split(),old[lane]['sampling_seed'],'a3'))
                cases.append(ev)
            # Independently check enumerations on the original same-position histories.
            old_words=[row['slices'].split() for row in old]
            cut=next(j for j,w in enumerate(old_words[0]) if w.isdecimal())
            for step in POINTS:
                pos=cut+1+step
                prefixes={j:w[:pos] for j,w in enumerate(old_words) if len(w)>=pos}
                expected=shortlist(prefixes,cut,set(),structure)
                got,stats=enumerate_splices(prefixes,cut,set(),structure,True)
                assert expected==got and got==enumerate_splices(prefixes,cut,set(),structure,True)[0]
                raw,stats=enumerate_splices(prefixes,cut,set(),structure,False)
                move=next((p for p in raw if certificate(p.tokens,cut,p.start,mask,Prefix) is not None),None)
                if move is not None and (not got or move!=got[0]):
                    patched=list(move.tokens)
                    assert audit_c2(patched,mask).phase=='edge'
                    tasks[seed].append((target,prefixes[move.lane],patched,move.lane,patched,
                                       old[move.lane]['sampling_seed'],'a1'))
    assert len(cases)==26
    (ROOT/'raw/cpu-graph-cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    return tasks


def packed_incremental(packed,tok,prop,sym):
    packed.prefill(prop,sym)
    return torch.cat([packed.step(i,tok[:,i,None]) for i in range(tok.shape[1])],dim=1)


def compare_case(model,hidden,pack,mask,target,before,after,lane,final,seed,arm):
    vocabulary=mask.g.stoi
    def ids(seq):
        return [vocabulary['>'],*[vocabulary[w] for w in seq]]
    tok_old=torch.tensor([ids(before),ids(before)])
    tok_new=torch.tensor([ids(after)])
    phase=SYSTEMS.index(target['phase'])
    prop=torch.tensor([[target['property']]]*2,dtype=torch.float32)
    sym=F.one_hot(torch.tensor([phase,phase]),7).float()
    live,fast,direct=pack
    packed_incremental(live,tok_old,prop,sym)
    hidden.clear()
    old_neighbors=[c[:,:,1].clone() for c in live.cache]
    logit=prefill_parallel(fast,tok_new,prop[:1],sym[:1])[0,-1]
    hidden.clear()
    rebuilt=packed_incremental(direct,tok_new,prop[:1],sym[:1])[0,-1]
    hidden.clear()
    full=model(tok_new,prop=prop[:1],sym=sym[:1])[0][0,-1]
    hidden.clear()
    depth=tok_new.shape[1]+1
    cache=[quantify(a[...,:depth,:],b[...,:depth,:],NUM['kv_atol'])
           for a,b in zip(fast.cache,direct.cache,strict=True)]
    for dst,patch in zip(live.cache,fast.cache,strict=True):
        dst[:,:,0:1,:,:depth,:].copy_(patch[:,:,:,:,:depth,:])
    isolated=all(torch.equal(c[:,:,1],v) for c,v in zip(live.cache,old_neighbors,strict=True))
    plus=quantify(logit,rebuilt,NUM['logit_atol'])
    dense=quantify(logit,full,NUM['logit_atol'])
    phase_state=audit_c2(after,mask)
    legal=sorted(mask.allowed_ids(phase_state,415-len(after)))
    p=distributions(logit,legal)[1]
    q=distributions(full,legal)[1]
    support=torch.equal(p>0,q>0)
    prob=quantify(p,q,NUM['probability_atol'])
    tape=np.random.default_rng(seed).random((6,416))[lane,len(after)]
    draw=lambda x: int(torch.searchsorted(x.double().cumsum(-1), tape*float(x.double().sum()),right=True))
    same_draw=draw(p)==draw(q)
    # Verify consuming a subsequent token after the transplanted cache, with the
    # untouched companion still running from the old prefix. Use legal EOS only
    # for the next-token comparison and do not feed it as a generated word.
    cont=[]
    for j,w in enumerate(final[len(after):len(after)+2]):
        position=len(after)+1+j
        symbol=vocabulary[w]
        reference=direct.step(position,torch.tensor([[symbol]]))[0,0]
        after_splice=live.step(position,torch.tensor([[symbol],[symbol]]))[0,0]
        hidden.clear()
        cont.append(quantify(after_splice,reference,NUM['logit_atol']))
    return dict(target=target['structure_group'],lane=lane,arm=arm,cache=cache,
                logits_incremental=plus,logits_direct= dense,probability=prob,support_equal=support,
                same_draw=same_draw,isolated=isolated,continuation=cont,
                passed=all(x['passed'] for x in [*cache,plus,dense,prob,*cont])
                and isolated and support and same_draw)


def main():
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    grammar=Grammar(read(snapshot)['stoi'])
    mask=Masks(grammar)
    tasks=load_patches(mask)
    # Explicitly test invalid index, unexpected EOS, no eligible siblings and no-op.
    target,old,new,*_=next(iter(tasks.values()))[0]
    cut=next(i for i,w in enumerate(old) if w.isdecimal())
    off=len(new)-12
    n=audit_c2(new,mask).n
    invalid=[w for w in mask.g.stoi if w.isdecimal() and int(w)>=n]
    assert invalid
    for token in ('<',invalid[0],'__unknown_test_token__'):
        broken=[*new[:off],token,*new[off+1:]]
        assert certify_splice(broken,cut,off,mask,Prefix) is None
        assert broken[off]==token and new[off]!=token
    assert enumerate_splices({0:old},cut,set(),structure,True)[0]==[]
    repeated=old[:cut]+old[cut:cut+3]*12
    noop,counters=enumerate_splices({0:repeated,1:repeated,2:repeated},cut,set(),structure,False)
    assert noop==[] and counters['noop']>0
    pack_type=get_packed()
    results=[]
    with torch.inference_mode():
        for seed,examples in sorted(tasks.items()):
            model,hidden,*_=load_cpu(seed)
            pack=tuple(pack_type(model,n,'packed') for n in (2,1,1))
            for target,before,after,lane,final,sampling,arm in examples:
                row=compare_case(model,hidden,pack,mask,target,before,after,lane,final,sampling,arm)
                results.append(dict(checkpoint=seed,**row))
            print(seed,len(examples),'cumulative_fails',sum(not x['passed'] for x in results),flush=True)
    passed=all(x['passed'] for x in results)
    data=dict(passed=passed,cases=results,counts=dict(Counter(r['arm'] for r in results)),
              tolerance=NUM,legal_final_traces=288,tests=['full C2','same W37 shortlist','invalid index/EOS',
              'empty/no-op','lane isolation','parallel and incremental versus dense'])
    (ROOT/'raw/cpu-kv-validation.json').write_text(json.dumps(data,indent=2)+'\n')
    if not passed:
        raise SystemExit('CPU KV gate failed')


if __name__=='__main__':
    main()
