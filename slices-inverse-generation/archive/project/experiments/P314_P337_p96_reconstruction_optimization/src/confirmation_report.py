"""Audit truly paired heldout states; case or stratum, never probe, is the sampling unit."""
from collections import Counter,defaultdict
from math import sqrt,ceil
from pathlib import Path
from random import Random
from statistics import mean,median,stdev,NormalDist
from audit_stage import R,read,csv_write,quantile
from hashlib import sha256

D=R/"P337_final_report"
DIRECTORY=D/"confirmation"

def audit():
    studies=[]
    for r in read(R/"manifests/heldout_roster.json"):
        a={}
        for k in "NRM":
            p=DIRECTORY/"cases"/r["case_id"]/k/"receipt.json"
            if not p.is_file():raise RuntimeError(f"Missing heldout receipt {p}")
            item=read(p)
            if item["case"]!=r["case_id"] or item["arm"]!=k:raise RuntimeError(f"Wrong identity {p}")
            a[k]=item
            result=item.get("result",{})
            if result and result.get("input_sha256")!=r["input_sha"]:raise RuntimeError(f"Wrong input {p}")
            if item.get("cif_sha256"):
                actual=sha256(Path(result["cif"]).read_bytes()).hexdigest()
                if actual!=item["cif_sha256"]:raise RuntimeError(f"CIF SHA mismatch {p}")
        studies.append((r,a))
    return studies

def paired(a,b,cohorts):
    pairs=[(arms[a]["wall_s"],arms[b]["wall_s"]) for _,arms in cohorts]
    idx=defaultdict(list)
    for j,(r,_) in enumerate(cohorts):idx[r["stratum"]].append(j)
    point=1-sum(p[0] for p in pairs)/sum(p[1] for p in pairs)
    boot=[]
    gen=Random(337314)
    for _ in range(20000):
        choices=[pairs[j] for js in idx.values() for j in gen.choices(js,k=len(js))]
        boot.append(1-sum(p[0] for p in choices)/sum(p[1] for p in choices))
    rw=sum(p[0] for p in pairs);nw=sum(p[1] for p in pairs)
    return dict(n=len(pairs),wall_reduction=point,lower=quantile(boot,.025),upper=quantile(boot,.975),
       candidate_total_s=rw,baseline_total_s=nw,speedup=nw/rw,
       absolute_s=mean(y-x for x,y in pairs),candidate_wall_median=median(x for x,y in pairs),
       baseline_wall_median=median(y for x,y in pairs),candidate_wall_p95=quantile([x for x,y in pairs],.95),
       baseline_wall_p95=quantile([y for x,y in pairs],.95),
       improved=sum(x<y for x,y in pairs))

def main():
    cohorts=audit()
    result=[]
    measures=[]
    for r,arms in cohorts:
        base=arms["N"]
        for k,rec in arms.items():
            result=rec.get("result",{})
            base_result=base.get("result",{})
            dx=result.get("diagnostics",{})
            bx=base_result.get("diagnostics",{})
            opt=dx.get("L_BFGS_B") or {}
            op0=bx.get("L_BFGS_B") or {}
            geom=dx.get("geometry",{})
            bgeom=bx.get("geometry",{})
            measures.append(dict(case_id=r["case_id"],stratum=r["stratum"],n=r["n"],m=r["m"],rank=r["rank"],
                components=r["components"],parallel_edges=r["adjacent_parallel"],historical_status=r["history_status"],
                request=r["request"],arm=k,status=rec["status"],same_status=rec["status"]==base["status"],
                cif_sha256=rec["cif_sha256"],same_cif_sha=rec["cif_sha256"]==base["cif_sha256"],cif=result.get("cif"),
                same_geometry=geom==bgeom,same_p96_graph=result.get("graph_cert_sha256")==base_result.get("graph_cert_sha256"),
                same_residual=dx.get("edge_residual")==bx.get("edge_residual"),
                minimum_periodic_distance_A=geom.get("minimum_periodic_distance_A"),volume_per_atom_A3=geom.get("volume_per_atom_A3"),
                lattice_condition=geom.get("lattice_condition"),collision=geom.get("collision"),relax_converged=dx.get("relax_converged"),
                BFGS_objective_calls=opt.get("funcalls"),same_objective_calls=opt.get("funcalls")==op0.get("funcalls"),
                wall_s=rec["wall_s"],cpu_s=rec.get("cpu_s"),peak_worker_kib=rec.get("peak_worker_kib"),
                topology_setups=rec.get("topology_setups"),fallbacks=rec.get("fallbacks"),coordinate_calls=rec.get("coordinate_calls"),
                energy_re_evaluated=result.get("final_energy_evaluated"),reason=result.get("reason") or rec.get("reason")))
    csv_write(D/"P337_Independent_Confirmation.csv",measures)
    summary={}
    for a,b in (("R","N"),("R","M"),("M","N")):
        key=f"{a}/{b}"
        summary[key]={"overall":paired(a,b,cohorts)}
        for c in ("fast","slow","failure"):
            summary[key][c]=paired(a,b,[p for p in cohorts if p[0]["stratum"]==c])
    quality={}
    for a in "NRM":
        rr=[r for r in measures if r["arm"]==a]
        quality[a]=dict(status=dict(Counter(r["status"] for r in rr)),same_cif=sum(r["same_cif_sha"] for r in rr),
          cif_count=sum(bool(r["cif_sha256"]) for r in rr),same_status=sum(r["same_status"] for r in rr),
          same_geometry=sum(r["same_geometry"] for r in rr),same_p96_graph=sum(r["same_p96_graph"] for r in rr),
          same_residual=sum(r["same_residual"] for r in rr),same_objective_calls=sum(r["same_objective_calls"] for r in rr),
          fallbacks=sum(r["fallbacks"] or 0 for r in rr),peak_worker_kib=max(r["peak_worker_kib"] or 0 for r in rr),
          coordinate_calls=sum(r["coordinate_calls"] or 0 for r in rr))
    # Rough cost planning from a normalized paired difference; same observed mixture and CPU.
    times=[(aa["N"]["wall_s"]-aa["R"]["wall_s"]) for _,aa in cohorts]
    sd=stdev(times)/mean(aa["N"]["wall_s"] for _,aa in cohorts)
    mde=(NormalDist().inv_cdf(.975)+NormalDist().inv_cdf(.8))*sd/sqrt(len(times))
    p=dict(approx_relative_pair_sd=sd,approx_mde_80_percent=mde,n_for_10pp=ceil((mde*sqrt(len(times))/.1)**2))
    output=dict(paired=summary,quality=quality,planning=p)
    import json
    (DIRECTORY/"summary.json").write_text(json.dumps(output,indent=2)+"\n")
    return output
if __name__=="__main__":main()
