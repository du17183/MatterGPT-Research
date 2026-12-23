"""Select from complete development evidence, then freeze new external inputs."""
from pathlib import Path
import json
from hashlib import sha256
import sys
import math
import numpy as np
from pymatgen.core import Structure
from pymatgen.analysis.structure_matcher import StructureMatcher

e=Path(sys.argv[1])
strong=e/"development/strong"
dev=e/"development/mechanisms"
def gather(folder):
    r={}
    expected={p.stem for p in folder.glob("*.time")}
    for path in sorted(folder.glob("*/receipt.json")):
        x=json.loads(path.read_text())
        s=(x["stages"] or [{}])[0]
        r[x["index"],x["arm"]]=dict(case=x["case"],stage=s,status=x["result"]["status"],cif=x["result"]["cif"],
                                    wall=max(0.0001,x["result"]["wall_s"]-s.get("parity_probe_wall_s",0.)))
    return r
a,b=gather(strong),gather(dev)
assert len(a)==440 and len(b)==300,(len(a),len(b))
fixed=["deep_p2","deep_p4","deep_p8","deep_p16"]
fixed_eligible=[v for v in fixed if all(a[i,"b3"]["status"]!="UNIQUE_CIF" or a[i,v]["status"]=="UNIQUE_CIF" for i in range(40))]
chosen=min(fixed_eligible or fixed,key=lambda v:sum(a[i,v]["wall"] for i in range(40)))
# Every shortlisted rule is evaluated on the same 20 paired, new inputs.
candidates=["deep_A","deep_B","deep_C","deep_D","deep_E","deep_F","deep_G","deep_trf_slots","deep_trf_rows","deep_COMB01","deep_COMB03"]
dev_fixed=min(("deep_p2",),key=lambda v:sum(b[i,v]["wall"] for i in range(20)))
strong20=min(("trf_jac",dev_fixed,"deep_full"),key=lambda v:sum(b[i,v]["wall"] for i in range(20)))
def fitted(x):
    return Structure.from_file(x)
matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
ref_s={i:fitted(b[i,"b3"]["cif"]) for i in range(20) if b[i,"b3"]["cif"]}
fits=[]
for arm in candidates:
    aa,cc,baseline=(np.array([b[i,x]["wall"] for i in range(20)]) for x in (arm,strong20,"b3"))
    successes=sum(b[i,arm]["status"]=="UNIQUE_CIF" for i in range(20))
    nloss=sum(b[i,arm]["status"]!="UNIQUE_CIF" for i in ref_s)
    nmatch=0
    for i,ref in ref_s.items():
        file=b[i,arm]["cif"]
        if file:
            trial=fitted(file)
            nmatch+=int(matcher.fit(ref,trial) and matcher.fit(trial,ref))
    fbad=0
    for i in range(20):
        x=b[i,arm]["stage"]
        base=b[i,"b3"]["stage"]
        end=x.get("fallback_native_terminal",x.get("f_end"))
        ref=base.get("f_end")
        fbad+=int(end is not None and ref is not None and end>ref+max(1e-8,.01*abs(ref)))
    fits.append(dict(arm=arm,reference=strong20,n=20,gain_mature=1-aa.sum()/cc.sum(),gain_b3=1-aa.sum()/baseline.sum(),
                     cif_n=successes,cif_lost=nloss,matched=nmatch,matching_denominator=len(ref_s),bad_objective=fbad,
                     sample_variance=float(np.std(np.log(cc/aa),ddof=1))))
eligible=[z for z in fits if z["cif_lost"]==0 and z["matched"]==z["matching_denominator"] and z["bad_objective"]==0
                         and z["gain_mature"]>=.03]
preferred=sorted(eligible or fits,key=lambda z:(bool(z["cif_lost"]),z["bad_objective"],-z["matched"],-z["gain_mature"]))[0]
arm=preferred["arm"]
# Use an explicit matched computational control for the selected mechanism.
ablation={"deep_trf_rows":"deep_trf_slots","deep_trf_slots":"trf_jac","deep_E":"deep_full",
          "deep_G":"deep_p2","deep_F":"deep_secant","deep_COMB03":"deep_B",
          "deep_COMB01":"deep_B"}.get(arm,"deep_p2")
if ablation in ("trf_jac",chosen):
    ablation="deep_full" if arm=="deep_trf_slots" else ("deep_p4" if chosen!="deep_p4" else "deep_p8")
# The ordinary TRF arm is also the identical-solver kernel-removal control
# for the slot-only candidate. Keep the independent full projected arm as a second reference.
mat_mature=min(("trf_jac",chosen),key=lambda v:sum(a[i,v]["wall"] for i in range(40)))
ns=math.ceil((2.802*preferred["sample_variance"]/math.log(1/.95))**2)
size=max(64,min(96,ns))
reservoir=json.loads((e/"confirmation/external_geometry_reservoir.local.json").read_text())
q=reservoir[:size]
assert len(q)==size
assert len({x["composition"] for x in q})==size
assert len({x["quotient_family"] for x in q})==size
stage=e/"confirmation"
queue=stage/"D_confirm.local.json"
with queue.open("x") as f:
    f.write(json.dumps(q,indent=2)+"\n")
mode="FORMAL_CANDIDATE" if eligible else "TECHNICAL_EXTERNAL_VALIDATION"
result=dict(scope=mode,preferred=preferred,development_arms=fits,selected_fixed=chosen,
            strongest_end_to_end_mature=mat_mature,new_arm=arm,ablation=ablation,
            arms=["b3","trf_jac",chosen,"broyden",arm,ablation],n=size,
            uncapped_power_sample=ns,power_target_proportional_gain=.05,
            smallest_detectable_at_n=1-math.exp(-2.802*preferred["sample_variance"]/math.sqrt(size)),
            cohort_sha256=sha256(queue.read_bytes()).hexdigest())
assert len(set(result["arms"]))==6,result["arms"]
(stage/"execution_lock.json").write_text(json.dumps(result,indent=2)+"\n")
files=[stage/"D_confirm.local.json",stage/"execution_lock.json",e/"Independent_Confirmation_Protocol.md",
    *(e/"source"/x for x in ("worker.py","trf_updates.py","deep_solver.py","stage2_residual.py","trust_steps.py","lock_external.py"))]
(stage/"execution_lock.sha256").write_text("".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(e)}\n" for p in files))
print(json.dumps(result,indent=2))
