"""Power planning and candidate locking from independent official-release rows."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from math import ceil
from pathlib import Path
from textwrap import dedent
import warnings
import numpy as np
from scipy.stats import norm
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

from core159 import ROOT, EXP, DATA, MAN, HD, HM, P, P146, P153, P158
from core159 import csv_rows, gzip_rows, read, save, sha, identity, table
from codecs153 import safe_record, NATIVE, C2, INDEX, TOKENS, WINDOW
from prep116 import from_formula, from_counts, finite
from structures26 import molecule, encode_item

N=256
MIN=128
S=ROOT/"P159C_independent_targets"


def power():
    source=P158/"data/extended_codec/per_target_metrics.csv"
    old={(r["target"],r["arm"],r["selection"]):r for r in csv_rows(source)}
    t=sorted({x[0] for x in old})
    probs=[]
    z=norm.ppf(1-.05/28)
    for metric,layer,margin in (("valid","RAW",.02),("geometry","D4",.05)):
        aa=np.array([float(old[g,"bpe_p16",layer][metric]) for g in t])
        bb=np.array([float(old[g,"event_p16",layer][metric]) for g in t])
        mu=(bb-aa).mean()
        w=bb-aa
        if metric=="geometry":
            den=aa.mean()
            w=(w-mu*(aa-den)/den)/den
            mu/=den
        sd=w.std(ddof=1)
        p={n:float(norm.cdf(margin*np.sqrt(n)/sd-z)) for n in (128,192,256)}
        required=int(ceil((sd*(z+norm.ppf(.8))/margin)**2))
        for n,pr in p.items():
            probs.append(dict(metric=metric,layer=layer,development_groups=len(t),paired_sd=sd,
                               assumption="expected difference zero, fixed margin; normal approximation",n=n,
                               probability_pass=pr,needed_n_for_80pct=required,old_diff=mu,margin=margin))
    table(S/"P159C_PreTrace_Power.csv",probs)
    assert N==256
    save(MAN/"panel_size_lock.json",dict(n=N,min_for_eligibility=MIN,same_release=True,
         reference_power=probs,old_pairs_sha256=sha(source),cutoffs=dict(small_atoms=6,mid_atoms=12,
                density=5,multi_ratio=.35,ordinary_fmin=-1.8,ordinary_gmax=2.5),
         total_stopping_rule="256 exact if available, else lower balanced number only under 128–256 fixed interval",
         unknown_old_external_weight_train_membership=True))


def task(item):
    group,rows=item
    warnings.filterwarnings("ignore",module="pymatgen")
    notes=[]
    for j,r in rows:
        sid=f'{r["subset"]}:{j}:{r["material_id"]}'
        try:
            structure=molecule(r["cif"])
            if from_formula(structure.composition.reduced_formula)!=group:
                raise ValueError("CIF composition mismatch")
            if not 2<=len(structure)<=20:
                raise ValueError("Outside native node support")
            _,status,seq,_=encode_item((sid,structure,None))
            if status!="PASS":
                raise ValueError(status)
            t,g=r["condition"]
            sym=SpacegroupAnalyzer(structure,symprec=.1).get_crystal_system()
            h=identity(r["cif"])
            x=safe_record(dict(id=sid,material=r["material_id"],composition=group,cif_sha=h,
                    seq=seq,seq_sha=identity(seq),prop=[t,g],system=sym,split="Independent"))
            first=next(i for i,k in enumerate(x["tokens"]) if k in INDEX)
            prompt=x["tokens"][:first]+(C2.stoi["0"],)
            nonheader=[TOKENS[k] for k in x["tokens"][:first] if TOKENS[k] in C2.elements]
            if len(nonheader)!=len(structure) or from_counts(Counter(nonheader))!=group:
                raise ValueError("encoded node count or composition differs from source crystallographic cell")
            e=[tuple(v) for v in x["units"] if len(v)==3]
            keys=Counter(tuple(sorted((v[0],v[1]))) for v in e)
            atom=len(nonheader)
            dr=x["edges"]/atom
            mr=sum(v for v in keys.values() if v>1)/len(e)
            d="hard" if t<-1.8 or g>2.5 else "ordinary"
            st="small" if atom<=6 else ("mid" if atom<=12 else "large")
            return dict(target_id=f"P159_{r['material_id']}_{r['subset']}_{j}",material_id=r["material_id"],
                    composition=group, target=t, reference_gap=g, system=sym, atom_symbols=nonheader, prompt=prompt,
                    prompt_sha256=identity(repr(list(prompt))), cif_sha256=h,source=r["source"],source_row=j,
                    seq_sha=identity(seq),source_reference_tokens=x["tokens"],seq_len=len(x["tokens"]),event_len=len(x["units"]),
                    source_nodes=atom,source_edges=len(e),edge_density=dr,multiedge_fraction=mr,
                    self_mirror=sum(a==b for a,b,_ in e),size_stratum=st,property_stratum=d,
                    high_density=dr>=5,high_multiedge=mr>=.35,
                    label_protocol="CDVAE-MP20 same release, source functional/correction task rows opaque"),notes
        except (ArithmeticError, RuntimeError, ValueError, TypeError, LookupError, AttributeError) as e:
            notes.append(dict(group=group,id=sid,reason=str(e)))
    return None,notes


def prepare():
    assert (MAN/"panel_size_lock.json").is_file()
    prior=[r for r in gzip_rows(HD/"dataset_A_snapshot.jsonl.gz")]
    known=defaultdict(set)
    known["P141_P153 entire A"]={r["composition"] for r in prior}
    for p,tag in [
         (P153/"manifests/codec_panel.json","P153 N07 actual panel"),
         (P146/"manifests/discovery64.json","P146 development"),
         (HM/"validation_targets.json","P141 validation"),
         (HM/"discovery_targets.json","P141 discovery"),
         (P[116]/"manifests/test_targets.json","P116 test"),
         (P[116]/"manifests/pilot_targets.json","P116 pilot")]:
        known[tag]={r["composition"] for r in read(p)}
    p154=P158/"P154_N05_independent_active_learning"
    known["P154 N05 exact panel"]={r["comp"] for r in csv_rows(p154/"Independent_Exact_Manifest.csv")}
    known["P116 whole B (contains Final candidate universe)"]={
        from_formula(r["composition"]) for r in csv_rows(P[116]/"manifests/target_admission_ledger.csv")
        if r["category"]=="B" and r["status"]=="PASS"}
    for r in csv_rows(P[116]/"manifests/historical_target_conditions.csv"):
        if r.get("composition"):
            known["P116 historical condition registry"].add(from_formula(r["composition"]))
    known["supervised v4"]={r["composition"] for r in prior}
    histids={r["material"] for r in prior}
    hist_cifs={r["cif_sha"] for r in prior}
    forbidden=set().union(*known.values())
    bounds=dict(eform=(-2.25,-.30),gap=(0,3.5))
    rs=defaultdict(list)
    counts=Counter()
    src=[]
    coverage=list(csv_rows(P[116]/"manifests/historical_coverage.csv"))
    for split in ("val","test"):
        rel=f"repositories/SLICES/data/mp20/{split}.csv"
        p=EXP.parent/rel
        h=sha(p)
        auth=next(r for r in coverage if r["source"]==rel and "whole MP-20" in r["kind"])
        assert h==auth["sha256"]
        src.append(dict(path=rel,sha256=h))
        for j,r in enumerate(csv_rows(p)):
            counts["total"]+=1
            c=from_formula(r["pretty_formula"])
            if c in forbidden or r["material_id"] in histids or identity(r["cif"]) in hist_cifs:
                counts["exposure_excluded"]+=1
                continue
            t,g=finite(r["formation_energy_per_atom"]),finite(r["band_gap"])
            if t is None or g is None or not (-2.25<=t<=-.30 and 0<=g<=3.5):
                counts["conditions_excluded"]+=1
                continue
            rs[c].append((j,r|dict(subset=split,source=rel,condition=[t,g])))
    pool=sorted(rs.items(),key=lambda v:identity("P159 potential target|"+v[0]))[:896]
    out=[]
    errs=[]
    for _,j in pool:
        j.sort(key=lambda z:identity("P159 source|" + z[1]["subset"] + f"|{z[0]}"))
    with ProcessPoolExecutor(max_workers=18) as pooler:
        for a,rej in pooler.map(task,pool,chunksize=4):
            errs.extend(rej)
            if a:out.append(a)
    groups=defaultdict(list)
    for r in out:
        groups[(r["size_stratum"],r["property_stratum"],r["high_density"],r["high_multiedge"])].append(r)
    sel=[]
    while len(sel)<N and any(groups.values()):
        for k,rt in sorted(groups.items()):
            if rt and len(sel)<N:
                sel.append(rt.pop(0))
    assert len({r["composition"] for r in sel})==len(sel) and MIN<=len(sel)<=N
    assert all(not (set(r["composition"] for r in sel)&x) for x in known.values())
    table(S/"P159C_Target_Admission_Failures.csv",errs,["group","id","reason"])
    save(MAN/"selected_targets.json",sel)
    save(MAN/"target_validation_receipt.json",dict(status="PASS",n=len(sel),candidate_screen=counts,scanned_groups=len(pool),
         admitted_before_quota=len(out),group_exclusion={k:len(v) for k,v in known.items()},
         selection_strata=dict(Counter(str((t["size_stratum"],t["property_stratum"],t["high_density"],t["high_multiedge"])) for t in sel)),
         reference_source=src,final_members_used=False,release="full MP-20 excluded before P116 B; no access to Final"))
    table(ROOT/"P159_Independent_Target_Manifest.csv",
          [{k:v for k,v in x.items() if k!="source_reference_tokens"} for x in sel])
    print(len(sel),len(out),counts,flush=True)


if __name__=="__main__":
    if not (MAN/"panel_size_lock.json").exists():power()
    prepare()
