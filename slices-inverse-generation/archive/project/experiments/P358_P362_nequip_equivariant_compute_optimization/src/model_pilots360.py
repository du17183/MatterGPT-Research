"""Force, rounding, conservative transforms and curvature tests on the frozen OAM-S archive."""
import math
from collections import Counter
from time import perf_counter_ns
import numpy as np
import torch
from common358 import C,run_frames,timeit,write_csv
from force358 import ase_atoms,plain,raw_script,native,bare_input,edges,split,error,edge_vjp,edge_vjp_replay
from tp360 import representative,product0,product1

class RadialAngular(torch.autograd.Function):
    """Unit-vector tangent projection and radial contribution in one edge VJP."""
    @staticmethod
    def forward(ctx,v):
        length=torch.linalg.vector_norm(v,dim=1,keepdim=True)
        if (length<=1e-12).any():
            raise ValueError("Coincident edge guard; native branch required")
        n=v/length
        ctx.save_for_backward(n,length)
        return n*math.sqrt(3),length

    @staticmethod
    def backward(ctx,h,g):
        n,length=ctx.saved_tensors
        tangent=h-n*(h*n).sum(1,keepdim=True)
        return tangent*(math.sqrt(3)/length)+n*g

def model_input_with(data,p,strain):
    typ=data.copy()
    cell=data["cell"].view(3,3)
    sym=(strain+strain.T)*.5
    typ["pos"]=p+(p.view(-1,3,1)*sym).sum(1)
    typ["cell"]=(cell+(cell.view(3,3,1)*sym).sum(1)).view(1,3,3)
    return typ

def full_variant(model,data,which):
    d,pos,cell,delta=bare_input(data)
    for name,layer in model.model.func.named_children():
        if name=="spharm" and which=="radial":
            v,_,_=edges(d)
            y,r=RadialAngular.apply(v)
            d=d|{"edge_attrs":torch.cat((torch.ones_like(r),y),dim=1).to(torch.float32),
                 "edge_vectors":v,"edge_lengths":r}
        elif "convnet" in name and which in ("identity","radial_cut"):
            c=layer.conv;i,j=d["edge_index"]
            xskip=d["node_features"]
            sc=c.sc(xskip[:len(d["pos"])],d["node_attrs"][:len(d["pos"])],None) if c.use_sc else None
            x=c.linear_1(xskip[:len(d["pos"])],None,None)
            if c.scatter_norm_factor is not None:x=x*c.scatter_norm_factor
            y=d["edge_attrs"]
            w=c.edge_mlp(d["edge_embedding"])
            if which=="identity":
                y=torch.cat((torch.ones_like(y[:,:1]),y[:,1:]),dim=1)
                z=(product0 if name=="layer0_convnet" else product1)(x[j],y,w)
                x=x.new_zeros((len(x),z.shape[-1])).index_add_(0,i,z)
            else:
                threshold=w.detach().abs().median()
                w=torch.where(w.abs()<threshold,torch.zeros_like(w),w)
                x=c.tp_scatter(x,y,w,i,j)
            x=c.linear_2(x[:len(d["pos"])],None,None)
            if sc is not None:x=x+sc
            x=layer.equivariant_nonlin(x)
            d=d|{"node_features":x+xskip if layer.resnet else x}
        else:
            d=layer(d)
            if which=="l1half" and name=="spharm":
                y=d["edge_attrs"];d=d|{"edge_attrs":torch.cat((y[:,:1],y[:,1:].half().float()),dim=1)}
    value=d["total_energy"]
    g,s=torch.autograd.grad(value.sum(),(pos,delta))
    return {"total_energy":value.detach(),"forces":-g.detach(),"stress":s.detach().view(1,3,3)/torch.linalg.det(cell).abs()}

def sparse_pullback(model,data):
    v,i,j=edges(data)
    out=model.model(data|{"edge_vectors":v.requires_grad_()})
    q=out["edge_forces"]
    n=len(data["pos"]);e=len(i)
    idx=torch.arange(e)
    d=torch.ones(e,dtype=q.dtype)
    S=torch.sparse_coo_tensor(torch.stack((torch.cat((i,j)),idx.repeat(2))),torch.cat((d,-d)),(n,e)).coalesce()
    F=torch.sparse.mm(S,q)
    T=v.T@q
    return {"total_energy":out["total_energy"].detach(),"forces":F.detach(),"stress":((T+T.T)*(.5/torch.linalg.det(data["cell"].view(3,3)).abs())).view(1,3,3).detach()}

def exact_saved(energy_model,data,compress):
    counts=Counter()
    # This estimates logical saved bytes; overlapping tensor views may share storage.
    def pack(x):
        counts["saved_tensors"]+=1
        counts["saved_bytes_before"]+=x.numel()*x.element_size()
        if compress and x.dtype==torch.float32 and x.numel()>8:
            h=x.detach().half()
            other=h.float()
            if torch.equal(other,x) and torch.equal(other.signbit(),x.signbit()):
                counts["packed_tensors"]+=1
                counts["saved_bytes_after"]+=h.numel()*h.element_size()
                return h,x.dtype
        counts["saved_bytes_after"]+=x.numel()*x.element_size()
        return x,None
    def unpack(pair):
        x,dtype=pair
        return x if dtype is None else x.to(dtype=dtype)
    with torch.autograd.graph.saved_tensors_hooks(pack,unpack):
        v=native(energy_model,data)
    return v,dict(counts)

def equivariance(calc,atoms,callback):
    def derive(mode):
        z=atoms.copy()
        if mode=="rotation":
            theta=.43
            Q=np.array([[math.cos(theta),math.sin(theta),0],[-math.sin(theta),math.cos(theta),0],[0,0,1]])
        elif mode=="inversion":Q=-np.eye(3)
        else:Q=np.eye(3)
        z.positions[:]=z.positions@Q+np.array([.17,-.2,.12]) if mode=="rotation" else z.positions@Q
        z.set_cell(np.asarray(z.cell)@Q,scale_atoms=False)
        if mode=="translation":z.positions[:]+=np.array([.7,-.26,.25])
        if mode=="permutation":z=z[np.arange(len(z)-1,-1,-1)]
        return z,Q
    init=callback(calc.atoms_to_data(atoms))
    for mode in ("rotation","inversion","translation","permutation"):
        t,Q=derive(mode)
        actual=callback(calc.atoms_to_data(t))
        Q=torch.as_tensor(Q,dtype=init["forces"].dtype)
        F=init["forces"]@Q
        if mode=="permutation":F=F.flip(0)
        st=Q.T@init["stress"]@Q
        yield mode,error(actual,dict(total_energy=init["total_energy"],forces=F,stress=st))

def base_derivative(graph,d,x=None):
    if x is None:x=d["pos"].clone()
    return graph(d|{"pos":x})["total_energy"].sum()

def nonlinear_probes(r,x,model,energy,calc,ref_ns):
    ident=dict(case_id=r["case_id"],stratum=r["stratum"],scope="frozen_energy_graph_fixed_neighbor_identity")
    a=ase_atoms(x[0]);d=calc.atoms_to_data(a)
    pos=d["pos"].detach().requires_grad_(True)
    e=base_derivative(energy,d,pos)
    force=-torch.autograd.grad(e,pos)[0].detach()
    ray=force/force.norm().clamp_min(1e-10)
    for mode in ("forward_ad","reverse_over_reverse"):
        try:
            st=perf_counter_ns()
            if mode=="forward_ad":
                from torch.autograd import forward_ad as ad
                with ad.dual_level():
                    def jvp(v):
                        p=ad.make_dual(pos.detach(),v)
                        return ad.unpack_dual(base_derivative(energy,d,p)).tangent
                    value=jvp(ray)
                    # On the smallest structures measure a full position Jacobian by one JVP per axis.
                    all_der=[]
                    if len(pos)<=4:
                        for q in torch.eye(pos.numel(),dtype=pos.dtype):
                            all_der.append(float(jvp(q.reshape(pos.shape))))
            else:
                _,value=torch.autograd.functional.jvp(lambda p:base_derivative(energy,d,p),(pos,),(ray,))
                all_der=[]
            elapsed=perf_counter_ns()-st
            expected=-float((force*ray).sum())
            full=float(max(abs(np.asarray(all_der)+force.numpy().reshape(-1)))) if all_der else None
            yield ident|dict(id="K12",variant=mode,wall_ns=elapsed,baseline_ns=ref_ns,
                  derivative_abs=abs(float(value)-expected),full_position_jacobian_abs=full,
                  energy_forwards=1+len(all_der),strain_reconstructed=False,operated=True)
        except Exception as err:
            yield ident|dict(id="K12",variant=mode,operated=False,error=repr(err))
    st=perf_counter_ns()
    e=base_derivative(energy,d,pos)
    g=torch.autograd.grad(e,pos,create_graph=True)[0]
    try:
        hv=torch.autograd.grad((g*ray).sum(),pos)[0]
        ht=perf_counter_ns()-st
        for h in (.0005,.002,.008):
            calc_grid=[]
            for factor in (1,-1):
                q=(pos.detach()+factor*h*ray).requires_grad_()
                ce=base_derivative(energy,d,q)
                calc_grid.append(torch.autograd.grad(ce,q)[0])
            fd=(calc_grid[0]-calc_grid[1])/(2*h)
            yield ident|dict(id="K13",variant=f"step_{h}",candidate_ns=ht,relative_l2=float((fd-hv).norm()/hv.norm().clamp_min(1e-12)),
                hessian_symmetry_assumed=True,neighbor_changes_unchecked=True,ray_curvature=float((ray*hv).sum()),operated=True)
    except Exception as err:
        yield ident|dict(id="K13",variant="exact_hvp",operated=False,error=repr(err))
        return
    from slices.relax_backends import _cell_filter
    from ase.optimize import BFGS
    try:
        a.calc=calc
        filt=_cell_filter(a)
        f0=filt.get_forces()
        energy0=a.get_potential_energy()
        geom=filt.get_positions().copy()
        base_step=BFGS(filt,logfile=None)
        # The experimental arm can test a direction, but final acceptance uses the exact same force.
        base_step.step()
        bp=filt.get_positions().copy()
        e0=a.get_potential_energy()
        fB=float(np.linalg.norm(filt.get_forces(),axis=1).max())
        filt.set_positions(geom)
        rayleigh=float((ray*hv).sum())
        scale=np.clip(70./max(1e-12,rayleigh),.25,2.) if rayleigh>0 else .25
        alt=(bp-geom)*scale
        maximum=np.linalg.norm(alt,axis=1).max(initial=0.)
        if maximum>.2:alt*=.2/maximum
        filt.set_positions(geom+alt)
        eN=a.get_potential_energy()
        fN=float(np.linalg.norm(filt.get_forces(),axis=1).max())
        yield ident|dict(id="K14",variant="one_bfgs_direction_with_hvp_Rayleigh",rayleigh=rayleigh,scale=scale,initial_projected_force=float(np.linalg.norm(f0,axis=1).max()),
                baseline_E_change_eV=float(e0-energy0),candidate_E_change_eV=float(eN-energy0),base_max_projected_force=fB,
                candidate_max_projected_force=fN,curvature_extra_ns=ht,exact_candidate_evaluation=True,operated=True)
    except Exception as err:yield ident|dict(id="K14",variant="frozen_BFGS_step",operated=False,error=repr(err))

def main():
    calc=plain();runtime=calc.model;m=raw_script();energy=torch.jit.freeze(m.model.func.eval())
    panel=representative(list(run_frames()))
    rows=[];eq=[];curves=[];cache=[]
    for r,frame in panel:
        a=ase_atoms(frame[0]);data=calc.atoms_to_data(a);ref,tref=timeit(native,runtime,data)
        ident=dict(case_id=r["case_id"],stratum=r["stratum"],atoms=len(a),edges=len(data["edge_index"][0]),device="cpu")
        cand={"K02":lambda d:full_variant(m,d,"identity"),"K05":lambda d:full_variant(m,d,"radial"),
            "K07":lambda d:sparse_pullback(m,d),"K11":lambda d:edge_vjp(m,d),
            "K15":lambda d:full_variant(m,d,"l1half"),"K17":lambda d:full_variant(m,d,"radial_cut")}
        for key,cb in cand.items():
            try:
                ans,t=timeit(cb,data)
                rows.append(ident|dict(id=key,candidate_ns=t,baseline_ns=tref,operated=True,**error(ans,ref)))
                if key=="K11":
                    go,elapsed=timeit(edge_vjp_replay,m,data)
                    rows.append(ident|dict(id="K11",variant="two_stage_original_geometry_pullback",candidate_ns=elapsed,baseline_ns=tref,operated=True,**error(go,ref)))
                for mode,z in equivariance(calc,a,cb):
                    eq.append(ident|dict(id=key,transformation=mode,**z))
            except Exception as ex:
                rows.append(ident|dict(id=key,operated=False,error=repr(ex)))
        for mode,z in equivariance(calc,a,lambda d:native(runtime,d)):
            eq.append(ident|dict(id="B0",transformation=mode,**z))
        (y,stats),b=timeit(exact_saved,runtime,data,False)
        (z,sc),c=timeit(exact_saved,runtime,data,True)
        cache.append(ident|dict(id="K09",original_saved_tensors=stats.get("saved_tensors",0),
             baseline_ns=b,candidate_ns=c,metric_scope="logical saved tensors, not RSS",**sc,**error(y,z)))
        if r["n"]<=12 or not curves:
            curves.extend(nonlinear_probes(r,frame,m,energy,calc,tref))
        write_csv(C/"real_model_accuracy_partial.csv",rows)
    write_csv(C/"real_model_accuracy.csv",rows)
    write_csv(C/"equivariance.csv",eq)
    write_csv(C/"curvature_ad_trials.csv",curves)
    write_csv(C/"activation_memory.csv",cache)
    print("OAM model trials",len(rows),len(eq),len(curves),len(cache),flush=True)
if __name__=="__main__":main()
