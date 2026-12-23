"""Real periodic-graph and decoder pressure probes for candidates 14 through 17."""
from collections import Counter, defaultdict
import csv
import itertools
import json
import re
from time import perf_counter

import numpy as np
import torch


def write(path,rows):
    if not rows:
        return
    with path.open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def graph(words):
    j=next(i for i,t in enumerate(words) if t.isdecimal())
    chunks=words[j:]
    if len(chunks)%3:
        raise ValueError("incomplete edge")
    return j,[(int(a),int(b),tuple({"o":0,"+":1,"-":-1}[s] for s in c)) for a,b,c in zip(chunks[::3],chunks[1::3],chunks[2::3])]


def tree_cycles(edges):
    nodes=1+max(max(u,v) for u,v,_ in edges)
    root=list(range(nodes))
    forest=defaultdict(list)
    tree=set()
    def find(x):
        while root[x]!=x:
            x=root[x]
        return x
    for k,(u,v,z) in enumerate(edges):
        a,b=find(u),find(v)
        if a!=b:
            root[a]=b
            forest[u].append((v,z))
            forest[v].append((u,tuple(-q for q in z)))
            tree.add(k)
    g={}
    for v in range(nodes):
        if v in g:
            continue
        g[v]=(0,0,0)
        work=[v]
        while work:
            h=work.pop()
            for k,t in forest[h]:
                if k not in g:
                    g[k]=tuple(r+s for r,s in zip(g[h],t))
                    work.append(k)
    cycles={k:tuple(du+zv-dv for du,zv,dv in zip(g[u],z,g[v]))
            for k,(u,v,z) in enumerate(edges) if k not in tree}
    return cycles, len({find(x) for x in range(nodes)})


def periodic_rank(vectors):
    def cross(a,b):
        return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    first=None
    normal=None
    for v in vectors:
        if v==(0,0,0):
            continue
        if first is None:
            first=v
        elif normal is None:
            c=cross(first,v)
            if c!=(0,0,0):
                normal=c
        elif sum(a*b for a,b in zip(v,normal)):
            return 3
    return 2 if normal else 1 if first else 0


def accepted_by_c2(words,Prefix,grammar,masker):
    state=Prefix(grammar)
    for i,token in enumerate([*words,"<"]):
        if grammar.stoi[token] not in masker.allowed_ids(state,415-i):
            return False
        state.append(token)
    return True


def run(model,device,source,roster,systems,grammar,masker,Prefix,filtered,draw,output,seed):
    rng=np.random.default_rng(seed)
    samples=[job for p in sorted(source.glob("pool_*.json")) for job in json.loads(p.read_bytes())["requests"]]
    # 14. Verify explicit depth changes at true conditions and complete matching prefixes.
    depth=[]
    with torch.inference_mode():
        index=np.linspace(0,len(samples)-1,min(30,len(samples))).astype(int)
        for count in index:
            item=samples[count]
            words=item["slices"].split()
            target=roster[item["target_id"]]
            for skip in (0,1,2):
                left=[0.,0.]
                for cut in (32,75,len(words)-1):
                    if not 0<cut<=len(words):
                        continue
                    prefix=Prefix(grammar)
                    for word in words[:cut]:
                        prefix.append(word)
                    ids=masker.allowed_ids(prefix,415-cut)
                    if not ids:
                        continue
                    x=torch.tensor([[grammar.stoi[">"]]+[grammar.stoi[w] for w in words[:cut]]],device=device)
                    e=torch.tensor([[target["property"]]],device=device,dtype=torch.float32)
                    s=torch.eye(7,device=device)[[systems.index(target["phase"])]]
                    tok=model.tok_emb(x)+model.pos_emb[:,:x.size(1)]+model.type_emb(torch.ones_like(x))
                    wh=torch.zeros((1,1),device=device,dtype=torch.long)
                    h=torch.cat((model.prop_nn(e.unsqueeze(1))+model.type_emb(wh),tok),dim=1)
                    g=torch.cat((model.sym_nn(s).unsqueeze(1)+model.type_emb(wh+2),tok),dim=1)
                    for layer in model.blocks_1:
                        h,_=layer(h)
                    trace=[g]
                    for layer in model.blocks_2:
                        g,_=layer(g)
                        trace.append(g)
                    g_end,g_early=trace[-1],trace[-1-skip]
                    masked=torch.full((1,len(grammar.stoi)),-torch.inf,device=device)
                    probabilities=[]
                    logits=[]
                    for chosen in (g_end,g_early):
                        z=model.head(model.ln_f(model.linear(torch.cat((h[:,-1:],chosen[:,-1:]),dim=-1))))[:,0]
                        m=masked.clone()
                        m[:,list(ids)]=z[:,list(ids)]
                        logits.append(m)
                        probabilities.append(torch.softmax(filtered(m/.9,50,.9),dim=-1))
                    u=torch.tensor([rng.random()],device=device,dtype=torch.float64)
                    chosen=[int(draw(prob,u)[0]) for prob in probabilities]
                    depth.append(dict(case=item["request_id"],width=cut+1,skipped_last_symmetry_layers=skip,
                                      valid=len(ids),greedy_same=bool(logits[0].argmax()==logits[1].argmax()),
                                      sampled_same=(chosen[0]==chosen[1]),
                                      total_variation=float((probabilities[0]-probabilities[1]).abs().sum()/2)))
    write(output/"014_depth.csv",depth)
    forced=[]
    native=[]
    for item in samples:
        if item["status"]!="EOS":
            continue
        words=item["slices"].split()
        st=Prefix(grammar)
        prompt=next(i for i,t in enumerate(words) if t.isdecimal())+1
        runs=[]
        size=0
        n=0
        for i,token in enumerate([*words,"<"]):
            allowed=masker.allowed_ids(st,415-i)
            tid=grammar.stoi[token]
            if tid not in allowed:
                raise AssertionError((item["request_id"],i,token,"frozen C2 replay mismatch"))
            if i>=prompt:
                n+=1
                if len(allowed)==1:
                    size+=1
                elif size:
                    runs.append(size)
                    size=0
            st.append(token)
        if size:
            runs.append(size)
        forced.append(dict(case=item["request_id"],native=item["native_parse"],decisions=n,forced=sum(runs),
                           span_count=len(runs),max_span=max(runs,default=0),compaction_oracle_savings=sum(t-1 for t in runs)))
        if not item["native_parse"]:
            native.append(item)
    write(output/"015_forced.csv",forced)
    variants=tuple(itertools.product((-1,0,1),repeat=3))
    audit=[]
    repaired=[]
    for item in native:
        words=item["slices"].split()
        j,edges=graph(words)
        cycles,components=tree_cycles(edges)
        rank=periodic_rank(cycles.values())
        feasible=[]
        for ed,v0 in cycles.items():
            old=edges[ed][2]
            u,v,_=edges[ed]
            for z in variants:
                if z==old or (u==v and z==(0,0,0)):
                    continue
                candidate=tuple(a+b-c for a,b,c in zip(v0,z,old))
                rk=periodic_rank(x if k!=ed else candidate for k,x in cycles.items())
                feasible.append((ed,z,rk))
        context=[]
        for mode in ("shuffled_shift","rank_guided"):
            rest=list(feasible)
            if mode=="shuffled_shift":
                rng.shuffle(rest)
            else:
                rest.sort(key=lambda r:(-r[2],sum(abs(a-b) for a,b in zip(r[1],edges[r[0]][2])),r))
            tests=0
            accepted=0
            start=perf_counter()
            for ed,z,rk in rest[:30]:
                new=words.copy()
                new[j+3*ed+2]="".join({-1:"-",0:"o",1:"+"}[c] for c in z)
                if not accepted_by_c2(new,Prefix,grammar,masker):
                    continue
                tests+=1
                text=" ".join(new)
                if grammar.native(text):
                    accepted+=1
                    repaired.append(dict(request_id=item["request_id"]+"."+mode,slices=text,
                                         native_parse=True,status="EOS",case=item["request_id"],
                                         repair_mode=mode,parent_rank=rank,
                                         target_id=item["target_id"],target_composition=item["target_composition"]))
                    break
                if tests==8:
                    break
            context.append(dict(case=item["request_id"],status=item["status"],original_c2_eos=True,
                                components=components,rank=rank,replacement_slots=len(cycles),
                                mode=mode,attempts=tests,rescued=accepted,wall_s=perf_counter()-start))
        audit.extend(context)
    write(output/"016-017_physical_graph.csv",audit)
    (output/"repair_candidates.json").write_text(json.dumps(repaired,indent=2)+"\n")
    (output/"scope.json").write_text(json.dumps(dict(samples=len(samples),c2_eos=len(forced),
        native_invalid=len(native),forced_run_contract="exact recorded requests; skipped-forward upper bound before costs",
        probe_16_17="one non-tree shift, fixed adjacency and chemistry, original C2 and native proof; not a CIF claim",
        probe_14="prefix decisions, not trained confidence exits or full continuation"),indent=2)+"\n")
