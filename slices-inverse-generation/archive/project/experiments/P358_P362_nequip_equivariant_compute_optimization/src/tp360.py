"""Actual archived 0⊗0, 0⊗1 and 1⊗1→0 paths and their CPU alternatives."""
from collections import defaultdict
import json
import math
from time import perf_counter_ns
import torch
import numpy as np
from common358 import A,C,timeit,run_frames,write_csv,put
from force358 import raw_script,plain,ase_atoms,make_tp_data

INV=.57735026918962584

def product0(x,y,w,mode="direct"):
    scalar=(x*w[:,:32])*y[:,:1]
    vector=(x*w[:,32:]).unsqueeze(2)*y[:,None,1:4]
    return torch.cat((scalar,vector.reshape(-1,96)),dim=1)

def product1(x,y,w,mode="direct"):
    scalar=(x[:,:128]*w[:,:128])*y[:,:1]
    z=x[:,128:].reshape(-1,64,3)
    angle=y[:,1:4]*INV
    if mode=="bmm":
        dot=torch.bmm(z,angle[:,:,None]).squeeze(2)
    elif mode=="late":
        dot=(z*y[:,None,1:4]).sum(-1)*INV
    else:
        dot=(z*angle[:,None,:]).sum(2)
    return torch.cat((scalar,w[:,128:]*dot),dim=1)

def execute(fn,x,y,w):
    xs,ys,ws=(z.detach().requires_grad_(True) for z in (x,y,w))
    a=perf_counter_ns()
    v=fn(xs,ys,ws)
    b=perf_counter_ns()
    grad=torch.autograd.grad(v.sum(),(xs,ys,ws),allow_unused=True)
    end=perf_counter_ns()
    return v.detach(),tuple(t.detach() if t is not None else None for t in grad),b-a,end-b

def compare(out,ref):
    u,us,*ticks=out
    r,rs,*old=ref
    n=float((u-r).abs().max())
    m=max((float((a-b).abs().max()) if a is not None and b is not None else float("inf") for a,b in zip(us,rs,strict=True)),default=0.)
    same=torch.equal(u,r) and n==0 and m==0
    return dict(out_abs=n,vjp_abs=m,bitwise=same,forward_ns=ticks[0],backward_ns=ticks[1],
                baseline_forward_ns=old[0],baseline_backward_ns=old[1],finite=math.isfinite(n+m))

def representative(frames):
    out=[]
    for s in ("fast","slow","failure"):
        subset=sorted([x for x in frames if x[0]["stratum"]==s],key=lambda a:a[0]["n"])
        if not subset:continue
        out.extend(subset[i] for i in sorted(set((0,len(subset)//2,len(subset)-1))))
    return out

def main():
    calc=plain();m=raw_script();rows=[];tplan=[]
    case_rows=representative(list(run_frames()))
    aot=None;tested_aot=False
    for r,x in case_rows:
        d=calc.atoms_to_data(ase_atoms(x[0]))
        for name,s,w,node,y,dst,src in make_tp_data(m,d):
            xv=node[src]
            base=dict(case_id=r["case_id"],stratum=r["stratum"],layer=name,edges=len(y),input_channels=xv.shape[-1],
                      irrep_paths=len(s.instructions),device="cpu")
            prod=product0 if name=="layer0_convnet" else product1
            ref,_=timeit(execute,s.tp,xv,y,w,n=3)
            def sample(f,mode,tag):
                a,_=timeit(execute,f,xv,y,w,n=3)
                z=base|dict(id=tag,variant=mode,**compare(a,ref),scope="true per-edge product and local reverse")
                rows.append(z)
                return a
            dot=sample(prod,"explicit","K01")
            if name=="layer1_convnet":
                mm=sample(lambda x,y,w:prod(x,y,w,"bmm"),"batch_gemm","K01")
                sample(lambda x,y,w:prod(x,y,w,"late"),"cg_factor_last","K04")
            else:
                mm=dot
                sample(prod,"scalar_outer_identity","K04")
            # Cost planner uses measured joint product and local VJP, not the full model.
            tplan.append(base|dict(direct_ns=dot[2]+dot[3],matmul_ns=mm[2]+mm[3],native_ns=ref[2]+ref[3]))
            # The actual inputs are recorded before the product, with per-edge radial weights.
            norm_rows=(w.detach()==0)
            zero_channels=(norm_rows.all(dim=0)).sum()
            const_y=bool(torch.equal(y[:,0],torch.ones_like(y[:,0])))
            def analytic_immut(x,y,w):
                # Detach only the mathematically constant l=0 harmonic channel.
                y=torch.cat((y[:,:1].detach(),y[:,1:]),dim=1)
                return prod(x,y,w)
            proposed,_=timeit(execute,analytic_immut,xv,y,w)
            compare_const=compare(proposed,ref)
            rows.append(base|dict(id="K02",variant="immutable_y0",scope="operand VJP mismatch of Y0 is expected; model path tested independently",
                scalar_channel_constant=const_y,**compare_const))
            rows.append(base|dict(id="K03",variant="zero-weight eligibility",scope="exact static absence not inferred from small weights",
                eligible_paths=sum(bool(w.detach()[:,(0 if i==0 else w.shape[1]//2): (w.shape[1]//2 if i==0 else w.shape[1])].eq(0).all()) for i in range(2)),
                all_zero_channels=int(zero_channels),earliest_reference_ns=ref[2],frozen_weight_zero_fraction=float(norm_rows.float().mean())))
            def aggregate(which,x,y,w):
                x=x.detach().requires_grad_(True);y=y.detach().requires_grad_(True);w=w.detach().requires_grad_(True)
                start=perf_counter_ns()
                if which=="full":z=s(x,y,w,dst,src)
                else:
                    z=x.new_zeros((len(x),s.tp._compiled_main_left_right(x[src[:1]],y[:1],w[:1]).shape[-1]))
                    for k in range(0,len(src),128):
                        sel=slice(k,min(k+128,len(src)))
                        msg=s.tp(x[src[sel]],y[sel],w[sel])
                        z.index_add_(0,dst[sel],msg)
                end=perf_counter_ns()
                grad=torch.autograd.grad(z.square().sum(),(x,y,w))
                return z.detach(),tuple(k.detach() for k in grad),end-start,perf_counter_ns()-end
            aref,_=timeit(aggregate,"full",node,y,w)
            alt,_=timeit(aggregate,"chunk",node,y,w)
            rows.append(base|dict(id="K06",variant="ordered_chunk_128",scope="actual edge destinations, gradients shown for all three operands",
                buffer_bound_baseline_bytes=int(len(y)*aref[0].shape[-1]*4),
                buffer_bound_variant_bytes=int(min(128,len(y))*aref[0].shape[-1]*4),**compare(alt,aref)))
            for i,j,k,mode,train in s.instructions:
                l=s.irreps_mid[k][1][0]
                lanes=32
                comp=2*l+1
                nchan=s.irreps_mid[k][0]
                rows.append(base|dict(id="K08",variant=f"analytical_path_{i}_{j}_{k}",scope="measured workload shape; GPU inaccessible",
                    irrep_components=comp,path_channels=nchan,assumed_warp=lanes,
                    separate_warp_lane_utilization=comp/lanes,packed_tail_lane_utilization=nchan*comp/(math.ceil(nchan*comp/lanes)*lanes),
                    status="HARDWARE_BLOCKED"))
            v,sv,u=torch.linalg.svd(w.detach(),full_matrices=False)
            wt=(v[:,:2]*sv[:2])@u[:2]
            degraded=s.tp(xv,y,wt)
            rows.append(base|dict(id="K16",variant="oracle_rank2_weight",scope="SVD cost and already evaluated radial weights prevent claiming speedup",
                 relative_weight_error=float(torch.linalg.norm(wt-w.detach())/torch.linalg.norm(w.detach())),
                 output_abs=float((degraded-ref[0]).abs().max()),numerical_rank=int(torch.linalg.matrix_rank(w.detach()))))
            threshold=torch.quantile(w.detach().abs().flatten(),.25)
            wt=torch.where(w.abs()<threshold,0.,w)
            # Exact bilinearity in w. This is a reachable bound on output only.
            residual=s.tp(xv,y,torch.ones_like(w))
            dw=(w.detach()-wt.detach()).abs().max()
            bound=float(dw*torch.linalg.norm(residual.detach()))
            ob=s.tp(xv,y,wt)
            value=float(torch.linalg.norm(ob-ref[0]))
            rows.append(base|dict(id="K17",variant="quartile_sparsification",scope="value bound only; derivative of removed radial w unbounded",
                output_l2=value,output_l2_bound=bound,removed_fraction=float((wt.detach()==0).float().mean()),force_certificate=False))
            if not tested_aot and name=="layer1_convnet":
                tested_aot=True
                try:
                    build=perf_counter_ns()
                    aot=torch.compile(product1,backend="aot_eager",fullgraph=True,dynamic=False)
                    ans=execute(aot,xv,y,w)
                    elapsed=perf_counter_ns()-build
                    a=sample(aot,"aot_eager","K01")
                    rows[-1].update(cold_compile_ns=elapsed,compiled_device="cpu")
                except Exception as e:
                    rows.append(base|dict(id="K01",variant="aot_eager",status="IMPLEMENTATION_BLOCKED",error=repr(e)))
            write_csv(C/"tp_small_partial.csv",rows)
    plan=[]
    for z in tplan:
        peers=[v for v in tplan if v["layer"]==z["layer"] and v["case_id"]!=z["case_id"]]
        by=sorted(peers,key=lambda v:abs(v["edges"]-z["edges"]))
        use=min(("direct_ns","matmul_ns"),key=lambda opt:np.median([v[opt] for v in by[:3]]))
        plan.append(z|dict(id="K10",variant="leave_one_structure_out_shape_plan",selected=use,candidate_ns=z[use],
              oracle_ns=min(z["direct_ns"],z["matmul_ns"]),scope="actual CPU local costs, no deployment claim"))
    write_csv(C/"tp_small.csv",rows)
    write_csv(C/"tp_cost_plan.csv",plan)
    print("TP trials",len(rows),len(plan),flush=True)
if __name__=="__main__":main()
