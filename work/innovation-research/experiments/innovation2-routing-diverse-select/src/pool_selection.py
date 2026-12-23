"""Inspect native-checked proposals before charging any B3 reconstruction slots."""
from collections import Counter
import json

from cost import predict
from diverse_subset import select

IMAGES = {"-":-1,"o":0,"+":1}


def subtract(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def span_rank(vectors):
    first = normal = None
    for w in vectors:
        if not any(w):
            continue
        if first is None:
            first=w
        elif normal is None:
            x,y,z=first
            a,b,c=w
            cross=(y*c-z*b,z*a-x*c,x*b-y*a)
            if any(cross):
                normal=cross
        elif sum(a*b for a,b in zip(w,normal,strict=True)):
            return 3
    return int(first is not None)+int(normal is not None)


def structure(words):
    """Return strict indexed periodic-edge identity and integer winding rank."""
    start=next((i for i,word in enumerate(words) if word.isdecimal()),len(words))
    head=tuple(words[:start])
    nodes=sum(t.isalpha() and t[0].isupper() and len(t)<=2 for t in head)
    tail=words[start:]
    if not nodes or not tail or len(tail)%3:
        return tuple(words),0,0
    edges=[]
    try:
        for a,b,v in zip(tail[::3],tail[1::3],tail[2::3],strict=True):
            x,y=int(a),int(b)
            if x<0 or y<0 or max(x,y)>=nodes or len(v)!=3:
                return tuple(words),0,0
            image=tuple(IMAGES[t] for t in v)
            reverse=tuple(-w for w in image)
            edges.append(min((x,y,image),(y,x,reverse)))
    except (ValueError,KeyError):
        return tuple(words),0,0
    adjacency=[[] for _ in range(nodes)]
    for x,y,w in edges:
        adjacency[x].append((y,w))
        adjacency[y].append((x,tuple(-t for t in w)))
    positions={}
    components=0
    for i in range(nodes):
        if i in positions:
            continue
        components+=1
        positions[i]=(0,0,0)
        work=[i]
        while work:
            x=work.pop()
            for y,v in adjacency[x]:
                if y not in positions:
                    positions[y]=tuple(a+b for a,b in zip(positions[x],v,strict=True))
                    work.append(y)
    winding=[subtract(v,subtract(positions[y],positions[x])) for x,y,v in edges]
    return (head,tuple(sorted(edges))),components,span_rank(winding)


def choose(rows,capacity,use_rank,use_graph,coefficients=None,diversity=False):
    evaluated=[]
    for i,row in enumerate(rows):
        key,components,rank=structure(row["slices"].split())
        qualifies=row["native_parse"] and components==1 and rank==3
        evaluated.append((i,key,components,rank,qualifies))
    if len(rows)==capacity:
        ordered=list(range(capacity))
    else:
        prior=list(evaluated)
        if coefficients is not None:
            prior.sort(key=lambda x:(predict(x[1],coefficients),x[0]))
        ordered=[]
        seen=set()
        for eligible in (True,False):
            for i,k,_,_,qualifies in prior:
                if (qualifies==eligible or not use_rank) and rows[i]["native_parse"] and (not use_graph or k not in seen):
                    if i in ordered:
                        continue
                    seen.add(k)
                    ordered.append(i)
        ordered.extend(i for i in range(len(rows)) if i not in ordered)
    selected=select(evaluated,rows,capacity) if diversity else ordered[:capacity]
    counts=Counter()
    results=[]
    signatures=set()
    for i,k,components,rank,qualified in evaluated:
        row=rows[i]
        counts["native_valid"]+=int(row["native_parse"])
        counts["topology_eligible"]+=int(qualified)
        counts["native_strict_graph_duplicates"]+=int(row["native_parse"] and k in signatures)
        if row["native_parse"]:
            signatures.add(k)
        results.append(dict(row,proposal_index=i,components=components,winding_rank=rank,eligible=qualified,
                            kept_slot=selected.index(i) if i in selected else None))
    return results,selected,dict(counts)


def publish(rows,stats,out,pool,mode,coefficients=None):
    proposals,selected,counts=choose(rows,3,mode!="native6",mode.endswith("g1") or mode in ("latency","diversity"),coefficients,mode=="diversity")
    routed=[]
    for slot,index in enumerate(selected):
        src=proposals[index]
        target=src["target_id"]
        routed.append(dict(src,proposal_request_id=src["request_id"],draw=slot,request_id=f"{target}-{slot}"))
    ledger=out/"proposal-ledger"
    ledger.mkdir(exist_ok=True)
    (ledger/f"{pool:03d}.json").write_text(json.dumps(dict(proposals=proposals,selected=selected,
                                                          counts=counts,mode=mode),indent=2)+"\n")
    stats["gpu_proposals"]=len(rows)
    stats["proposal_counts"]=counts
    stats["requests"]=len(routed)
    stats["native"]=sum(x["native_parse"] for x in routed)
    return routed


if __name__=="__main__":
    root=["x","Cl","Na"]
    edges=["0","1","ooo","1","0","+oo","1","0","o+o","1","0","oo+"]
    equivalent=["0","1","oo-","0","1","o-o","0","1","-oo","1","0","ooo"]
    q=structure(root+edges)
    assert q==structure(root+equivalent) and q[1:]==(1,3)
    assert structure(root+edges[:-3])[1:]==(1,2)
    assert structure(root+["0","0","+oo","1","1","o+o","0","0","oo+"])[1:]==(2,3)
    row=lambda words,valid:dict(slices=" ".join(words),native_parse=valid)
    examples=[row(root+edges,True),row(root+equivalent,True),row(root+edges[:-3],False),
              row(root+["0","1","ooo","0","1","+oo","0","1","o+o","0","1","oo+"],True)]
    assert choose(examples,3,True,True)[1]==[0,3,1]
