"""Archived fixed-budget Pareto ceiling and bounded native endpoint repairs."""
from collections import Counter
from itertools import combinations
from time import perf_counter
import random
from core166 import *
from codecs153 import C2,WINDOW
from mask30 import Masks,Prefix
from periodic166 import parse,Graph,neg,equivalent
from select111 import take

OUT=next(ROOT.glob("P163_N17_*"))

def pick_metrics(r,mat,idx):
    x=[r[k] for k in idx]
    metrics=dict(valid=sum(q["valid"] for q in x),
        eform=sum(q["eform_hit"] for q in x),gap=sum(q["gap_hit"] for q in x),joint=sum(q["joint"] for q in x),
        good_e3=len({q["e3"] for q in x if qualified(q)}),
        e3=len({q["e3"] for q in x if q["valid"]}),distance=sum(mat[a][b] for a,b in combinations(idx,2))/3.)
    return metrics

def pareto():
    records=[]
    summary=[]
    for cohort_name in COHORTS:
        _,pools=cohort(cohort_name)
        for p in pools:
            r=p["rows"];d=p["distance"]
            dec_d4=take(r,d,"D4",3,p["seed"],p["target_id"])[0]
            dec_p0=take(r,d,"D2",3,p["seed"],p["target_id"])[0]
            eligible={i for i,z in enumerate(r) if z["valid"] and z["P0_error"] is not None and z["P0_error"]<=.35 and z["fingerprint"]}
            m=pick_metrics(r,d,dec_d4)
            available=[]
            for ix in combinations(range(8),3):
                z=pick_metrics(r,d,ix)
                quality=sum(r[i]["P0_error"] if r[i]["P0_error"] is not None else 100. for i in ix)
                available.append((ix,z,quality,len(set(ix)&eligible)))
            hold=lambda z:all(z[k]>=m[k] for k in ("valid","eform","gap","joint","e3")) and z["distance"]>=m["distance"]-1e-12
            oracle=max((z for z in available if hold(z[1])),key=lambda u:(u[1]["good_e3"],u[1]["distance"]))
            # Offline endpoint front only. It sees P0 and distances, not ALIGNN/held-out proxy fields.
            eo=[z for z in available if z[3]>=len(set(dec_d4)&eligible)]
            front=[]
            for t in eo:
                if not any(x[2]<=t[2] and x[1]["distance"]>=t[1]["distance"] and
                           (x[2]<t[2] or x[1]["distance"]>t[1]["distance"]) for x in eo):
                    front.append(t)
            f=max(front,key=lambda a:(a[1]["distance"],-a[2]))
            for k,ix in (("D4",dec_d4),("D2_P0_rank",dec_p0),("endpoint_Pareto",f[0]),("retrospective_oracle",oracle[0])):
                z=pick_metrics(r,d,ix)
                records.append(dict(cohort=cohort_name,target=p["target_id"],seed=p["seed"],role=k,
                                    indices=repr(ix),known_subset_choices=56,**z,good_e3_minus_D4=z["good_e3"]-m["good_e3"]))
    for c in COHORTS:
        z=[x for x in records if x["cohort"]==c]
        for mode in sorted({x["role"] for x in z}):
            a=[x for x in z if x["role"]==mode]
            summary.append(dict(cohort=c,role=mode,pools=len(a),**{k:sum(r[k] for r in a) for k in
                ("valid","good_e3","e3","joint","good_e3_minus_D4")},mean_distance=sum(r["distance"] for r in a)/len(a)))
    table(OUT/"N17_Per_Pool_Results.csv",records)
    table(OUT/"N17_Equal_Pool_Comparisons.csv",summary)
    return summary

def word(t):
    return "".join("-o+"[x+1] for x in t)

def sequence(h,s,e):
    return " ".join([*h,*s,*[x for u,v,t in e for x in (str(u),str(v),word(t))]])

def first_edits(s,e):
    # Native C2 does not require graph connectedness. Keep exact fixed composition.
    n=len(s)
    seen=set(e)
    for j,old in enumerate(e):
        i,k,ts=old
        for u in (i,k):
            for v in range(n):
                if (u,v)==(i,k):
                    continue
                a=(u,v,ts)
                if a not in seen:
                    yield "endpoint",j,e[:j]+[a]+e[j+1:]
        for t in sorted(C2.labels):
            im=tuple("-o+".index(x)-1 for x in t)
            a=(i,k,im)
            if im!=ts and a not in seen:
                yield "label",j,e[:j]+[a]+e[j+1:]
        if len(e)>1:
            yield "delete",j,e[:j]+e[j+1:]
    for i,k in combinations(range(n),2):
        for d in ((1,0,0),(0,1,0),(0,0,1)):
            if (i,k,d) not in seen:
                yield "add",len(e),e+[(i,k,d)]

def cheap(e,n):
    covered={x for u,v,t in e for x in (u,v)}
    raw={(u,v,t) if u<=v else (v,u,neg(t)) for u,v,t in e}
    axis=[sum(int(t[k]!=0) for _,_,t in raw) for k in range(3)]
    return int(len(covered)==n),sum(a>0 for a in axis),len(raw)

def repairs():
    raw,pools=cohort("P115_C2_MLE")
    scopes=Counter()
    candidates=[]
    for p in pools:
        for z in p["rows"]:
            r=raw[z["id"]]
            if z["valid"]:
                continue
            scopes[z["geometry_status"]]+=1
            if r["slices"] and z["geometry_status"]=="INVALID_STRUCTURE":
                candidates.append((z,r))
    targets=sorted(candidates,key=lambda q:stable(("N18 first 8 fixed",q[1]["record_id"])))[:8]
    tries=[]
    results=[]
    evals=[]
    algorithms=("random_edit","bfs_radius1","bounded_priority_radius1")
    for z,r in targets:
        h,s,e,_=parse(r["slices"])
        assert not C2.native(r["slices"])
        unique={}
        start=perf_counter()
        for op,j,a in first_edits(s,e):
            if len(h)+len(s)+3*len(a)+1<=WINDOW:
                complete=sequence(h,s,a)
                unique.setdefault(complete,(op,j,cheap(a,len(s))))
        proposal_seconds=perf_counter()-start
        for mode in algorithms:
            ordered=list(unique)
            if mode=="random_edit":
                ordered.sort(key=lambda a:stable((r["record_id"],a)))
            elif mode=="bounded_priority_radius1":
                ordered.sort(key=lambda a:tuple(-k for k in unique[a][2]))
            n=0
            t=perf_counter()
            repaired=None
            receipt={}
            for a in ordered[:128]:
                n+=1
                ok=C2.native(a)
                verdict="NOT_CHECKED"
                legal=False
                if ok:
                    _,atoms,edges_new,_=parse(a)
                    assert s==atoms
                    verdict=equivalent(Graph.from_edges(s,e),Graph.from_edges(s,edges_new)).verdict
                    y=Prefix(C2); m=Masks(C2)
                    for k,x in enumerate(a.split()+["<"]):
                        if C2.stoi[x] not in m.allowed_ids(y,WINDOW-k):
                            break
                        y.append(x)
                    legal=y.phase=="ended"
                tries.append(dict(id=r["record_id"],mode=mode,trial=n,slices_sha=stable(a),
                    native=ok,operation=unique[a][0],e2_verdict=verdict,c2_replay=legal))
                if ok and verdict=="DIFFERENT" and legal:
                    repaired=a
                    op,j,_=unique[a]
                    ident=f"{r['record_id']}|{mode}"
                    receipt=dict(id=ident,original=r["record_id"],target=r["target_id"],arm=mode,slices=a,
                        operation=op,ref_row=j,n=r["reconstruction_seed"],composition=r["composition"],
                        eform_target=r["condition"]["formation_energy_per_atom"],gap_target=r["reference_gap"])
                    break
            results.append(dict(request=r["record_id"],arm=mode,tested=n,universe=len(ordered),native_pass=repaired is not None,
                           proposal_seconds=proposal_seconds,checking_seconds=perf_counter()-t,slices=repaired,
                           one_nonisomorphic_edit=bool(repaired)))
            if receipt:
                evals.append(receipt)
    table(OUT/"N18_Radius1_Replay.csv",results)
    table(OUT/"N18_Validator_Attempts.csv",tries)
    save(DATA/"n18_evaluation_requests.json",evals)
    return dict(n=len(raw),scopes=scopes,eligible=len(candidates),selected=len(targets),
                passed={p:sum(bool(r["native_pass"]) for r in results if r["arm"]==p) for p in algorithms})

if __name__=="__main__":
    label=sys.argv[1]
    x=(pareto if label=="pareto" else repairs)()
    save(DATA/("search_"+label+".json"),x)
    print(x,flush=True)
