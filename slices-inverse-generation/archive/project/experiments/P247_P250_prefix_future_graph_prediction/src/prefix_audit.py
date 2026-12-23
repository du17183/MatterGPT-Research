"""Read frozen P195/I16. Certify causal PvG prefixes and probe held compositions."""
import csv
import gzip
import json
from pathlib import Path
from collections import Counter,defaultdict
from time import perf_counter

import networkx as nx
import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import torch

import campaign as frozen
from campaign import ar, as_words, C2, TOKENS, Prefix, Masks, CP, LABELS, WINDOW, key, sha, dump, read_rows, write_csv, composition
from gain179 import forest_form,subgroup,switch,neg
from gauge124 import wind_info
from common124 import split_edges
from edges123 import effective,parse_raw

ROOT=Path(__file__).resolve().parents[1]
E=ROOT.parent
A=ROOT/"P247_i16_reproduction_and_prefix_audit"
D=ROOT/"data"
H=E/"P225_P246_twenty_algorithm_discovery"
PHASES=("node","edge","endpoint","closure")
COUNTS=("edge_count","parallel_excess","self_images")
LABEL_NAMES=(*COUNTS,"finite_components","rank_max")
ZERO=(0,0,0)

def load(path):
    return json.loads(path.read_text())

def arr_edges(edges):
    return tuple((int(i),int(j),tuple(map(int,t))) for i,j,t in edges)

def graph(n,edges,exact=False):
    e=tuple(effective(edges))
    mult=Counter((u,v) for u,v,t in e)
    deg=[0]*n
    labels=nx.Graph()
    labels.add_nodes_from(range(n))
    for u,v,t in e:
        deg[u]+=1
        deg[v]+=1
        labels.add_edge(u,v)
    comps=tuple(nx.connected_components(labels))
    ranks=[]
    if exact and e:
        _,fast_comps,volts=forest_form(n,e)
        for component in comps:
            node={k:i for i,k in enumerate(sorted(component))}
            sub=[(node[u],node[v],t) for u,v,t in e if u in node]
            if not sub:
                ranks.append(0)
                continue
            x,t=split_edges(sub)
            p124=wind_info(x,t,len(node))
            p179=subgroup(tuple(volts[fast_comps[next(iter(component))]]))
            assert p124[2]==len(p179[0]),"cycle rank disagreement"
            assert tuple(p124[3])==p179[1],"Smith invariant disagreement"
            ranks.append(p124[2])
    out=[len(e),len(e)-len(mult),sum(u==v for u,v,t in e),len(comps),max(ranks,default=0)]
    desc=dict(degree=sorted(deg),component_sizes=sorted(map(len,comps)),
              multi_groups=sum(q>1 for q in mult.values()),finite_quotient=True)
    return out,desc

def parse(tokens, check=False):
    state=Prefix(C2)
    pm=Masks(C2)
    edges=[]
    locations={}
    for j,t in enumerate(tokens):
        allowed=pm.allowed_ids(state,WINDOW-j)
        if check and t not in allowed:
            raise ValueError((j,TOKENS[t],state.phase,state.n))
        previous=state.phase
        if t==ar.EOS:
            break
        word=TOKENS[t]
        state.append(word)
        if previous=="image" and state.phase=="edge":
            edges.append((state.u,state.v,tuple("-o+".index(c)-1 for c in word)))
        names=[]
        if state.phase=="atoms" and state.n:
            names.append("node")
        if state.phase=="edge" and len(edges)==1:
            names.append("edge")
        if state.phase=="second" and len(edges)>=1:
            names.append("endpoint")
        if state.phase=="edge" and ar.EOS in pm.allowed_ids(state,WINDOW-j-1):
            names.append("closure")
        for phase in names:
            if phase not in locations:
                iv,desc=graph(state.n,edges,exact=False)
                # Prefix rank is omitted deliberately. It is unnecessary for count heads.
                locations[phase]=dict(pos=j+1,causal_allowed_count=len(pm.allowed_ids(state,WINDOW-j-1)),
                     n=state.n,missing=state.n-state.coverage_bits.bit_count(), partial_edges=tuple(edges),
                     partial=iv[:4],partial_summaries=desc,parser_phase=state.phase,u=state.u if state.phase=="second" else None)
    return locations,tuple(edges)

def held(indices,source,limit,salt):
    seen=set()
    out=[]
    for i in sorted(indices,key=lambda j:key(salt,source[j]["id"])):
        c=composition(source[i]["atoms"])
        if c not in seen:
            seen.add(c)
            out.append(int(i))
        if len(out)==limit:
            break
    assert len(out)==limit
    return out

def certify(rows,indices):
    records={}
    tokens={}
    count=0
    negative=0
    for k,i in enumerate(indices):
        r=rows[i]
        e=arr_edges(r["raw_edges"])
        text=as_words((),r["atoms"],e)
        s=[ar.rng_vocab[w] for w in text]+[ar.EOS]
        loc,recovered=parse(s,check=True)
        reconstructed_string=parse_raw(" ".join(text))
        assert tuple(reconstructed_string[0])==tuple(r["atoms"]) and tuple(reconstructed_string[1])==e and recovered==e
        n=len(r["atoms"])
        full,desc=graph(n,e,True)
        for p in loc.values():
            assert all(0<=a<=b for a,b in zip(p["partial"][:3],full[:3],strict=True))
        if k<96:
            rng=np.random.default_rng(int(key("p247 gauge",r["id"])[:15],16))
            order=rng.permutation(n)
            potential=[tuple(x) for x in rng.integers(-2,3,size=(n,3)).tolist()]
            U=np.array([[1,1,0],[0,0,1],[0,1,0]],int)
            moved=[]
            for a,b,t in switch(e,potential):
                moved.append((int(order[b]),int(order[a]),neg(tuple(np.asarray(t)@U))))
            perm=tuple(moved[j] for j in rng.permutation(len(moved)))
            v2,d2=graph(n,perm,True)
            assert (v2,d2)==(full,desc)
            negative+=Counter(t for u,v,t in e)!=Counter(t for u,v,t in perm)
            count+=1
        records[i]=dict(loc=loc,full=full,extra=desc)
        tokens[i]=s
    return records,tokens,count,negative

def vectorize(r,info,rec,full_tokens,prop,hidden):
    loc=info
    prefix=full_tokens[:loc["pos"]]
    assert loc["pos"]<len(full_tokens)
    elem=Counter(ar.rng_vocab[a] for a in r["atoms"])
    comp=np.zeros(len(TOKENS)+1,np.float64)
    for index,n in elem.items():
        comp[index]=n/len(r["atoms"])
    comp[-1]=len(r["atoms"])/20
    basic=np.r_[comp,prop]
    bag=np.bincount(prefix,minlength=len(TOKENS))/max(1,len(prefix))
    p=np.r_[basic,loc["pos"]/WINDOW,loc["n"]/20.,bag]
    ds=loc["partial_summaries"]
    deg=ds["degree"]
    c=np.r_[p,loc["missing"]/20.,loc["partial"],loc["causal_allowed_count"]/len(TOKENS),
            np.mean(deg),max(deg),ds["multi_groups"],loc["u"] if loc["u"] is not None else -1.]
    return comp,basic,p,np.r_[p,hidden],np.r_[c,hidden],c

def features(rows,info,tokens,properties,ids,split,model,tap,manifest,ledger):
    pack=[]
    mismatch=0.
    for batch in range(0,len(ids),12):
        idx=ids[batch:batch+12]
        n=max(len(tokens[i]) for i in idx)
        x=torch.tensor([[ar.BOS,*tokens[i][:-1],*([ar.EOS]*(n-len(tokens[i])))] for i in idx])
        p=torch.tensor(properties[idx],dtype=torch.float32)
        model(x,prop=p,sym=p.new_zeros((len(p),7)))
        h=tap.pop()
        for row,i in enumerate(idx):
            r=rows[i]
            rec=info[i]
            for phase,z in rec["loc"].items():
                pos=z["pos"]
                vector=h[row,pos+1].numpy()
                if batch<36:
                    one=x[row:row+1,:pos+1]
                    model(one,prop=p[row:row+1],sym=p.new_zeros((1,7)))
                    diff=float((tap.pop()[0,-1]-h[row,pos+1]).abs().max())
                    mismatch=max(mismatch,diff)
                ff=vectorize(r,z,rec,tokens[i],properties[i],vector)
                pack.append((i,phase,ff,rec["full"],rec["full"][:3]-np.asarray(z["partial"][:3])))
                manifest.append(dict(split=split,structure_id=r["id"],row_index=i,
                       composition=r["composition"],cif_sha=r["CIF_sha"],sequence_id=key(tokens[i]),source_tuple=r["tuple_sha"],
                       prefix_sha=key(tokens[i][:pos]),prefix_position=pos,semantic_phase=phase,
                       normalized_condition=properties[i].tolist(),c2_phase=z["parser_phase"],
                       partial_graph=z["partial_edges"],prefix_tokens=tokens[i][:pos],
                       known_nodes=z["n"],uncovered=z["missing"],legal_token_size=z["causal_allowed_count"],
                       complete_labels=rec["full"],partial_labels=z["partial"],roles="CIF source labels and frozen C2"))
            ledger.append(dict(split=split,id=r["id"],composition=r["composition"],nodes=len(r["atoms"]),
                source_length=len(tokens[i]),e=properties[i,0],gap=properties[i,1],available_phases=list(rec["loc"]),
                degree_hist=dict(Counter(rec["extra"]["degree"])),**dict(zip(LABEL_NAMES,rec["full"],strict=True))))
    return pack,mismatch

def permutation(v,pool_salt):
    # Retain phase, known compositional size bin and gap class, plus singleton handling.
    groups=defaultdict(list)
    sub=np.stack([q[2][1] for q in v])
    for i,q in enumerate(v):
        n=round(sub[i,-3]*20)
        groups[(n//4,sub[i,-1]>0)].append(i)
    perm=np.arange(len(v))
    for ii in groups.values():
        p=sorted(ii,key=lambda i:key(pool_salt,v[i][0]))
        perm[p]=p[1:]+p[:1]
    return perm,int((perm==np.arange(len(v))).sum())

def holm(tests):
    high=0.
    for k,v in enumerate(sorted(tests,key=lambda z:z["p"])):
        high=max(high,min(1.,(len(tests)-k)*v["p"]))
        v["holm"]=high
        v["passes"]=bool(v["rel_gain"]>=.05 and v["lo"]>0 and high<=.05)

def probe(train,dev):
    prediction=[]
    summary=[]
    control=[]
    by={}
    for phase in PHASES:
        tr=[a for a in train if a[1]==phase]
        va=[a for a in dev if a[1]==phase]
        tx=[np.stack(z) for z in zip(*(a[2] for a in tr))]
        vx=[np.stack(z) for z in zip(*(a[2] for a in va))]
        tshuf,t_single=permutation(tr,"p247 shuffle train")
        vshuf,v_single=permutation(va,"p247 shuffle validation")
        tx.extend([np.column_stack((tx[5],tx[4][tshuf,-96:]))])
        vx.extend([np.column_stack((vx[5],vx[4][vshuf,-96:]))])
        ty=np.asarray([q[3] for q in tr])
        vy=np.asarray([q[3] for q in va])
        for it,(p,q) in enumerate(zip(tx,vx,strict=True)):
            tag=["P0","P1","P2","P3","P4","P6","P5"][it]
            pred=make_pipeline(StandardScaler(),Ridge(alpha=25)).fit(p,ty).predict(q)
            by[phase,tag]={r[0]:np.abs(z-p) for r,z,p in zip(va,vy,pred,strict=True)}
            for lab in range(5):
                summary.append(dict(phase=phase,method=tag,label=LABEL_NAMES[lab],n_fit=len(tr),n_eval=len(va),
                  target_mae=float(np.abs(vy[:,lab]-pred[:,lab]).mean()),target_variance=float(vy[:,lab].var()),
                  shuffle_singleton_train=t_single if tag=="P5" else 0,shuffle_singleton_dev=v_single if tag=="P5" else 0))
            prediction.extend(dict(index=a[0],phase=phase,method=tag,label=v.tolist(),pred=m.tolist()) for a,v,m in zip(va,vy,pred,strict=True))
    rng=np.random.default_rng(247250)
    for ca,co in (("P3","P2"),("P4","P0"),("P4","P5"),("P4","P6")):
        grouped=defaultdict(list)
        for phase in PHASES[:3]:
            for i,z in by[phase,ca].items():
                grouped[i].append((by[phase,co][i],z))
        arr=np.asarray([np.mean(grouped[i],axis=0) for i in sorted(grouped)])
        for j,lab in enumerate(LABEL_NAMES):
            a=arr[:,0,j]; b=arr[:,1,j]
            d=a-b
            B=rng.integers(0,len(d),size=(20000,len(d)))
            ci=np.quantile(d[B].mean(-1),[.025,.975]).tolist()
            p=float((1+(np.mean(d*(2*rng.integers(0,2,size=B.shape,dtype=np.int8)-1),axis=1)>=d.mean()-1e-12).sum())/20001)
            control.append(dict(candidate=ca,reference=co,label=lab,paired_n=len(d),
                maebase=float(a.mean()),maenew=float(b.mean()),diff=float(d.mean()),
                rel_gain=float(d.mean()/a.mean()) if a.mean()>0 else 0.,lo=ci[0],hi=ci[1],p=p,holm=None,passes=False))
    holm([q for q in control if q["label"] in COUNTS and q["candidate"]=="P4" and q["reference"] in ("P5","P6")])
    qualified=[l for l in COUNTS if sum(r["passes"] for r in control if r["label"]==l)==2]
    write_csv(A/"P247_Future_Invariant_Predictability.csv",summary)
    write_csv(A/"P247_Composition_Control_Results.csv",control)
    dump(A/"held_probe_vectors.json",prediction)
    return qualified

def historical_endpoints():
    counts=Counter()
    observations=[]
    for z in ("discovery","i16/discovery"):
        parent=H/"data"/z
        raw=[json.loads(l) for l in (parent/"raw.jsonl").open()]
        ep={r["row_id"]:r["geometry"] for r in load(parent/"evaluation/work/endpoint_records.json")}
        assert len(raw)==len(ep)
        counts.update({z:len(raw)})
        for r in raw:
            try:
                sy,e,_=parse_raw(r["raw_slices"])
                g,_=graph(len(sy),e,False)
                info=dict(zip(LABEL_NAMES[:3],g[:3],strict=True))
                failure=""
            except (ValueError,StopIteration,IndexError):
                info=dict.fromkeys(COUNTS)
                failure="NO_PARSEABLE_COMPLETED_TRIPLES"
            observations.append(dict(id=r["row_id"], arm=r["arm"],target=r["target_id"],
                       cif_reasonable_geometry=bool(ep[r["row_id"]]["valid"]),status=ep[r["row_id"]]["status"],
                       parse_failure=failure,**info))
    write_csv(A/"historical_generated_graph_quality.csv",observations)
    return dict(counts=counts,parsing=sum(not r["parse_failure"] for r in observations),
                correlation_scope="descriptive; unsuccessful parser and missing outcomes retained")

def run():
    start=perf_counter()
    assert sha(ROOT/"prereg.md")==Path(ROOT/"prereg.sha256").read_text().split()[0]
    frozen.check_locks()
    torch.set_num_threads(4)
    labels=np.load(LABELS)
    y=labels["y"]
    properties=(y-labels["loc"])/labels["scale"]
    r=list(read_rows())
    tr=held(labels["Train"],r,768,"P247 train CPU probes")
    va=held(labels["Validation"],r,384,"P247 validation CPU probes")
    assert not {composition(r[i]["atoms"]) for i in tr}&{composition(r[i]["atoms"]) for i in va}
    assert not {r[i]["CIF_sha"] for i in tr}&{r[i]["CIF_sha"] for i in va}
    info,tokens,transformed,no_raw_hist=certify(r,tr+va)
    model=ar.load(CP,"cpu")
    taps=[]
    hook=model.ln_f.register_forward_hook(lambda m,x,out:taps.append(out))
    manifest=[]
    indep=[]
    with torch.inference_mode():
        ft,et=features(r,info,tokens,properties,tr,"Train",model,taps,manifest,indep)
        fv,ev=features(r,info,tokens,properties,va,"Validation",model,taps,manifest,indep)
    hook.remove()
    assert max(et,ev)<3e-5
    write_csv(A/"P247_Prefix_Dataset_Manifest.csv",manifest)
    write_csv(A/"structure_invariants.csv",indep)
    dump(D/"probe_panel_indices.json",dict(train=tr,validation=va))
    gate=probe(ft,fv)
    historical=historical_endpoints()
    dump(A/"p247_receipt.json",dict(passes=bool(gate),passing_labels=gate,structures=len(tr+va),prefixes=len(manifest),
          phase_support={"/".join(k):v for k,v in Counter((q["split"],q["semantic_phase"]) for q in manifest).items()},
          official_p124_rank_crosschecks=len(tr+va),gauge_cases=transformed,noninvariant_raw_hist_cases=no_raw_hist,
          causal_truncation_max_error=max(et,ev),historical=historical,seconds=perf_counter()-start))
    print("P247",gate,len(manifest),perf_counter()-start,flush=True)

if __name__=="__main__":
    run()
