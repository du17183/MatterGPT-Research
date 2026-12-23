"""Deterministic matched physical-quality panel drawn from frozen final pools."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import shutil
import numpy as np

from io111 import emit, read, save, sha

H=Path(__file__).resolve().parents[1]
E=H.parent
P115=E/"P115_c2_d4_integrated_validation"
P116=E/"P116_independent_target_generalization"
P113=E/"P113_pra_k2_d4_triple_combination"

def key(*parts):
    return sha256("|".join(map(str,("P117-quality-panel-v1",*parts))).encode()).hexdigest()

def panel(root, source, used):
    origin=P113/"data/test" if source=="P115" else root
    rr={p["id"]:p for pool in read(origin/"pools.json") if pool["policy"]==("MLE" if source=="P115" else "C2")
                    for p in pool["rows"]}
    fp_path=origin/"fingerprints.npz"
    fps_sha=sha(fp_path)
    with np.load(fp_path,allow_pickle=False) as saved:
        fp_indices={str(k):j for j,k in enumerate(saved["structure_sha"])}
    pairs=defaultdict(dict)
    for s in read(root/"selection_rows.json"):
        if s["cell"] in ("C","D"):
            pairs[s["seed"],s["target"]][s["cell"]]={id for id in s["selected_ids"]}
    all_c2=sorted({x for group in pairs.values() for ids in group.values() for x in ids})
    out=[]
    rejects=Counter()
    def eligible(r):
        return r["valid"] and r["cif"] not in ("",None) and r["composition_match"] is True and bool(r["geom_sha"]) and r["e3"] is not None and r["geom_sha"] in fp_indices
    def keep(i, reason, role, seed, t, pair=None):
        r=rr[i]
        assert sha(r["cif"])==r["cif_sha"]
        used.add(r["geom_sha"])
        identity=key(source,i)[:16]
        f=H/"data/inputs"/(identity+".cif")
        shutil.copyfile(r["cif"], f)
        q=pairs.get((seed,t),{})
        out.append(dict(id=identity,candidate=i,source=source,seed=seed,target=t,
                        origin_cif=r["cif"],cif=str(f.relative_to(H)),cif_sha256=r["cif_sha"],
                        geometry_sha256=r["geom_sha"],reason=reason,role=role,pair=pair,
                        D2=i in q.get("C",set()),D4=i in q.get("D",set()),composition=r["composition"],
                        target_eform=r["target"],target_gap=r["reference_gap"],
                        P0=r["P0"],P0_error=r["P0_error"],formation_energy_proxy=r["eform"],
                        gap_proxy=r["gap"],fingerprint_table=str(fp_path),fingerprint_table_sha256=fps_sha,fingerprint_row=fp_indices[r["geom_sha"]],
                        distance_contract="same as source/metrics111",e3_id_in_pool=r["e3"]))
    for seed in sorted({a for a,b in pairs}):
        found=0
        for s,t in sorted((z for z in pairs if z[0]==seed),key=lambda z:key(source,*z)):
            c,d=(pairs[s,t][k] for k in ("C","D"))
            cgeo={rr[i]["geom_sha"] for i in c}
            dgeo={rr[i]["geom_sha"] for i in d}
            c_e3={rr[i]["e3"] for i in c if rr[i]["valid"]}
            d_e3={rr[i]["e3"] for i in d if rr[i]["valid"]}
            choices=[]
            for i in c-d:
                for j in d-c:
                    x,y=rr[i],rr[j]
                    if (eligible(x) and eligible(y) and x["composition"]==y["composition"] and
                        not ({x["geom_sha"],y["geom_sha"]}&used) and x["geom_sha"] not in dgeo and y["geom_sha"] not in cgeo
                        and x["e3"] not in d_e3 and y["e3"] not in c_e3):
                        choices.append((i,j))
            if not choices:
                continue
            i,j=min(choices,key=lambda z:key(source,s,t,*z))
            pair=key(source,s,t)[:16]
            keep(i,"paired_d2_d4","D2",s,t,pair)
            keep(j,"paired_d2_d4","D4",s,t,pair)
            found+=1
            if found==2:
                break
        rejects[f"pair_shortfall_seed_{seed}"]=2-found

    needed={"intersection":4,"boundary_pass_side":2,"boundary_fail_side":2}
    for reason,n in needed.items():
        taken=0
        # For boundary diagnostics the frozen pre-selection pool is the sampling frame.
        lookup=[(a,b,i) for (a,b),v in pairs.items() for i in v["C"]&v["D"]] if reason=="intersection" else [
            (None, v["target_id"], p) for p,v in rr.items()
            if v["P0_error"] is not None and abs(v["P0_error"]-.35)<=.04
            and (v["P0_error"]<=.35)==(reason=="boundary_pass_side")]
        # The published request IDs have different cohort names. Tie seeds to the selection ledger.
        from_seed={id:s for (s,t),v in pairs.items() for id in v["C"]|v["D"]}
        generating={r["record_id"]:r["training_seed"] for r in read(origin/"generated.json")}
        for _,t,i in sorted(lookup,key=lambda z:key(source,reason,z[-1])):
            if eligible(rr[i]) and rr[i]["geom_sha"] not in used:
                keep(i,reason,"diagnostic",from_seed.get(i,generating[i]),t)
                taken+=1
                if taken==n:
                    break
        rejects[reason+"_shortfall"]=n-taken
    return out,rejects

def main():
    assert sha(H/"P117_Relaxation_Protocol.md")== (H/"manifests/prereg.sha256").read_text().split()[0]
    (H/"data/inputs").mkdir()
    p115=P115/"data/test"
    p116=P116/"data/test"
    assert (P116/"manifests/decision.json").exists(),"P116 needs a final disposition"
    sources=[(p115,"P115")]
    if (p116/"selection_rows.json").is_file():
        sources.append((p116,"P116"))
    used=set()
    rows=[]
    marks={}
    for root,name in sources:
        a,b=panel(root,name,used)
        rows.extend(a)
        marks[name]=dict(n=len(a),shortfall=b,selection_sha=sha(root/"selection_rows.json"))
    assert len(rows)==len({r["id"] for r in rows})==len(used)
    emit(H/"P117_Sampling_Manifest.csv",rows)
    save(H/"manifests/panel.json",dict(sources=marks,rows=rows,manifest_sha=sha(H/"P117_Sampling_Manifest.csv")))
    print(marks,flush=True)

if __name__=="__main__":
    main()
