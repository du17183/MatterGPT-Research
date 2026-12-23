"""Measure historical redundancy and closed-form C2 feasibility without a model run."""
from collections import Counter, defaultdict
from itertools import combinations
from math import ceil
from time import perf_counter
from core166 import *
from periodic166 import Graph, equivalent, parse, trials, toy_space, periodic_key
from codecs153 import C2, TOKENS, WINDOW, EOS
from mask30 import Masks, Prefix
from select111 import take
sys.path.insert(0,str(P[73]/"src"))
from feasibility73 import continuation_cost, native_dead

N11=next(ROOT.glob("P160_N11_*"))
masks=Masks(C2)
def check(seq):
    state=Prefix(C2)
    first={k:None for k in ("off_contract","eos_impossible","native_rank_dead")}
    for j,token in enumerate(seq):
        r=WINDOW-j
        if token not in masks.allowed_ids(state,r):
            first["off_contract"]=j
            break
        c=continuation_cost(state)
        if first["eos_impossible"] is None and c is not None and c>r:
            first["eos_impossible"]=j
        if r<=16 and first["native_rank_dead"] is None and native_dead(state,r):
            first["native_rank_dead"]=j
        state.append(TOKENS[token])
        if state.phase=="ended":
            break
    return first

def replay():
    merged=[]
    pair=[]
    oracle=[]
    groupindex=[]
    statuses=[dict(cohort=name,base=str(b),location=path,policy=arm) for name,(b,path,arm) in COHORTS.items()]
    table(MAN/"Open_Analysis_Cohorts.csv",statuses)
    for name in COHORTS:
        start=perf_counter()
        raw,pools=cohort(name)
        totals=Counter()
        for pool in pools:
            groups=defaultdict(list)
            rs=pool["rows"]
            ids,_=take(rs,pool["distance"],"D4",3,pool["seed"],pool["target_id"])
            group=id_key=stable((name,pool["target_id"],pool["seed"]))[:20]
            episode=set()
            seen_seq=set()
            seen_literal=set()
            gold_e3=defaultdict(set)
            host_prefix_cost=0.0
            top=set()
            local=[]
            for order,z in enumerate(rs):
                row=raw[z["id"]]
                seq=tuple(row["token_ids"][:row["logical_tokens"]])
                prompt=tuple(row.get("prompt") or ())
                assert seq and (not prompt or seq[:len(prompt)]==prompt)
                duplicate_index=None
                parse_error=None
                unknown=False
                token_n=len(seq)-len(prompt)
                totals["requests"]+=1
                totals["postprompt_raw_tokens"]+=token_n
                if z["valid"]:
                    totals["reasonable"]+=1
                rawid=stable(seq)
                s_repeat=rawid in seen_seq
                seen_seq.add(rawid)
                totals["raw_duplicates"]+=s_repeat
                status=z["geometry_status"]
                rr=check(seq) if name=="P115_C2_MLE" or not row["slices"] or not z["native"] else {}
                if not row["slices"]:
                    parse_error="empty readout"
                else:
                    try:
                        _,symbols,edges,edge_start=parse(row["slices"])
                    except (ValueError,StopIteration) as x:
                        parse_error=repr(x)
                comp=0
                first_known_graph_pos=None
                earliest_shared=len(prompt)
                for i in range(len(prompt)+1,len(seq)+1):
                    if seq[:i] in episode:
                        earliest_shared=i
                    episode.add(seq[:i])
                totals["trie_postprompt_saved"]+=earliest_shared-len(prompt)
                if parse_error is None:
                    graph_start=perf_counter()
                    g=Graph.from_edges(symbols,edges)
                    lit=g in seen_literal
                    seen_literal.add(g)
                    totals["parsable"]+=1
                    totals["literal_graph_duplicates"]+=lit
                    for rep,refidx in groups[g.bucket]:
                        result=equivalent(g,rep)
                        comp+=1
                        pair.append(dict(group=group,request=row["record_id"],reference=refidx,verdict=result.verdict,
                                         maps=result.node_maps,anchors=result.candidates))
                        if result.verdict=="EQUAL":
                            duplicate_index=refidx
                            break
                        unknown=unknown or result.verdict=="UNKNOWN"
                    if duplicate_index is None:
                        groups[g.bucket].append((g,order))
                    equiv_id=duplicate_index if duplicate_index is not None else order
                    if duplicate_index is not None:
                        # Exact monotone edge-set saturation under the E2 convention. In-domain
                        # following copies cannot remove an already present edge.
                        found=set()
                        target=set(g.edges)
                        for k,(u,v,t) in enumerate(edges):
                            found.add(min((u,v,t),(v,u,tuple(-a for a in t))))
                            if found==target:
                                first_known_graph_pos=edge_start+3*(k+1)
                                break
                        assert first_known_graph_pos is not None
                        totals["tokens_optimistically_free_to_skip"]+=token_n
                        totals["tokens_after_graph_already_saturated"]+=max(0,len(seq)-first_known_graph_pos)
                        totals["e2_duplicates"]+=1
                        totals["different_serialization_e2_repeats"]+=not s_repeat
                    if z["valid"]:
                        gold_e3[equiv_id].add(z["e3"])
                    if qualified(z):
                        top.add(z["e3"])
                    host_prefix_cost+=perf_counter()-graph_start
                    totals["graph_compare_calls"]+=comp
                    totals["unknown"]+=unknown
                else:
                    equiv_id=None
                x=dict(cohort=name,group=group,target=pool["target_id"],pool_seed=pool["seed"],draw=order,id=row["record_id"],
                    terminal=row["terminal"],native=z["native"],valid=z["valid"],qualified=qualified(z),
                    geometry_status=status,e3=z.get("e3"),raw_sha=rawid,raw_words=len(seq),prompt=len(prompt),
                    trie_shared_words=earliest_shared,parse_error=parse_error,e2=equiv_id,e2_seen_prior=duplicate_index is not None,
                    e2_unknown=unknown,observed_graph_saturation_token=first_known_graph_pos,d4_selected=order in ids,**rr)
                merged.append(x);local.append(x)
            multiple=sum(len(s)>1 for s in gold_e3.values())
            totals["E2_classes_with_multiple_E3"]+=multiple
            totals["d4_lost_e3_if_first_E2"]+=sum(len(s)-1 for s in gold_e3.values())
            totals["canonical_classification_seconds"]+=host_prefix_cost
            groupindex.append(dict(cohort=name,group=group,target=pool["target_id"],seed=pool["seed"],n=8,
                e2_duplicates=sum(x["e2_seen_prior"] for x in local),qualified_e3=len(top),different_E3_classes=multiple))
        totals["wall_s"]=perf_counter()-start
        oracle.append(dict(cohort=name,groups=len(pools),**totals))
        print(name,dict(totals),flush=True)
    table(N11/"P160_N11_Pruning_Results.csv",merged)
    table(N11/"Historical_E2_Comparisons.csv",pair)
    table(N11/"Per_Group_Oracle.csv",groupindex)
    table(N11/"Historical_E2_Upper_Bounds.csv",oracle)
    save(DATA/"archive_summary.json",oracle)

def canonical():
    a=trials(checked(P[124],"data/gauge_records.jsonl.gz"))
    b=toy_space()
    table(N11/"P160_N11_Isomorphism_Test.csv",a)
    table(N11/"Canonical_Parent_Exhaustive.csv",b)
    complete=[x for x in a if x["expected"]=="EQUAL"]
    save(DATA/"canonical_receipt.json",dict(positives=len(complete),verified=sum(x["tested"] for x in complete),
        unmatched=sum(not x["tested"] for x in complete),negatives=len(a)-len(complete),counterexamples=b))

if __name__=="__main__":
    {"canonical":canonical,"archive":replay}[sys.argv[1]]()
