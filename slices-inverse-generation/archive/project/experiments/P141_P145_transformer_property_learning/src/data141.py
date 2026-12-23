"""Freeze source identities, disjoint composition strata, and authentic preference data."""
from collections import Counter, defaultdict
from pathlib import Path
from itertools import combinations
import re

from p141core import DATA, EXP, MAN, P, PROJ, ROOT, SUB, SYSTEMS, TOL, WINDOW
from p141core import composition, csv_rows, dual_identity, emit_gzip, folds, fmt_composition, gzip_rows, identity, number, p116_identity, read, save, sha, table, vocab

A26 = P[26]/"reports/P26_dataset_A_manifest.csv"
B26 = P[26]/"reports/P26_dataset_B_manifest.csv"
A81 = P[81]/"manifests/P81_supervised_data_manifest.csv"
HIST = P[135]/"data/authenticated_pools.jsonl.gz"


def source():
    a0=list(csv_rows(A26))
    reserved={composition(r["Composition"]) for r in a0 if r["Split"]!="train"}
    reports=P[116]/"manifests"
    targetrows=[r for s in ("test","pilot") for r in read(reports/f"{s}_targets.json")]
    reserved.update(composition(q["composition"]) for q in targetrows)
    return a0,reserved,targetrows


def metadata(a0,reserved,v,g):
    paths={}
    result=[]
    counts=Counter()
    seen=set()
    for r in csv_rows(A81):
        c=composition(r["composition"])
        row=r["structure_identity"]
        status="ELIGIBLE"
        z=number(r["formation_energy_per_atom"]); b=number(r["band_gap"])
        if r["admitted_train"]!="True":status="SOURCE_REJECTED"
        elif c in reserved:status="PROTECTED_COMPOSITION"
        elif z is None or b is None:status="MISSING_CONDITION"
        elif r["crystal_system"] not in SYSTEMS:status="BAD_SYSTEM"
        elif r["c2_replay"]!="PASS":status="C2_REPLAY_FAIL"
        seq=r["slices"].split()
        if status=="ELIGIBLE" and (len(seq)+1>WINDOW or any(t not in v for t in seq)):
            status="VOCAB_WINDOW"
        if status=="ELIGIBLE":
            assert identity(r["slices"])==r["slices_sha256"], row
            if row in seen:raise ValueError(("A81 structural identity repeated",row))
            p=r["original_cif_path"]
            if p not in paths:paths[p]=list(csv_rows(PROJ/p))
            original=paths[p][int(r["original_cif_row_0based"])]
            assert (identity(original["cif"]),str(original["material_id"]))==(r["original_cif_sha256"],r["material_id"])
            assert abs(float(original["formation_energy_per_atom"])-z)<1e-10 and abs(float(original["band_gap"])-b)<1e-10
            seen.add(row)
            result.append(dict(id=row,material=r["material_id"],cif_sha=r["original_cif_sha256"],
                source_cif_path=r["original_cif_path"],source_cif_row=int(r["original_cif_row_0based"]),
                sequence_cif_path=r["sequence_cif_path"],sequence_cif_row=int(r["sequence_cif_row_0based"]),
                seq=r["slices"],seq_sha=r["slices_sha256"],composition=c,system=r["crystal_system"],prop=[z,b],
                source_label=r["label_provenance"],calculation=r["calculation_protocol"],cohort="CDVAE_MP20_P81_SINGLE_SNAPSHOT",split=folds(c)))
        counts[status]+=1
    aud=[]
    for r in a0:
        assert identity(r["CIF"])==r["CIF_SHA256"]
        aud.append(dict(id=r["Group_ID"],cif_sha=r["CIF_SHA256"],source_split=r["Split"],composition=composition(r["Composition"]),
                        method=r["Calculation_Method"],strict_method=r["Eligible_Method_Strict"],
                        eform=number(r["Formation_Energy_eV_per_atom"]),gap=number(r["Band_Gap_eV"])))
    table(DATA/"A_P26_snapshot_identity_audit.csv",aud)
    emit_gzip(DATA/"dataset_A_snapshot.jsonl.gz",result)
    return result,counts,paths


def valid_tokens(seq,v,masks,prefix_type,g,verify):
    ids=tuple(v[w] for w in seq.split())+(v["<"],)
    if len(ids)>WINDOW:return None,"VOCAB_WINDOW"
    if verify:
        s=prefix_type(g)
        for j,k in enumerate(ids):
            if k not in masks.allowed_ids(s,WINDOW-j):
                return None,"C2_REPLAY_FAIL"
            s.append(g.itos[k])
        assert s.phase=="ended"
    return ids,"PASS"


def events(v,g,reserved):
    from mask30 import Masks,Prefix
    m=Masks(g)
    out=[]
    skipped=Counter()
    for r in csv_rows(B26):
        comp=composition(r["Composition"])
        if comp in reserved:
            skipped["PROTECTED_COMPOSITION"]+=1
            continue
        try:tokens,status=valid_tokens(r["SLICES"],v,m,Prefix,g,True)
        except KeyError:
            skipped["UNK_TOKEN"]+=1
            continue
        if tokens is None:
            skipped[status]+=1
            continue
        s=r["SLICES"]
        assert fmt_composition(s)==comp
        out.append(dict(id=r["Group_ID"],seq=s,seq_sha=identity(s),source_cif_sha=r["Source_CIF_SHA256"],
                        composition=comp,split=folds(comp),n_tokens=len(tokens),source=r["Source_Relation_To_A"]))
    assert len({x["id"] for x in out})==len(out)
    emit_gzip(DATA/"dataset_B_events.jsonl.gz",out)
    return out,skipped


def preferences(v,g,reserved,suffix=""):
    from mask30 import Masks,Prefix
    m=Masks(g)
    covered=defaultdict(list)
    skipped=Counter()
    for p in gzip_rows(HIST):
        c=composition(p["comp_key"])
        if p["decode"]!="C2" or c in reserved or p["fold"] not in ("train","calibration"):
            skipped["OUTSIDE_ADMISSION"]+=1
            continue
        if p["model"]!="MLE" and p["model"]!="MLE-P111":
            skipped["NON_MLE_SOURCE_POLICY"]+=1
            continue
        if check_set := {x["target_id"] for x in p["rows"]}:
            assert check_set=={p["target_id"]}
        candidates=[]
        for a in p["rows"]:
            if not (a["valid"] and a["fingerprint"] and all(number(a.get(k)) is not None for k in ("eform","gap","P0","P0_error")) and a["slices"]):
                continue
            try:ids,status=valid_tokens(a["slices"],v,m,Prefix,g,True)
            except KeyError:
                continue
            if not ids or list(ids[:len(a["prompt"])])!=a["prompt"]:continue
            candidates.append(a)
        refs={}
        for a in candidates:
            refs.setdefault(a["e3"],a)
        candidates=list(refs.values())
        n=0
        for x,y in combinations(candidates,2):
            if x["e3"]==y["e3"]:continue
            assert x["prompt"]==y["prompt"]
            assert x["target"]==y["target"] and x["reference_gap"]==y["reference_gap"] and x["system"]==y["system"]
            dz=(x["eform_error"]-y["eform_error"])/TOL[0]
            dg=(x["gap_error"]-y["gap_error"])/TOL[1]
            if dz*dg<0:
                category="CONFLICT"
            elif abs(dz)+abs(dg)<.40:
                category="AMBIGUOUS"
            else:
                category="PARETO"
            sign=-1 if dz+dg<0 else 1
            good,bad=(x,y) if sign<0 else (y,x)
            aligned=good["P0_error"]<=bad["P0_error"]+.05
            strong=category=="PARETO" and aligned
            row=dict(fold=folds(c),pool_id=p["pool_id"],source=p["cohort"],model=p["model"],seed=p["seed"],
                     comp=c,target_id=p["target_id"],condition=[x["target"],x["reference_gap"]],system=x["system"],
                     chosen=good["id"],rejected=bad["id"],chosen_sha=good["geom_sha"],rejected_sha=bad["geom_sha"],
                     prompt=good["prompt"],chosen_class=good["e3"],rejected_class=bad["e3"],label_source="ARCHIVED_ALIGNN_EFORM_AND_GAP",
                     cross_model_eform_direction=aligned,admitted=strong,category=category,delta_e=abs(dz),delta_g=abs(dg),
                     chosen_error=(good["eform_error"]/TOL[0]+good["gap_error"]/TOL[1])/2,
                     rejected_error=(bad["eform_error"]/TOL[0]+bad["gap_error"]/TOL[1])/2,
                     crosses_joint=bool(good["joint"] and not bad["joint"]),chosen_text=good["slices"],rejected_text=bad["slices"])
            covered[c].append(row)
    output=[]; audit=[]
    for comp,items in covered.items():
        # Use one deterministic original pool per composition. E3 equivalence is certified within that entire pool.
        viable={r["pool_id"] for r in items if r["admitted"]}
        if not viable: pool=None
        else: pool=min(viable,key=lambda x:identity("P144|pool|"+x))
        for row in items:
            audit.append({k:v for k,v in row.items() if not k.endswith("_text")})
        kept=[r for r in items if r["admitted"] and r["pool_id"]==pool]
        kept.sort(key=lambda r:identity("P144|pair|"+r["chosen"]+"|"+r["rejected"]))
        output.extend(kept[:4])
    table(DATA/f"C_preference_audit{suffix}.csv",audit)
    emit_gzip(DATA/f"dataset_C_preferences{suffix}.jsonl.gz",output)
    return output,Counter(r["category"] for r in audit),skipped


def queries(rows):
    from bisect import bisect_left,bisect_right
    import numpy as np
    support=defaultdict(list)
    cross=defaultdict(list)
    for r in rows:
        if r["split"]=="Train":
            support[(r["composition"],r["system"])].append(r)
            cross[(tuple(k.split(":")[0] for k in r["composition"].split()),r["system"])].append(r)
    ret=[]
    for r in rows:
        c=np.asarray(r["prop"])
        ekey=tuple(k.split(":")[0] for k in r["composition"].split())
        keys=(("same_composition_system",support[r["composition"],r["system"]]),
              ("same_chemical_system_and_crystal_system",cross[ekey,r["system"]]))
        for scope, items in keys:
            l=[]
            for s in items:
                if s["id"]==r["id"]:continue
                delta=np.asarray(s["prop"])-c
                q=delta/np.asarray(TOL)
                d=float(np.linalg.norm(q))
                # Require an actual same-scope observation. Exclude both-in-tolerance changes.
                if not 1.05<=d<=2.60 or float(np.abs(q).max())<=1.0:continue
                l.append((d,s,q))
            if not l:continue
            # Use a deterministic primary axis by largest standardized offset. Prefer a matched near/far direction.
            best={}
            for h in ((0,-1),(0,1),(1,-1),(1,1)):
                x=sorted([a for a in l if int(np.argmax(np.abs(a[2])))==h[0] and np.sign(a[2][h[0]])==h[1]],
                         key=lambda a:(a[0],a[1]["id"]))
                if len(x)<2 or x[-1][0]-x[0][0]<.20:continue
                best[h]=(x[0],x[-1])
            if not best:continue
            h=min(best,key=lambda k:identity(f"P141query|{r['id']}|{k}"))
            near,far=best[h]
            ret.append(dict(id=r["id"],split=r["split"],composition=r["composition"],system=r["system"],scope=scope,
                 prop=r["prop"],mid=near[1]["prop"],far=far[1]["prop"],mid_id=near[1]["id"],far_id=far[1]["id"],
                 distance=[0.,near[0],far[0]],axis=h[0],direction=h[1]))
            break
    return ret


def coverage(rows,key="split"):
    out=defaultdict(set)
    for r in rows:out[r[key]].add(r.get("composition",r.get("comp")))
    return {k:{"rows":sum(r[key]==k for r in rows),"groups":len(v)} for k,v in out.items()}


def main():
    from constraints import Grammar
    v=vocab();g=Grammar(v)
    a0,reserved,targets=source()
    a,c,files=metadata(a0,reserved,v,g)
    print("A",len(a),c,flush=True)
    b,bc=events(v,g,reserved)
    print("B",len(b),bc,flush=True)
    p,pc,ps=preferences(v,g,reserved)
    print("C",len(p),pc,flush=True)
    q=queries(a)
    emit_gzip(DATA/"T01_queries.jsonl.gz",q)
    for items,field in ((a,"split"),(b,"split"),(p,"fold"),(q,"split")):
        bins=defaultdict(set)
        for r in items:bins[r[field]].add(r.get("composition",r.get("comp")))
        assert not set().union(*bins.values()) & reserved
        assert not any(x&y for x,y in combinations(bins.values(),2))
    for name,items,field in (("A",a,"split"),("B",b,"split"),("C",p,"fold")):
        table(DATA/f"{name}_split.csv",({k:r.get(k) for k in (field,"id","composition","cif_sha","source_cif_sha",
              "pool_id","comp","chosen","rejected","chosen_sha","rejected_sha","seq_sha","cohort","source","calculation")} for r in items))
    sources=[A26,B26,A81,HIST,MAN/"prereg.sha256",*map(lambda p:PROJ/p,files),
             P[116]/"manifests/test_targets.json",P[116]/"manifests/pilot_targets.json"]
    table(MAN/"corpus_source_sha.csv",(dict(path=str(p),sha256=sha(p)) for p in sources))
    s=dict(A=coverage(a),B=coverage(b),C=coverage(p,"fold"),T01=coverage(q),legacy_A=len(a0),
           legacy_A_strict=sum(r["Eligible_Method_Strict"].lower()=="true" for r in a0),
           legacy_A_dual_finite=sum(number(r["Formation_Energy_eV_per_atom"]) is not None and number(r["Band_Gap_eV"]) is not None for r in a0),
           A_admission=c,B_skip=bc,C_pairs=pc,C_skipped=ps,T01_support=Counter((r["scope"]+"/"+str(r["axis"]) for r in q)),
           held_out_historical_compositions=len(reserved),discovery_source_targets=len(targets),
           snapshot_scope="relied on authenticated release, no per-label DFT task/formal method",A_label_missing=0)
    save(DATA/"corpus_receipt.json",s)
    print(s,flush=True)


if __name__=="__main__":
    main()
