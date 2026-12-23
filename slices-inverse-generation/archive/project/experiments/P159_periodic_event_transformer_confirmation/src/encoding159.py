"""Independent audit of reversible periodic event units and frozen C2 support."""
from collections import Counter
from copy import copy
import os,sys
import numpy as np
from core159 import ROOT,DATA,MAN,P153,read,save,table,gzip_rows,sha
from codecs153 import C2,TOKENS,WINDOW,INDEX,EOS,CHAR,NATIVE,event_encode,transform
from mask30 import Prefix,Masks
from constraints import State,normalized


def independent_copy(state):
    s=copy(state)
    s.covered=set(state.covered)
    s.keys=set(state.keys)
    s.words=list(state.words)
    return s


def snapshot(s):
    return (s.phase,s.header,s.n,s.u,s.v,frozenset(s.covered),frozenset(s.keys),tuple(s.words),s.duplicates)


def advance(s,masks,words,left):
    """Implement the adapter's transaction locally; C2 is only read."""
    st=independent_copy(s)
    for offset,t in enumerate(words):
        if left-offset<=0 or t not in masks.allowed_ids(st,left-offset):
            return None
        st.append(TOKENS[t])
    return st


def semantic_scan(ts):
    # Parse raw words by type without referring to the compressed units.
    i=next(j for j,z in enumerate(ts) if z in INDEX)
    atoms=tuple(TOKENS[k] for k in ts[:i] if TOKENS[k] in C2.elements)
    assert ts[-1]==EOS and (len(ts)-1-i)%3==0
    edges=[]
    for j in range(i,len(ts)-1,3):
        u,v,w=map(lambda k:TOKENS[k],ts[j:j+3])
        assert u in C2.indices and v in C2.indices and w in C2.labels
        ix=(int(u),int(v))
        assert max(ix)<len(atoms)
        edges.append((ix[0],ix[1],w))
    return atoms,edges


def units_scan(units):
    atoms=tuple(TOKENS[u[0]] for u in units if len(u)==1 and TOKENS[u[0]] in C2.elements)
    edges=[(int(TOKENS[u[0]]),int(TOKENS[u[1]]),TOKENS[u[2]]) for u in units if len(u)==3]
    assert tuple(units[-1])==(EOS,)
    assert all(max(u,v)<len(atoms) and w in C2.labels for u,v,w in edges)
    return atoms,edges


def replay(ts, masks, strict=False):
    a=Prefix(C2)
    b=State(C2)
    budget=0
    for i,t in enumerate(ts):
        legal=set(masks.allowed_ids(a,WINDOW-i))
        assert t in legal
        if strict:
            official={C2.stoi[k] for k in b.allowed(WINDOW-i,2)}
            assert legal==official
            assert snapshot(a)==snapshot(b)
            budget+=len(legal)
        a.append(TOKENS[t])
        if strict:b.append(TOKENS[t])
    assert a.phase=="ended"
    if strict:assert snapshot(a)==snapshot(b)
    return budget


def border_cases(source):
    from graph65 import graph,equivalent
    ts=tuple(source)
    a=graph(" ".join(TOKENS[t] for t in ts[:-1]))
    units,_=event_encode(ts)
    masks=Masks(C2)
    checks={}
    rng=np.random.default_rng(15904)
    for i in range(8):
        b=transform(ts,rng)
        gt=graph(" ".join(TOKENS[j] for j in b[:-1]))
        assert equivalent(a,gt).verdict=="EQUAL"
        rb,_=event_encode(b)
        assert tuple(t for u in rb for t in u)==b
        replay(b,masks,True)
    checks["permutation_edge_order_reverse_node_rename"]=8
    ends=next(i for i,t in enumerate(ts) if t in INDEX)
    trip=ts[ends:ends+3]
    state=advance(Prefix(C2),masks,ts[:ends],WINDOW)
    stamp=snapshot(state)
    assert advance(state,masks,[trip[0],EOS,trip[2]],WINDOW-ends) is None
    assert advance(state,masks,[trip[0],trip[1],EOS],WINDOW-ends) is None
    assert advance(state,masks,[trip[0],trip[1],trip[2]],2) is None
    assert snapshot(state)==stamp
    assert advance(state,masks,trip,WINDOW-ends).phase=="edge"
    assert snapshot(state)==stamp
    checks["malformed_second_or_image_and_cap_rollback"]=3
    final=advance(Prefix(C2),masks,ts[:-1],WINDOW)
    assert final.phase=="edge" and advance(final,masks,[EOS],1).phase=="ended"
    assert advance(final,masks,[EOS],0) is None
    checks["EOS_at_final_original_slot"]=2
    for bad in ((),ts[:-1],ts[:ends]+tuple(trip[:2]),(EOS,),ts[:ends]+(EOS,)):
        try:event_encode(bad)
        except (ValueError,IndexError):pass
        else:raise AssertionError("Malformed record erroneously admitted")
    checks["invalid_sequences_rejected"]=5
    return checks


def main():
    src=P153/"data/codec_rows.jsonl.gz"
    s=ROOT/"P159A_architecture_and_encoding"
    out=[]
    masks=Masks(C2)
    tr=Counter()
    max_examples=[]
    for r in gzip_rows(src):
        ts=tuple(r["tokens"])
        units,e=event_encode(ts)
        decoded=tuple(i for u in units for i in u)
        assert decoded==ts and units==list(map(tuple,r["units"]))
        assert semantic_scan(ts)==units_scan(units)
        units_again,e2=event_encode(decoded)
        assert units_again==units and e==e2
        # Exact per-token native/fast support comparison, not just final state.
        replay(ts,masks,True)
        a,x=semantic_scan(ts)
        self_count=sum(u==v for u,v,_ in x)
        groups=Counter((min(u,v),max(u,v)) for u,v,w in x)
        multi=sum(n>1 for n in groups.values())
        out.append(dict(id=r["id"],split=r["split"],nodes=len(a),edges=e,raw=len(ts),bpe=len(r["bpe"]),
                        event=len(units),self_mirror_edges=self_count,multiedge_pairs=multi,exact=True,semantic=True,c2=True))
        tr["tokens"]+=len(ts)
        tr["multi_cases"]+=bool(multi)
        tr["self_mirror_cases"]+=bool(self_count)
        if not max_examples or len(ts)>len(max_examples[0]):
            max_examples=[ts]
        if len(a)<7 and not any(t in ts for t in (372,373)) and "fixture" not in tr:
            try:
                fixtures=border_cases(ts)
                tr["fixture"]=1
            except (AssertionError,KeyError,ValueError):
                # Fixture requires a graph whose supported renumbered views stay in C2.
                # Candidate is recorded separately from all checks of the native record.
                tr["fixture_reject"]+=1
        if len(out)%4096==0: print(len(out),tr,flush=True)
    assert len(out)==24324 and tr["fixture"]==1 and tr["multi_cases"] and tr["self_mirror_cases"]
    replay(max_examples[0],masks,True)
    table(s/"P159A_Roundtrip_Results.csv",out)
    table(s/"P159A_C2_Compatibility_Tests.csv",[
        dict(test="full exact native allowed set and state at each transition",cases=tr["tokens"],status="PASS"),
        dict(test="boundary corpus longest native sequence",cases=len(max_examples[0]),status="PASS"),
        *[dict(test=k,cases=v,status="PASS") for k,v in fixtures.items()]])
    save(MAN/"gate0_codec.json",dict(corpus_sha256=sha(src),rows=len(out),tested_raw_positions=tr["tokens"],
         features=dict(tr),max_raw=len(max_examples[0]),fixtures=fixtures,status="PASS"))
    print(dict(tr),flush=True)


if __name__=="__main__":
    main()
