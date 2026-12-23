"""Separate cross-request GFN and local curvature checks on existing cases."""
import csv
import gzip
import json
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
from slices.core import SLICES,run_gfnff_helper
from geometry import GeometryObjective
from report338 import R,tablewrite
from numerics import args_array
from dependency import P314

def cross():
    d=P314/"manifests/d14_vendor_identity.csv"
    pairs=[z for z in csv.DictReader(d.open()) if z["same_raw"]=="False"]
    source=R.parent/"P95_reconstruction_property_bottleneck_attribution/manifests/history_rows.json"
    history={p["id"]:p for p in json.loads(source.read_text())}
    results=[]
    for r in pairs:
        raw=[history[r[k]]["raw"] for k in ("case_id","source")]
        tapes=[]
        toward=[]
        for v in raw:
            s=SLICES(relax_model="none")
            s.from_SLICES(v,strategy=4,fix_duplicate_edge=True)
            nbf,center=s.get_nbf_blist()
            tapes.append((nbf,center.tolist()))
            t=perf_counter();q=run_gfnff_helper(nbf)
            toward.append((q,perf_counter()-t))
        assert raw[0]!=raw[1]
        match=(tapes[0][0]==tapes[1][0])
        equal=toward[0][0]==toward[1][0]
        assert not match or equal
        results.append(dict(pair=r["case_id"],source=r["source"],source_known_from_P337=True,raw_equal=False,
            nbf_equal=match,vendor_equal=equal,centre_slots_equal=tapes[0][1]==tapes[1][1],gfna_s=toward[0][1],gfnb_s=toward[1][1]))
    tablewrite(R/"P339_computation_dependency_reuse/P339_Cross_Request_Regression.csv",results)
    print("Cross-request actual vendor",len(results),sum(r["vendor_equal"] for r in results),flush=True)

def curvature():
    D=R/"P338_d01_p6_fair_comparison/replays"
    rows=[]
    for trace in sorted(D.glob("d_*/cold/B0/solver_trace.json.gz")):
        t=json.loads(gzip.open(trace,"rt").read())
        z=GeometryObjective(args_array(t["args"]))
        lo,hi=np.asarray(t["opts"]["bounds"]).T
        for phase,x in (("initial",np.clip(t["x0"],lo,hi)),("terminal",np.asarray(t["output"]["x"]))):
            branch=z.branch_signature(x)
            free=np.flatnonzero((x>lo+3e-6)&(x<hi-3e-6))
            if len(free)<2:
                rows.append(dict(case_id=trace.parents[2].name,phase=phase,free_count=len(free),status="TOO_FEW_FREE"))
                continue
            def stencil(step):
                blocks=[]
                changes=0
                for j in free:
                    a=x.copy();b=x.copy();a[j]-=step;b[j]+=step
                    changes+=int(not np.array_equal(branch,z.branch_signature(a)) or not np.array_equal(branch,z.branch_signature(b)))
                    blocks.append((z.analytic(b)[1][free]-z.analytic(a)[1][free])/(2*step))
                return np.column_stack(blocks),changes
            A,ca=stencil(3e-6)
            B,cb=stencil(1.5e-6)
            if not np.isfinite(B).all():
                rows.append(dict(case_id=trace.parents[2].name,phase=phase,free_count=len(free),status="NONFINITE"));continue
            H=(B+B.T)*.5
            eig=np.linalg.eigvalsh(H)
            safe=max(1e-12,np.max(np.abs(eig))*1e-12)
            active=np.abs(eig)>safe
            diagonal=np.maximum(np.abs(np.diag(H)),safe)
            norm=H/np.sqrt(diagonal[:,None]*diagonal[None,:])
            off=np.abs(norm[np.triu_indices(len(free),1)])
            rows.append(dict(case_id=trace.parents[2].name,phase=phase,free_count=len(free),status="SAME_BRANCH" if max(ca,cb)==0 else "BRANCH_CHANGED",
                branch_changes=max(ca,cb),normalized_hessian_asymmetry=float(np.linalg.norm(B-B.T)/max(np.linalg.norm(B),1e-20)),
                stencil_relative_disagreement=float(np.linalg.norm(A-B)/max(np.linalg.norm(B),1e-20)),negative_eigenvalues=int((eig<-safe).sum()),
                spectrum_abs_ratio=(np.abs(eig[active]).max()/np.abs(eig[active]).min() if active.any() else None),
                curvature_offdiag_median=float(np.median(off)),curvature_offdiag_max=float(off.max()),
                spectrum_small_abs=int((~active).sum()),native_derivative_proof=False))
    tablewrite(R/"P340_lbfgsb_gfnff_algorithm_analysis/P340_Local_Curvature.csv",rows)
    print(len(rows),"local finite difference of P6 analytic gradients",flush=True)

if __name__=="__main__":
    {"cross":cross,"curvature":curvature}[sys.argv[1]]()
