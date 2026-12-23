"""P338 paired time, cache attribution, and numerical consistency summaries."""
from collections import Counter,defaultdict
from hashlib import sha256
import csv
import json
from pathlib import Path
from random import Random
from statistics import median,mean,quantiles
import numpy as np
from pymatgen.core import Structure
from pymatgen.analysis.structure_matcher import StructureMatcher
R=Path(__file__).resolve().parents[1]
O=R/"P338_d01_p6_fair_comparison"
def read(p):return json.loads(p.read_text())
def get(p):return list(csv.DictReader(p.open()))
def tablewrite(p,data):
    keys=list(dict.fromkeys(k for r in data for k in r))
    with p.open("w",newline="") as f:
        w=csv.DictWriter(f,keys);w.writeheader();w.writerows(data)
def pct(value):return f"{value*100:.2f}%" if value is not None else "不可估计"

def bootstrap(pairs,n=20000):
    if not pairs:return {}
    d=defaultdict(list)
    for a,b,s in pairs:d[s].append((a,b))
    rng=Random(338342)
    def metric_sample():
        choose=[x for l in d.values() for x in rng.choices(l,k=len(l))]
        return 1-sum(a for a,b in choose)/sum(b for a,b in choose)
    bt=np.quantile(np.array([metric_sample() for _ in range(n)]),[.025,.975])
    A=[a for a,b,_ in pairs];B=[b for a,b,_ in pairs]
    return dict(n=len(pairs),candidate_s=sum(A),control_s=sum(B),candidate_p50=median(A),control_p50=median(B),
       candidate_p95=float(np.quantile(A,.95)),control_p95=float(np.quantile(B,.95)),
       reduction=1-sum(A)/sum(B),lo=float(bt[0]),hi=float(bt[1]),faster=sum(a<b for a,b in zip(A,B)))

def compatibility(x,y):
    di=(x.get("result") or {}).get("diagnostics",{})
    b=(y.get("result") or {}).get("diagnostics",{})
    cp=x.get("optimizer") or [{}]
    bp=y.get("optimizer") or [{}]
    a0,a1=cp[-1],bp[-1]
    cx=x.get("cif");cy=y.get("cif")
    same=x.get("cif_sha")==y.get("cif_sha")
    positional=float(0) if cx and cy and same else None
    metric=float(0) if cx and cy and same else None
    matched=True if cx and cy and same else None
    match_err=None
    if cx and cy and not same:
        try:
            s=Structure.from_file(cx);t=Structure.from_file(cy)
            sm=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=False,scale=False,attempt_supercell=False)
            matched=bool(sm.fit(s,t,symmetric=True))
            c0=s.lattice.matrix;c1=t.lattice.matrix
            metric=float(np.max(np.abs(c0@c0.T-c1@c1.T)))
            if len(s)==len(t) and list(s.species)==list(t.species):
                df=s.frac_coords-t.frac_coords;df-=np.rint(df)
                positional=float(np.linalg.norm(df@c1,axis=1).max(initial=0.))
        except Exception as ex:match_err=repr(ex);matched=False
    end=a0.get("f_end");ref=a1.get("f_end")
    return dict(same_status=x["status"]==y["status"],same_graph=(x.get("result") or {}).get("graph_cert_sha256")== (y.get("result") or {}).get("graph_cert_sha256"),
      same_cif_sha=same,actual_cif=bool(cx),baseline_cif=bool(cy),same_geometry_diagnostics=di.get("geometry")==b.get("geometry"),
      from_same_x0=a0.get("x0_sha")==a1.get("x0_sha"),from_same_target=a0.get("target_sha")==a1.get("target_sha"),
      from_same_bound=a0.get("bounds_sha")==a1.get("bounds_sha"),
      same_x_end=a0.get("x_end_sha")==a1.get("x_end_sha"),same_lbfgs_task=a0.get("task")==a1.get("task"),
      same_opt_calls=a0.get("nfev")==a1.get("nfev"),native_f=end,reference_f=ref,absolute_f_delta=(end-ref) if end is not None and ref is not None else None,
      same_nequip_last=(x.get("native_forces") or {}).get("last_nequip")== (y.get("native_forces") or {}).get("last_nequip"),
      force_norm_ours=(x.get("native_forces") or {}).get("last_force_norm"),
      force_norm_ref=(y.get("native_forces") or {}).get("last_force_norm"),
      symmetric_structure_match=matched,cell_metric_max_abs_A2=metric,max_cartesian_diff_in_cif_order_A=positional,match_error=match_err)

def main():
    roster={r["case_id"]:r for r in read(R/"manifests/development.json")}
    if (R/"manifests/archived_watchdog.json").is_file():
        row=read(R/"manifests/archived_watchdog.json")
        roster[row["case_id"]]=row
    all_={};raw=[];correct=[];cache=[]
    for c,r in roster.items():
        for regime in ["cold",*(["warm"] if r.get("warm") else [])]:
            arms={}
            for arm in ("B0","B1","B2","B3","B4"):
                p=O/"replays"/c/regime/arm/"receipt.json"
                if p.is_file():
                    arms[arm]=read(p)
                elif c!="archived_watchdog":
                    raise RuntimeError(f"Missing required {p}")
            if "B0" not in arms:continue
            for a,v in arms.items():
                assert c==v["case"] and a==v["arm"]
                if v.get("cif"):assert sha256(Path(v["cif"]).read_bytes()).hexdigest()==v["cif_sha"]
                rec=v.get("result") or {}
                profile=rec.get("diagnostics",{}).get("phase_seconds",{})
                row=dict(case_id=c,request=r["request"],stratum=r["stratum"],n=r.get("n"),m=r.get("m"),
                   rank=r.get("rank"),complexity=("n<=9" if r.get("n",0)<=9 else "n>=10"),regime=regime,
                   arm=a,status=v["status"],wall_s=v["wall_s"],cpu_s=v.get("cpu_s"),rss_peak_kib=v.get("rss_peak"),order=v["round"],
                   gfn_target_s=profile.get("get_inner_p_target"),stage2_s=profile.get("lbfgsb"),
                   stage3_s=profile.get("relax"),force_calls=v.get("force_calls",0),cif=v.get("cif"),cif_sha=v.get("cif_sha"))
                all_[(c,regime,a)]=row
                raw.append(row)
                correct.append(dict(case_id=c,stratum=r["stratum"],regime=regime,arm=a,**compatibility(v,arms["B0"])))
                cache.append(dict(case_id=c,regime=regime,arm=a,**{k:v.get(k,0) for k in (
                    "gfn_calls","gfn_hits","gfn_lookup_s","gfn_native_s","gfn_copy_s","objective_exec","objective_hits",
                    "objective_lookup_s","coord_fallbacks","stage_setup_s","rss_after","rss_before","cache_physical_bytes")}))
    comparisons=[]
    for a,b in [("B2","B0"),("B1","B0"),("B2","B1"),("B3","B0"),("B4","B3"),("B4","B2")]:
        for r in ("cold","warm"):
            for subgroup in ("all","fast","slow","failure","n<=9","n>=10"):
                data=[]
                for c,q in roster.items():
                    s=q["stratum"]
                    if s=="archive_only":continue
                    size=("n<=9" if q["n"]<=9 else "n>=10")
                    if subgroup not in ("all",s,size):continue
                    z=all_.get((c,r,a));k=all_.get((c,r,b))
                    if z and k:data.append((z,k,s))
                if data:
                    comparisons.append(dict(candidate=a,baseline=b,regime=r,group=subgroup,
                         candidate_success=sum(x["status"]=="UNIQUE_CIF" for x,_,_ in data),
                         baseline_success=sum(y["status"]=="UNIQUE_CIF" for _,y,_ in data),
                         **bootstrap([(x["wall_s"],y["wall_s"],s) for x,y,s in data])))
    tablewrite(O/"P338_Paired_Runtime.csv",raw)
    tablewrite(O/"P338_Cache_Analysis.csv",cache)
    tablewrite(O/"P338_Geometry_Consistency.csv",correct)
    tablewrite(O/"P338_Paired_Effects.csv",comparisons)

if __name__=="__main__":main()
