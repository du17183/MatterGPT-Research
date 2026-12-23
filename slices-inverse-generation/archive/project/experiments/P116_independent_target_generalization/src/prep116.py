"""Only prepare externally sourced, composition-stratified and locked target requests."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import csv
import hashlib
import json
from math import ceil, gcd, isfinite, sqrt
from pathlib import Path
import re
import sys

import numpy as np
from pymatgen.core import Composition, Structure
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
from scipy.stats import norm
from io111 import emit, key, read, save, sha
from structures26 import comparator, encode_item, molecule, pair
from alternative26 import make_structure
from request_state_manager import stream

H=Path(__file__).resolve().parents[1]
E=H.parent
P=E.parent
M,D,R=H/"manifests",H/"data",H/"reports"
P115=E/"P115_c2_d4_integrated_validation"
P111=E/"P111_diversity_preserving_generation"
P26=E/"P26_dataset_reconstruction"
P81=E/"P81_supervised_data_scaling"
P108=E/"P108_b2_grouped_prefix_drift"
SEEDS=(9301,9302,9303)
SYMBOL=re.compile(r"^[A-Z][a-z]?$")
METHOD="gga_x_pbe + gga_c_pbe"
GUARD=0.0001

def identity(*values):
    return hashlib.sha256(("\x1f".join(map(str,values))).encode()).hexdigest()

def from_counts(counts):
    if not counts or not all(SYMBOL.fullmatch(e) and n>0 and n==int(n) for e,n in counts.items()):
        raise ValueError("Nonintegral or invalid composition")
    ints={e:int(n) for e,n in counts.items()}
    d=gcd(*ints.values())
    return " ".join(f"{e}:{n//d}" for e,n in sorted(ints.items()))

@lru_cache(maxsize=100000)
def from_formula(text):
    if ":" in text:
        return from_counts({k:float(v) for k,v in (tok.split(":") for tok in text.split())})
    return from_counts(Composition(text).get_el_amt_dict())

def finite(x):
    try:
        v=float(x)
        return v if isfinite(v) else None
    except (ValueError,TypeError):
        return None

def row_source(row,path):
    d=row.get("condition")
    target=row.get("target",row.get("formation_energy_per_atom",row.get("target_eform",row.get("eform_target"))))
    if isinstance(d,dict): target=d.get("formation_energy_per_atom",d.get("eform",target))
    if isinstance(target,dict): target=target.get("formation_energy_per_atom",target.get("eform"))
    gap=finite(row.get("reference_gap",row.get("band_gap",row.get("target_gap"))))
    target=finite(target)
    comp=row.get("composition",row.get("pretty_formula",row.get("formula",row.get("composition_key"))))
    if not comp:
        symbols=row.get("atom_symbols")
        if isinstance(symbols,list) and symbols and all(isinstance(e,str) and SYMBOL.fullmatch(e) for e in symbols):
            comp=from_counts(Counter(symbols))
    try:
        comp=from_formula(comp) if isinstance(comp,str) and comp.strip() and comp not in {"UNKNOWN","", "None"} else None
    except (ValueError,TypeError,KeyError):
        comp=None
    return comp,target,gap

def visits(x):
    if isinstance(x,list):
        for r in x:
            if isinstance(r,(dict,list)): yield from visits(r)
    elif isinstance(x,dict):
        yield x
        for k,v in x.items():
            if isinstance(v,(dict,list)) and k not in {"prompt","tokens","token_ids","sequence","statistics","distance","angle_distance","fingerprint","raw_prompt","structure","geometry"}:
                yield from visits(v)

def history():
    train=set(); history_comp=set(); old_id=set(); old_cif=set(); old_prompt=set()
    eval_keys=defaultdict(list); known_structures=defaultdict(list); corpus_fields=set()
    registry=[]; sources=[]
    # This full snapshot also excludes legacy MP-20 audit references from B.
    for split in ("train","val","test"):
        p=P/f"repositories/SLICES/data/mp20/{split}.csv"
        n=0
        with p.open(newline="") as f:
            for row in csv.DictReader(f):
                c=from_formula(row["pretty_formula"])
                history_comp.add(c)
                if split=="train":train.add(c)
                old_id.add(row["material_id"]); old_cif.add(hashlib.sha256(row["cif"].encode()).hexdigest())
                known_structures[c].append((row["material_id"],row["cif"]))
                energy=finite(row["formation_energy_per_atom"])
                if energy is not None:eval_keys[c].append(energy)
                n+=1
        sources.append(dict(source=str(p.relative_to(P)),sha256=sha(p),table_rows=n,kind=f"whole MP-20 {split} conservative exposure exclusion"))
    for split in ("train","val","test"):
        p=P/f"data/splits/{split}.csv"
        n=0
        with p.open(newline="") as f:
            for row in csv.DictReader(f):
                symbols=[x for x in row["SLICES"].split() if SYMBOL.fullmatch(x) and re.fullmatch(r"[A-Z][a-z]?",x)]
                if not symbols: continue
                c=from_counts(Counter(symbols))
                history_comp.add(c)
                if split=="train":train.add(c)
                e=finite(row["formation_energy_per_atom"])
                if e is not None:eval_keys[c].append(e)
                n+=1
        sources.append(dict(source=str(p.relative_to(P)),sha256=sha(p),table_rows=n,kind=f"v4 development {split}"))
    training_path=P81/"manifests/D20000_rows.json"
    d20000=read(training_path)
    assert len(d20000)==20000
    for r in d20000:
        comp=r["composition"]
        if isinstance(comp,dict): comp=from_counts(comp)
        else: comp=from_formula(comp)
        train.add(comp);history_comp.add(comp)
        corpus_fields.update(t.split(":")[0] for t in comp.split())
        if (en:=finite(r["energy"])) is not None:eval_keys[comp].append(en)
    sources.append(dict(source=str(training_path.relative_to(P)),sha256=sha(training_path),table_rows=len(d20000),kind="P115 MLE exact supervised corpus"))
    for r in csv.DictReader((P26/"data/alexandria_pbe_proof.csv").open(newline="")):
        old_id.add(r["Structure_ID"]); old_cif.add(r["CIF_SHA256"])
        comp=from_formula(r["Composition"]);history_comp.add(comp)
        eval_keys[comp].append(float(r["Formation_Energy_eV_per_atom"]))
        known_structures[comp].append((r["Structure_ID"],r["CIF"]))
    w=P26/"data/alexandria_pbe_proof.csv"
    sources.append(dict(source=str(w.relative_to(P)),sha256=sha(w),table_rows=64,kind="prior Alexandria receipt; all IDs excluded"))
    panels=[]
    for stage in sorted(E.glob("P*")):
        if stage==H or not stage.is_dir():
            continue
        for folder in (stage/"manifests",stage/"configs",stage/"config"):
            if folder.is_dir():
                panels.extend(p for p in folder.glob("*.json") if re.search(r"target|request|cohort|condition|roster",p.stem,re.I) and p.stat().st_size<=48*2**20)
        for parent in (stage/"data",stage/"results",stage/"test",stage/"dev",stage/"matched"):
            if not parent.is_dir():continue
            for folder in (parent,*(parent/k for k in ("pilot","validation","test","C0_confirmation","dev","matched","analysis"))):
                if not folder.is_dir(): continue
                for pattern in ("*targets.json","generated.json","pools_by_target_seed.csv","*candidate_index.csv","*generation_results.csv","selection_rows.json"):
                    panels.extend(p for p in folder.glob(pattern) if p.stat().st_size<48*2**20)
    # Add the full historical fixed-composition source and the P115 publication evidence.
    panels.extend((P115/"data/test/paired_candidate_index.csv",P111/"manifests/test_targets.json"))
    for path in sorted(set(panels)):
        linked=0; count=0; scanned=0
        if path.suffix==".csv":
            with path.open(newline="") as file:
                source_rows=list(csv.DictReader(file))
        else:
            source_rows=visits(read(path))
        stage=path.relative_to(E).parts[0]
        label=path.stem.lower()
        for row in source_rows:
            scanned+=1
            if not isinstance(row,dict):continue
            comp,t,b=row_source(row,path)
            linked+=comp is not None
            count+=t is not None
            if comp:
                history_comp.add(comp)
                if t is not None:eval_keys[comp].append(t)
            material=row.get("material_id",row.get("MaterialID"))
            h=row.get("cif_sha256",row.get("reference_cif_sha256"))
            prompt=row.get("prompt_sha256")
            if isinstance(material,str) and material:old_id.add(material)
            if isinstance(h,str) and re.fullmatch(r"[0-9a-f]{64}",h):old_cif.add(h)
            if isinstance(prompt,str) and re.fullmatch(r"[0-9a-f]{64}",prompt):old_prompt.add(prompt)
            target=row.get("target_id",row.get("structure_id"))
            if stage.startswith(("P111_","P112_","P113_","P114_","P115_")) and (target or (comp and t is not None)):
                split=row.get("split",row.get("stage",label))
                val=("validation" in label or "pilot" in label)
                selection=("validation/calibration cohort" if val else "historical test or recorded source")
                registry.append(dict(source=str(path.relative_to(P)),P=stage,target_id=target,material_id=material or "",
                    cif_sha256=h or "",prompt_sha256=prompt or "",composition=comp or "",formation_energy_target=t,
                    reference_bandgap=b,split=split,train_role=(split=="train"),evaluation_role=selection,
                    influenced_method_or_K_R="validation panel" if stage.startswith("P111_") and "validation" in label else "not attributed",
                    influenced_quality_threshold="fixed P0 0.35 in P111–P115" if stage.startswith(("P111_","P112_","P113_","P114_","P115_")) else "",
                    influenced_checkpoint_selection="not established; seed identities locked separately"))
        sources.append(dict(source=str(path.relative_to(P)),sha256=sha(path),table_rows=scanned,structured_composition_rows=linked,target_rows=count,kind="historical structured ledger"))
    emit(M/"historical_coverage.csv",sources)
    registry={tuple(str(v) for v in x.values()):x for x in registry}
    emit(M/"historical_target_conditions.csv",registry.values())
    save(M/"history_totals.json",dict(source_files=len(sources),historical_target_ledger_rows=len(registry),
        training_and_conservative_mp20_compositions=len(train),all_audited_compositions=len(history_comp),
        audited_material_ids=len(old_id),audited_cif_digests=len(old_cif),audited_prompt_digests=len(old_prompt),
        supervised_vocab_elements=sorted(corpus_fields)))
    return train,history_comp,old_id,old_cif,old_prompt,eval_keys,known_structures,corpus_fields

def encode(entry):
    ident,a=entry
    try:
        structure=make_structure(a).get_primitive_structure()
        if not 2<=len(structure)<=20:
            return ident,"PRIMITIVE_NODE_WINDOW",None
        if len({x.specie.symbol for x in structure})!=a["nelements"]:
            return ident,"ELEMENT_IDENTITY_MISMATCH",None
        _,status,seq,error=encode_item((ident,structure,None))
        if status!="PASS":
            return ident,status,None
        cif=structure.to(fmt="cif")
        if pair(comparator(),structure,molecule(cif))!="MATCH":
            return ident,"CIF_ROUNDTRIP",None
        system=SpacegroupAnalyzer(structure,symprec=.1).get_crystal_system()
        return ident,"PASS",(seq,cif,system)
    except (ValueError,TypeError,RuntimeError,ArithmeticError,KeyError,IndexError) as err:
        return ident,type(err).__name__,None

def planning():
    files=read(P115/"data/test/effects.json")
    wanted={("C2−C0","valid"),("B−A","geometry"),("D−C","geometry"),("D−C","unique_ratio"),
            ("B−A","valid"),("B−A","eform_hit"),("B−A","gap_hit"),("B−A","joint"),
            ("D−C","valid"),("D−C","eform_hit"),("D−C","gap_hit"),("D−C","joint")}
    sizes=[]
    for r in files:
        k=(r["contrast"],r["metric"])
        if k not in wanted:continue
        ni=k[0]!="C2−C0" and k[1] in {"valid","eform_hit","gap_hit","joint"}
        effect=.02+min(0.,r["delta"]) if ni else abs(r["delta"])/2
        sd=r["paired_target_sd"]
        a=.05/8 if ni else (.025 if k[1]=="geometry" else .05)
        z=norm.ppf(1-a if ni else 1-a/2)+norm.ppf(.8)
        n=ceil((z*sd/effect)**2) if sd and effect else 1
        sizes.append(dict(contrast=k[0],metric=k[1],pilot_reference_P115_SD=sd,
                          assumed_difference_half_P115_or_guard_slack=effect,alpha=a,one_sided=ni,n80=n,z=z))
    needed=max(x["n80"] for x in sizes)
    return sizes,needed,max(100,min(160,ceil(needed/8)*8))

def main():
    selector,pool,ids,hc,ph,ek,ss,te=history()
    snap_dirs=sorted((D/"source").glob("page_*.json"))
    snap_dirs=[p for p in snap_dirs if re.fullmatch(r"page_\d{3}",p.stem)]
    if not snap_dirs: raise RuntimeError("No complete external source receipts")
    frozen=read(P115/"manifests/experiment_lock.json")
    config=frozen["config"]
    vocab_path=(P108/config["files"]["vocabulary"]).resolve()
    assert sha(vocab_path)==config["service"]["vocabulary_sha256"]
    vocab=read(vocab_path)
    assert len(vocab)==183
    pages={}
    pending={}
    checks=[]
    exclude=Counter()
    for f in snap_dirs:
        snapshot=read(f)
        receipt=read(f.with_suffix(".receipt.json"))
        assert sha(f)==receipt["sha256"]
        for rec in snapshot["data"]:
            material=rec["id"]
            a=rec["attributes"]
            row_id=identity(json.dumps(rec,sort_keys=True,ensure_ascii=False))
            if material in pages:
                assert pages[material]==row_id,material
                exclude["duplicate_source_id"]+=1
                continue
            pages[material]=row_id
            comp=from_formula(a["chemical_formula_reduced"])
            t=float(a["_alexandria_formation_energy_per_atom"])
            b=float(a["_alexandria_band_gap"])
            status=None
            if material in ids: status="HISTORICAL_SOURCE_ID"
            if a["immutable_id"]!=material or not a["last_modified"] or a["_alexandria_xc_functional"]!=METHOD:
                status="UNVERIFIED_SOURCE_ID_OR_METHOD"
            if not (-2.25<=t<=-.30 and 0<=b<=3.5 and 2<=a["nsites"]<=20 and 2<=a["nelements"]<=4):
                status="OUTSIDE_FIXED_QUERY"
            if not set(a["elements"])<=te or not set(a["elements"])<=vocab.keys():status="C_UNSEEN_ELEMENT_INELIGIBLE"
            cat="A" if comp in pool else "B"
            if cat=="A" and any(abs(np.float32(t)-np.float32(e))<=GUARD for e in ek[comp]):
                status="SEEN_COMPOSITION_AND_CONDITION"
            if status:
                exclude[status]+=1
                checks.append(dict(target_id=material,composition=comp,status=status,category=cat))
                continue
            pending[material]=(a,comp,t,b,cat,row_id,f,receipt)
    with ProcessPoolExecutor(max_workers=10) as worker:
        result=list(worker.map(encode,((i,x[0]) for i,x in pending.items()),chunksize=3))
    from benchmark import p16
    from semantic_prefix_aligner import scan
    grammar=p16.p15.Grammar(vocab)
    rr=defaultdict(dict)
    for material,status,bundle in result:
        a,comp,t,b,cat,row_id,f,receipt=pending[material]
        if status=="PASS":
            text,cif,sysname=bundle
            words=text.split()
            try:
                v=[vocab[w] for w in words]
                state=next(x for x in scan(grammar,v+[vocab["<"]]) if x.role=="second")
                atom_symbols=list(state.atoms)
                prompt=v[:state.position-1]+[vocab["0"]]
                check=list(scan(grammar,prompt+[vocab["0"]]))[-1]
                assert check.role=="second" and not check.edges and list(check.atoms)==atom_symbols
            except (StopIteration,KeyError,AssertionError,ValueError,IndexError):
                status="ENCODER_FIRST_ENDPOINT_ERROR"
            else:
                if not 2<=len(atom_symbols)<=20 or from_counts(Counter(atom_symbols))!=comp:
                    status="DECLARED_COMPOSITION_MISMATCH"
                else:
                    prompt_hash=key("prompt",*prompt)
                    cif_hash=hashlib.sha256(cif.encode()).hexdigest()
                    structure=molecule(cif)
                    if cif_hash in hc or prompt_hash in ph:
                        status="HISTORICAL_CIF_OR_PROMPT"
                    elif cat=="A":
                        # Molecular formula already matches. Distinguish new reference coordinates.
                        try:
                            marker=comparator()
                            if any(pair(marker,structure,molecule(c))!="DISTINCT" for _,c in ss.get(comp,[])):
                                status="HISTORICAL_STRUCTURE_MATCH_OR_AMBIGUITY"
                        except Exception:
                            status="STRUCTURE_MATCH_UNVERIFIED"
                    if status=="PASS":
                        rank=identity("P116 frozen target sort",cat,material,cif_hash)
                        r=dict(target_id=material,material_id=material,cif_sha256=cif_hash,composition=comp,
                            composition_formula=structure.composition.reduced_formula,atom_symbols=atom_symbols,system=sysname,
                            target=t,reference_gap=b,prompt=prompt,prompt_sha256=prompt_hash,
                            reference_slices_sha256=hashlib.sha256(text.encode()).hexdigest(),ranking_hash=rank,
                            reconstruction_seed=int(identity("P116 native reconstruction",material)[:8],16),
                            source_version=a["last_modified"],source_file=str(f.relative_to(H)),
                            source_row_sha256=row_id,source_snapshot_sha256=receipt["sha256"],
                            category=cat,train_composition_member=comp in selector,historical_evaluation_composition_member=comp in pool,
                            exact_condition_previously_observed=False,used_for_tuning=False,used_for_checkpoint_choice=False,
                            used_for_quality_cutoff=False,structure_cif=cif)
                        old=rr[cat].get(comp)
                        if old is None or rank<old["ranking_hash"]:rr[cat][comp]=r
        exclude[status]+=1
        checks.append(dict(target_id=material,composition=comp,status=status,category=cat))
    emit(M/"target_admission_ledger.csv",checks)
    sizes,needed,n=planning()
    ordered={c:sorted(rr[c].values(),key=lambda r:r["ranking_hash"]) for c in "AB"}
    available={k:len(v) for k,v in ordered.items()}
    save(M/"admission_totals.json",dict(available=available,pages=len(snap_dirs),unique_records=len(pages),counts=dict(exclude),n_power=needed,target_n=n))
    emit(M/"power_from_P115.csv",sizes)
    if min(available.values())<16 or sum(available.values())<n+32:
        print("ADMISSION_NOT_READY",available,n,dict(exclude),flush=True)
        return
    pilot=ordered["A"][:16]+ordered["B"][:16]
    formal={c:ordered[c][16:] for c in "AB"}
    # Alternate classes, take an available surplus only after the other class is exhausted.
    test=[]
    while len(test)<n:
        for cat in "AB":
            if formal[cat] and len(test)<n:test.append(formal[cat].pop(0))
    assert len({x["composition"] for x in pilot+test})==32+n
    targetrows=[]
    locks={}
    histories=read(M/"history_totals.json")
    for stage,target_list in (("pilot",pilot),("test",test)):
        panel=[]
        for ix,q in enumerate(target_list):
            q=q.copy()
            ref=D/"reference"/(q["target_id"]+".cif")
            ref.parent.mkdir(exist_ok=True)
            with ref.open("x") as fd:fd.write(q.pop("structure_cif"))
            assert sha(ref)==q["cif_sha256"]
            q["reference_cif"]=str(ref.relative_to(H))
            q["split"]="P116 external "+stage
            panel.append(q)
            targetrows.append({**q,"panel":stage})
        req=[]
        for train_seed in SEEDS:
            inference_seed=int(identity("P116 sampling roster",train_seed)[:15],16)
            assert inference_seed not in SEEDS
            for j,q in enumerate(panel):
                for draw in range(8):
                    rid=f"P116-{stage}-{inference_seed}-{q['target_id']}-{draw}"
                    r=dict(request_id=rid,candidate_id=j*8+draw,rng=int(identity("P116 uniform draws",rid)[:15],16),
                        target_id=q["target_id"],target_system=q["system"],condition={"formation_energy_per_atom":q["target"]},
                        sampling_seed=inference_seed,training_seed=train_seed,draw_index=draw,prompt=q["prompt"],
                        prompt_sha256=q["prompt_sha256"],reference_gap=q["reference_gap"],composition=q["composition"],
                        atom_symbols=q["atom_symbols"],reconstruction_seed=q["reconstruction_seed"],stage=stage,method="MLE")
                    r["tape_sha256"]=hashlib.sha256(stream(r).astype("<f8").tobytes()).hexdigest()
                    req.append(r)
        assert len({r["rng"] for r in req})==len({r["tape_sha256"] for r in req})==len(req)==len(panel)*8*len(SEEDS)
        save(M/f"{stage}_targets.json",panel)
        p=M/f"{stage}_requests.json"
        save(p,req)
        locks[stage]=dict(targets=len(panel),requests=len(req),request_path=str(p.relative_to(H)),request_sha=sha(p),
                          target_sha=sha(M/f"{stage}_targets.json"),classes=dict(Counter(r["category"] for r in panel)))
    emit(R/"P116_Test_Set_Manifest.csv",targetrows)
    old_files={p:h for p,h in frozen["files"].items() if p.endswith((".py",".pt",".json")) and "/data/" not in p}
    old_files[str(P115/"manifests/experiment_lock.json")]=sha(P115/"manifests/experiment_lock.json")
    old_files[str(vocab_path)]=sha(vocab_path)
    for path,digest in old_files.items():
        assert sha(Path(path))==digest,path
    save(M/"experiment_lock.json",dict(status="PASS",models=frozen["models"],config=config,panels=locks,files=old_files,history=histories,
         K=8,R=3,new_gpu_caps=dict(pilot_seconds=420,total_seconds=1800),target_manifest_sha=sha(R/"P116_Test_Set_Manifest.csv")))
    print("P116 ADMISSION PASS",locks,"availability",available,"n80",needed,flush=True)

if __name__=="__main__":main()
