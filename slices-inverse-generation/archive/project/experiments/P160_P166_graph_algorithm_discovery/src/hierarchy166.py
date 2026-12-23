"""Learn discrete periodic motifs with typed ports and audit small graph separators."""
from collections import Counter, defaultdict
from itertools import combinations, permutations
from time import perf_counter
import random

import networkx as nx
from core166 import *
from periodic166 import parse, Graph
from voltage_graph import neg, add, sub
from codecs153 import TOKENS, C2, WINDOW
from mask30 import Prefix, Masks

OUT=next(ROOT.glob("P162_N15_*"))
MODE=("nonperiodic_root_freq","periodic_freq","periodic_mdl")
N_RULES=128
MASK=Masks(C2)

def edge_key(e):
    a,b,t=e
    return min(e,(b,a,neg(t)))

def unique_g(e):
    """Multiset with original reverse-equivalent duplicates counted."""
    return Counter(map(edge_key,e))

def parts(row):
    return parse([TOKENS[i] for i in row["tokens"]])

def evaluate_repaired_words(h,s,edges):
    letters=lambda t:"".join("-o+"[x+1] for x in t)
    tokens=[*h,*s,*[x for u,v,t in edges for x in (str(u),str(v),letters(t))],"<"]
    if any(x not in C2.stoi for x in tokens):
        return False
    s=Prefix(C2)
    for j,x in enumerate(tokens):
        if C2.stoi[x] not in MASK.allowed_ids(s,WINDOW-j):
            return False
        s.append(x)
    return s.phase=="ended"

def triangles(sym,edges):
    pairs=defaultdict(list)
    graph=nx.Graph()
    for u,v,e in sorted(map(edge_key,edges)):
        if u==v:
            continue
        pairs[u,v].append(e)
        graph.add_edge(u,v)
    def uv(i,j):
        return pairs[i,j][0] if i<j else neg(pairs[j,i][0])
    res=[]
    for u in sorted(graph):
        for v in sorted(i for i in graph[u] if i>u):
            for w in sorted(i for i in graph[u] if i>v and i in graph[v]):
                ring=[]
                for a,b,c in permutations((u,v,w)):
                    t,s=uv(a,b),uv(b,c)
                    gain=sub(add(t,s),uv(a,c))
                    ring.append(((sym[a],sym[b],sym[c],gain),(a,b,c),t,s))
                item=min(ring)
                k,(a,b,c),t,s=item
                valid_edges=[edge_key(e) for e in ((a,b,t),(b,c,s),(a,c,sub(add(t,s),k[-1])))]
                assert len(set(valid_edges))==3
                res.append((k,(a,b,c),t,s,tuple(valid_edges)))
    return res

def apply(sym,edges,part,d,mode):
    counts=unique_g(edges)
    eligible=[]
    for k,ports,t,s,raw in part:
        rep=k[:3] if mode==MODE[0] else k
        if rep in d:
            eligible.append((d[rep],k,ports,t,s,raw))
    emitted=[]
    for _,k,ports,t,s,raw in sorted(eligible):
        if all(counts[e]>0 for e in raw):
            for e in raw:
                counts[e]-=1
            emitted.append((k,ports,t,s))
    decoded=list(counts.elements())
    for k,(u,v,w),t,s in emitted:
        assert tuple(sym[i] for i in (u,v,w))==k[:3]
        e=(u,w,sub(add(t,s),k[-1]))
        assert all(-1<=q<=1 for q in e[-1])
        decoded.extend([edge_key((u,v,t)),edge_key((v,w,s)),edge_key(e)])
    assert unique_g(decoded)==unique_g(edges)
    return len(emitted),decoded

def grammar():
    t=perf_counter()
    train,va=training_rows()
    freq=Counter()
    plain=Counter()
    docs=Counter()
    for index,r in enumerate(train):
        _,s,e,_=parts(r)
        tri=triangles(s,e)
        keys=[a[0] for a in tri]
        freq.update(keys);plain.update(x[:3] for x in keys);docs.update(set(keys))
        if (index+1)%4096==0:
            print("N15 training graphs",index+1,flush=True)
    def best(counter,score):
        return {x:i for i,x in enumerate(sorted(counter,key=lambda k:(-score(k),k))[:N_RULES])}
    limits={MODE[0]:best(plain,plain.get),MODE[1]:best(freq,freq.get),
            MODE[2]:best(freq,lambda k:3*docs[k]-7)}
    save(OUT/"N15_Train_Only_Rule_Dictionaries.json",{
        k:[dict(rank=idx,template=x,n=freq[x] if len(x)==4 else plain[x],documents=docs[x] if len(x)==4 else None)
           for x,idx in y.items()] for k,y in limits.items()})
    rows=[]
    for r in va:
        h,s,e,_=parts(r)
        tri=triangles(s,e)
        count_n=len(e)
        fixed=len(h)+len(s)+count_n+1
        assert fixed==len(r["units"])
        for mode,lex in limits.items():
            m,dec=apply(s,e,tri,lex,mode)
            ok=evaluate_repaired_words(h,s,dec)
            assert ok
            events=fixed-2*m
            cost=len(h)+len(s)+1+3*(count_n-3*m)+(7 if mode==MODE[0] else 6)*m
            rows.append(dict(row=r["id"],composition=r["comp"],mode=mode,triangles=len(tri),
                covered=m,original_edges=count_n,bpe_units=len(r["bpe"]),fixed_event_units=fixed,grammar_units=events,
                side_and_unit_fields=cost,raw_words=len(r["tokens"]),exact_multiset=True,frozen_c2=ok))
    table(OUT/"N15_Heldout_Production_Coverage.csv",rows)
    result={}
    for mode in MODE:
        rr=[r for r in rows if r["mode"]==mode]
        ag=lambda k:sum(r[k] for r in rr)
        result[mode]=dict(coverage=sum(r["covered"]>0 for r in rr),rules=len(limits[mode]),fixed=ag("fixed_event_units"),
            bpe=ag("bpe_units"),new=ag("grammar_units"),ordinary_field_units=ag("raw_words"),new_field_units=ag("side_and_unit_fields"),
            dictionary_scalar_fields=7*len(limits[mode]),event_reduction=1-ag("grammar_units")/ag("fixed_event_units"),
            raw_word_reduction=1-ag("side_and_unit_fields")/ag("raw_words"))
    return dict(elapsed_s=perf_counter()-t,train=len(train),valid=len(va),templates=len(freq),methods=result)

def separate(n,g,edges,max_k=2):
    limits=(n+2)//3, 2*n//3
    def evaluate(bound):
        seen=g.copy();seen.remove_nodes_from(bound)
        c=[frozenset(s) for s in nx.connected_components(seen)]
        if len(c)<2:
            return None
        sums={0:0}
        for i,block in enumerate(c):
            sums.update({total+len(block):mask|(1<<i) for total,mask in list(sums.items()) if total+len(block) not in sums})
        n0=n-len(bound)
        balance=min((max(k,n0-k),-min(k,n0-k),m) for k,m in sums.items() if k and k<n0)
        side=balance[0]
        incident=sum(x in bound or y in bound for x,y,_ in edges)
        return side,incident,bound,balance[2],c
    for k in range(1,max_k+1):
        good=[]
        for v in combinations(range(n),k):
            result=evaluate(v)
            if result is not None:
                good.append(result)
        x=min(good,key=lambda a:a[:3]) if good else None
        if x and any(y[0]<=limits[1] and y[1]<=.30*len(edges) for y in good):
            return min((y for y in good if y[0]<=limits[1] and y[1]<=.30*len(edges)),key=lambda a:a[:3]),True
        if k==max_k:
            return x,False
    return None,False

def decomposition():
    t=perf_counter()
    _,va=training_rows()
    rows=[]
    for r in va:
        _,s,e,_=parts(r)
        n=len(s)
        graph=nx.Graph()
        graph.add_nodes_from(range(n))
        graph.add_edges_from((v,w) for v,w,_ in e if v!=w)
        connected=nx.is_connected(graph)
        n_tw=nx.algorithms.approximation.treewidth_min_fill_in(graph)[0]
        rec=dict(id=r["id"],atoms=n,edges=len(e),connected=connected,components=nx.number_connected_components(graph),
                 articulation=len(list(nx.articulation_points(graph))),blocks=len(list(nx.biconnected_components(graph))),
                 treewidth_upper=n_tw,within_domain=connected and n>=6,passes=False,roundtrip=None)
        if rec["within_domain"]:
            x,ok=separate(n,graph,e)
            rec.update(passes=ok)
            if x:
                a,k,bound,select,blocks=x
                rec.update(separator_size=len(bound),largest_piece=a,incident_labels=k,incident_fraction=k/len(e))
                regions={v:(1 if select&(1<<j) else 2) for j,c in enumerate(blocks) for v in c}
                cache=defaultdict(list)
                for u,v,tv in e:
                    q=0 if u in bound or v in bound else regions[u]
                    if q and q!=regions[v]:
                        raise AssertionError("separator left a cross-component edge")
                    cache[q].append((u,v,tv))
                assert Counter(z for x in cache.values() for z in x)==Counter(e)
                rec["roundtrip"]=True
        rows.append(rec)
    table(OUT/"N16_Heldout_Separator_Audit.csv",rows)
    domain=[r for r in rows if r["within_domain"]]
    return dict(elapsed_s=perf_counter()-t,n=len(rows),connected=sum(r["connected"] for r in rows),
                n_gate_domain=len(domain),pass_gate=sum(r["passes"] for r in domain),roundtrips=sum(r["roundtrip"] is True for r in rows),
                mid_treewidth=sorted(r["treewidth_upper"] for r in rows)[len(rows)//2])

if __name__=="__main__":
    mode=sys.argv[1]
    result=(grammar if mode=="grammar" else decomposition)()
    save(DATA/("hierarchy_"+mode+".json"),result)
    print(result,flush=True)
