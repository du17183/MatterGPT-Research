"""Periodic graph, actual OAM-S, and ASE proposal pilots on the frozen development states."""
from collections import Counter
from itertools import product
from time import perf_counter_ns
import os
import numpy as np
from scipy.linalg import cho_factor,cho_solve,eigh,solve
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components,shortest_path

from common353 import A,B,D,CASE_DIR,bench,csvout,read
from probe354 import atoms_from,result

CUTOFF=4.5
PRECISION=1e-10

def keys(data):
    return np.c_[np.asarray(data["edge_index"]).T,np.asarray(data["edge_cell_shift"],dtype=int)]

def as_set(ary):return set(map(tuple,ary))

def compare(a,b):
    e={k:float(np.max(abs(a[k]-b[k]),initial=0.)) for k in ("forces","stress","total_energy")}
    return all(np.isfinite(v) and v<=PRECISION for v in e.values()),all(a[k].tobytes()==b[k].tobytes() for k in e),e

def eligible_graph(atoms,r):
    """Completeness follows componentwise from fractional range in the dual basis."""
    cell=np.asarray(atoms.cell)
    inv=np.linalg.inv(cell)
    pos=atoms.get_positions()
    frac=pos@inv
    radii=r*np.linalg.norm(inv,axis=0)
    margin=32*np.finfo(float).eps*(np.linalg.cond(cell)+np.max(abs(frac))+r)
    table=[]
    ambiguous=0
    for i,x in enumerate(frac):
        for j,y in enumerate(frac):
            d=y-x
            lo=np.ceil(-radii-d-margin).astype(int)
            hi=np.floor(radii-d+margin).astype(int)
            if any(hi-lo>20):
                raise ValueError("Too many images; fallback needed")
            intervals=[range(lo[k],hi[k]+1) if atoms.pbc[k] else (0,) for k in range(3)]
            trans=np.asarray(list(product(*intervals)),dtype=int).reshape((-1,3))
            if not len(trans):continue
            distances=np.linalg.norm(pos[j]-pos[i]+trans@cell,axis=1)
            ambiguous+=int(np.sum(abs(distances-r)<=margin))
            for t in trans[distances<r]:
                if i!=j or any(t):table.append((i,j,*t))
    return np.asarray(table,dtype=int).reshape((-1,5)),ambiguous

def substitute(data,ary):
    import torch
    rebuilt={k:v.clone() for k,v in data.items()}
    rebuilt["edge_index"]=torch.as_tensor(np.ascontiguousarray(ary[:,:2].T),dtype=data["edge_index"].dtype)
    rebuilt["edge_cell_shift"]=torch.as_tensor(np.ascontiguousarray(ary[:,2:]),dtype=data["edge_cell_shift"].dtype)
    return rebuilt

def spectral_direction(H,f):
    d,V=eigh(H,subset_by_value=(-np.inf,-1e-10),driver="evr")
    direction=solve(H,f,assume_a="sym")
    if len(d):direction-=2*V@((V.T@f)/d)
    return -direction

def native_direction(H,f):
    d,U=np.linalg.eigh(H)
    return -(U@((U.T@f)/np.abs(d)))

def inverse_rank_update(hinv,H,current_pos,previous_pos,current_grad,previous_grad):
    s=current_pos-previous_pos
    y=current_grad-previous_grad
    b=H@s
    a=float(s@y);c=float(s@b)
    if min(a,c)<=1e-10:raise ValueError("curvature denominator")
    # Apply positive update first, so no intermediate singular H-bb'/c when s'y>0.
    hiy=hinv@y
    den=a+float(y@hiy)
    if den<=1e-10:raise ValueError("positive rank-one denominator")
    hnew=hinv-np.outer(hiy,hiy)/den
    hib=hnew@b
    den=c-float(b@hib)
    if den<=1e-10:raise ValueError("negative rank-one denominator")
    return hnew+np.outer(hib,hib)/den

def hessian_records(calc,initial):
    from ase.optimize import BFGS
    from slices.relax_backends import _cell_filter
    class Capture(BFGS):
        def __init__(self,target):
            self.snapshots=[]
            super().__init__(target,logfile=None)
        def prepare_step(self,pos,gradient):
            v=super().prepare_step(pos,gradient)
            self.snapshots.append((self.state.hessian.copy(),np.asarray(pos).ravel().copy(),np.asarray(gradient).ravel().copy(),v[0].copy()))
            return v
    a=initial.copy();a.calc=calc
    opt=Capture(_cell_filter(a))
    # Capture the first at most six proposals; same native fmax and no method interference.
    opt.run(fmax=.2,steps=6)
    return opt.snapshots,opt.nsteps

def main():
    import torch
    from slices.relax_backends import _cell_filter,get_calculator
    os.chdir(D)
    calc,_=get_calculator("S","cpu")
    panel=read(B/"paired_states.json")
    select=[]
    for kind in ("fast","slow","failure"):
        group=sorted([r for r in panel if r["case"]["stratum"]==kind],key=lambda r:r["case"]["n"])
        if group:select.extend(group[i] for i in sorted(set((0,len(group)//2,len(group)-1))))
    variants=[];batch=[]
    def row(code,c,b,n,pass_,**extra):
        variants.append(dict(id=code,case_id=c["case_id"],stratum=c["stratum"],baseline_ns=b,candidate_ns=n,passed=pass_,**extra))
        print(code,c["case_id"],pass_,flush=True)
        csvout(D/"nequip_probes_partial.csv",variants)
    truth={s["case_id"]:s for s in read(A/"profile_summary.json").get("cases",[])}
    for pack in panel:
        c=pack["case"];a=atoms_from(pack["first"]);d=calc.atoms_to_data(a);xy=keys(d)
        u,v=xy[:,:2].T
        k=len(a)
        adj=coo_matrix((np.ones(len(xy)),(u,v)),shape=(k,k)).tocsr()
        num,labels=connected_components(adj,directed=False)
        # Also inspect all states, so a zero-eligibility finding uses 90 real graphs.
        last=atoms_from(pack["last"])
        ld=calc.atoms_to_data(last); lx=keys(ld);i,j=lx[:,:2].T
        n1,_=connected_components(coo_matrix((np.ones(len(i)),(i,j)),shape=(k,k)).tocsr(),directed=False)
        batch.append(dict(case_id=c["case_id"],stratum=c["stratum"],nodes=k,first_edges=len(xy),last_edges=len(lx),first_components=num,last_components=n1,
                      shared_edge_shape=xy.shape==lx.shape,first_last_equal=bool(np.array_equal(xy,lx)),padding_not_used_in_original_single=True))
        if num==1:
            row("Q11",c,None,None,None,eligible=False,components=num,interpretation="real first-state graph connected; no factorized call possible")
        else:
            try:
                old,bt=bench(result,calc,d)
                def decomposed():
                    ff=np.empty_like(old["forces"])
                    en=np.zeros_like(old["total_energy"])
                    ss=np.zeros_like(old["stress"])
                    for label in set(labels):
                        ix=np.flatnonzero(labels==label)
                        sub=result(calc,calc.atoms_to_data(a[ix]))
                        en+=sub["total_energy"];ss+=sub["stress"];ff[ix]=sub["forces"]
                    return dict(forces=ff,total_energy=en,stress=ss)
                cand,nt=bench(decomposed)
                ok,bit,err=compare(old,cand)
                row("Q11",c,bt,nt,ok,eligible=True,components=num,bitwise=bit,**err)
            except Exception as e:row("Q11",c,None,None,False,eligible=True,error=repr(e))
    csvout(B/"P354_Batch_Analysis.csv",batch)
    for pack in select:
        c=pack["case"];a=atoms_from(pack["first"])
        tape=read(CASE_DIR/c["case_id"]/"inputs.json.gz")
        d,dt=bench(calc.atoms_to_data,a)
        xy=keys(d); old,mt=bench(result,calc,d)
        try:
            (ary,amb),rt=bench(eligible_graph,a,CUTOFF)
            same=as_set(xy)==as_set(ary)
            got=result(calc,substitute(d,ary)) if same and not amb else old
            ok,bit,err=compare(old,got)
            row("Q09",c,dt,rt,same and not amb and ok,periodic_edge_set=same,bitwise=bit,cutoff_ambiguous=amb,
                reference_scope="all graph inputs plus original transform; proposed time only includes enumerator",**err)
        except Exception as e:row("Q09",c,dt,None,False,error=repr(e))
        wrap=a.copy()
        seed=np.random.default_rng(353357)
        image=seed.integers(-1,2,size=(len(a),3))
        wrap.positions[:]+=image@a.cell.array
        ref,bt=bench(calc.atoms_to_data,wrap)
        def shift():
            z=xy.copy();z[:,2:]+=image[z[:,0]]-image[z[:,1]]
            moved=substitute(d,z)
            moved["pos"]=ref["pos"].clone()
            return moved
        try:
            shifted,st=bench(shift)
            xor=len(as_set(keys(ref))^as_set(keys(shifted)))
            ok,bit,err=compare(result(calc,ref),result(calc,shifted))
            row("Q10",c,bt,st,ok and not xor,edge_set_symmetric_difference=xor,bitwise=bit,**err)
        except Exception as e:row("Q10",c,bt,None,False,error=repr(e))
        change=np.concatenate([np.flatnonzero(xy[:,0]==i)[::-1] for i in range(len(a))])
        scrambled=substitute(d,xy[change])
        got,rt=bench(result,calc,scrambled);ok,bit,err=compare(old,got)
        row("Q12",c,mt,rt,bit,within_numeric_tolerance=ok,bitwise=bit,**err)
        near=a.copy();near.positions[0,0]+=.002
        dr=calc.atoms_to_data(near)
        got,rt=bench(result,calc,dr)
        u,v=xy[:,:2].T
        adj=coo_matrix((np.ones(len(u)),(u,v)),shape=(len(a),len(a))).tocsr()
        dist=shortest_path(adj,directed=False,unweighted=True,indices=0)
        deltas=np.linalg.norm(got["forces"]-old["forces"],axis=1)
        for h in (1,2,3,4):
            outside=deltas[dist>h]
            row("Q13",c,mt,rt,not (outside>PRECISION).any() if len(outside) else None,hop=h,
                 nonvacuous=len(outside)>0,outside_count=len(outside),max_force_delta_outside=float(outside.max(initial=0.)),
                 edge_set_changed=as_set(keys(dr))!=as_set(xy),interpretation="necessary locality test; timed calls are both native")
        t=perf_counter_ns()
        torch.set_num_threads(2)
        config=perf_counter_ns()-t
        try:got,rt=bench(result,calc,d)
        finally:torch.set_num_threads(1)
        ok,bit,err=compare(old,got)
        row("Q14",c,mt,rt,bit,configuration_ns=config,within_numeric_tolerance=ok,bitwise=bit,**err)
        try:
            history,steps=hessian_records(calc,a)
            for idx,(H,p,f,direction) in enumerate(history):
                orig,ot=bench(native_direction,H,f,repeat=7)
                if np.max(abs(orig-direction),initial=0.)>PRECISION:
                    raise RuntimeError("ASE direction convention differs")
                try:
                    alt,nt=bench(spectral_direction,H,f,repeat=7)
                    diff=float(np.max(abs(alt-orig),initial=0.))
                    row("Q15",c,ot,nt,diff<=PRECISION,optimizer_step=idx,d=len(f),negative_modes=int((np.linalg.eigvalsh(H)<-1e-10).sum()),
                         direction_abs_difference=diff,bitwise=alt.tobytes()==orig.tobytes())
                except (np.linalg.LinAlgError,ValueError) as ex:row("Q15",c,ot,None,False,optimizer_step=idx,error=repr(ex))
                if idx:
                    oldH,oldp,oldf,_=history[idx-1]
                    try:
                        prev=cho_solve(cho_factor(oldH),np.eye(len(f)))
                        reference,otp=bench(lambda:-cho_solve(cho_factor(H),f),repeat=7)
                        def update_path():return -(inverse_rank_update(prev,oldH,p,oldp,f,oldf)@f)
                        predicted,ntp=bench(update_path,repeat=7)
                        delta=float(np.max(abs(predicted-orig),initial=0.))
                        row("Q16",c,otp,ntp,delta<=PRECISION,optimizer_step=idx,d=len(f),direction_abs_difference=delta,
                             inverse_init_excluded=True,bitwise=predicted.tobytes()==orig.tobytes(),full_ase_ns=ot)
                    except (np.linalg.LinAlgError,ValueError) as ex:row("Q16",c,None,None,False,optimizer_step=idx,error=repr(ex),fallback="native ASE")
        except Exception as ex:
            for code in ("Q15","Q16"):row(code,c,None,None,False,error=repr(ex))
        if len(tape["states"])>1:
            next_state=atoms_from(tape["states"][1])
            next_ref,nt=bench(result,calc,calc.atoms_to_data(next_state))
            def linear():
                A0=a.cell.array;A1=next_state.cell.array
                change=np.linalg.solve(A0,A1)
                move=next_state.positions-a.positions@change
                dx=-np.sum(old["forces"]*move)
                ds=abs(np.linalg.det(A0))*np.sum(np.asarray(old["stress"]).reshape(3,3)*(change-np.eye(3)))
                return float(dx+ds)
            prediction,ns=bench(linear)
            true_change=float(np.asarray(next_ref["total_energy"]-old["total_energy"]).item())
            row("Q17",c,nt,ns,np.sign(true_change)==np.sign(prediction),energy_delta_true_eV=true_change,energy_delta_linear_eV=prediction,
                 error_abs_eV=abs(true_change-prediction),certificate_available=False)
        labels_match=np.array_equal(tape["atom_types"],a.numbers)
        def gfn_edges():
            forward=np.c_[tape["edges"],tape["images"]]
            back=np.c_[forward[:,1],forward[:,0],-forward[:,2:]]
            return as_set(np.r_[forward,back])
        go,gt=bench(gfn_edges)
        ground=as_set(xy)
        row("Q18",c,dt,gt,labels_match and go==ground,atom_order_labels_equal=labels_match,
             only_GFN=len(go-ground) if labels_match else None,only_NequIP=len(ground-go) if labels_match else None,
             interpretation="literal indices and cell images, before any possible gauge reconciliation")
        a.calc=calc;calc.reset()
        filt=_cell_filter(a)
        raw,pt=bench(filt.get_forces,repeat=1)
        fr=np.linalg.norm(raw,axis=1).max()
        maxf=np.linalg.norm(old["forces"],axis=1).max()
        row("Q20",c,pt,None,True,projected_max_force=float(fr),xyz_max_force=float(maxf),fmax=.2,
             early_legal=bool(fr<.2),false_skip_if_ignoring_cell=bool(maxf<.2 and fr>=.2),native_already_checks=True)
    csvout(D/"nequip_probes.csv",variants)

if __name__=="__main__":main()
