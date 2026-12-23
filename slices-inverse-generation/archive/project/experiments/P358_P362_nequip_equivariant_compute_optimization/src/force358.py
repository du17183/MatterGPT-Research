"""Same frozen energy graph with explicit positions+strain and edge VJP implementations."""
from time import perf_counter_ns
import torch
from ase import Atoms

KEYS=("total_energy","forces","stress")

def ase_atoms(state):
    return Atoms(numbers=state["numbers"],positions=state["positions"],cell=state["cell"],pbc=state["pbc"])

def clone(data):
    return {k:v.detach().clone() for k,v in data.items()}

def plain():
    from slices.relax_backends import get_calculator
    torch.set_num_threads(1)
    return get_calculator("S","cpu")[0]

def raw_script():
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    path=next((root/"runtime/cache/nequip").glob("NequIP-OAM-S-*.pth"))
    return torch.jit.load(str(path),map_location="cpu").eval()

def bare_input(data,need_grad=True):
    if any(k in data for k in ("batch","edge_vectors","_displacement")):
        raise ValueError("Expected unbatched ASE input")
    d=data.copy()
    rt=d["pos"].detach().requires_grad_(need_grad)
    cell=d["cell"].view(3,3)
    delta=torch.zeros((3,3),dtype=rt.dtype,device=rt.device,requires_grad=need_grad)
    sym=(delta+delta.T)*.5
    d["pos"]=rt+(rt.view(-1,3,1)*sym).sum(1)
    d["cell"]=(cell+(cell.view(3,3,1)*sym).sum(1)).view(1,3,3)
    d["_displacement"]=delta
    return d,rt,cell,delta

def native(model,data):
    out=model(clone(data))
    return {k:out[k].detach() for k in KEYS}

def split(model,data,layerwise=False,edit=None,energy_graph=None):
    st=perf_counter_ns()
    d,rt,cell,delta=bare_input(data)
    prep=perf_counter_ns()-st
    fwd=perf_counter_ns()
    kp=[]
    if layerwise or edit is not None:
        for name,layer in model.model.func.named_children():
            interval=perf_counter_ns()
            state=layer(d)
            duration=perf_counter_ns()-interval
            old=d;d=state
            if edit is not None:d=edit(name,d)
            if layerwise:
                modified=[(k,v) for k,v in d.items() if k not in old or v.data_ptr()!=old[k].data_ptr()]
                kp.extend((name,k,list(v.shape),str(v.dtype),bool(v.requires_grad),v.numel()*v.element_size(),duration) for k,v in modified)
    else:
        d=(energy_graph if energy_graph is not None else model.model.func)(d)
    e=d["total_energy"]
    forward=perf_counter_ns()-fwd
    bwd=perf_counter_ns()
    g,s=torch.autograd.grad(e.sum(),(rt,delta),create_graph=False,retain_graph=False)
    backward=perf_counter_ns()-bwd
    t=perf_counter_ns()
    stress=s.view(1,3,3)/torch.abs(torch.linalg.det(cell.view(1,3,3))).view(1,1,1)
    ans={"total_energy":e.detach(),"forces":-g.detach(),"stress":stress.detach()}
    return ans,dict(prep_ns=prep,forward_ns=forward,backward_ns=backward,post_ns=perf_counter_ns()-t,op_calls=kp)

def edges(data):
    i,j=data["edge_index"]
    r=data["pos"];cell=data["cell"].view(3,3)
    s=data["edge_cell_shift"]
    v=r.index_select(0,j)-r.index_select(0,i)+torch.sum(s.view(-1,3,1)*cell,1)
    return v.clone(),i,j

def edge_vjp(model,data,virial="ordered"):
    v,i,j=edges(data)
    d=data.copy()|{"edge_vectors":v.requires_grad_()}
    w=model.model(d)
    a=w["edge_forces"]
    # Serialized alternate branch stores dE/de, before the negative position pullback.
    f=torch.zeros_like(data["pos"]).index_add_(0,i,a)-torch.zeros_like(data["pos"]).index_add_(0,j,a)
    if virial=="matmul":
        h=v.T@a
    else:
        h=(v[:,:,None]*a[:,None,:]).sum(0)
    stress=(h+h.T)*.5/torch.linalg.det(data["cell"].view(3,3)).abs()
    return dict(total_energy=w["total_energy"].detach(),forces=f.detach(),stress=stress.detach().view(1,3,3))

def error(a,b):
    d={k:a[k]-b[k] for k in KEYS}
    good=all(torch.isfinite(x).all().item() for x in d.values())
    return dict(bitwise=all(torch.equal(a[k],b[k]) for k in KEYS),finite=good,
        energy_abs=float(d["total_energy"].abs().max()),force_mae=float(d["forces"].abs().mean()),
        force_max=float(d["forces"].abs().max()),stress_max=float(d["stress"].abs().max()))

def make_tp_data(model,d):
    """Compute exact internal input of each native product without changing network weights."""
    result=[]
    for name,m in model.model.func.named_children():
        if "convnet" in name:
            conv=m.convnet if hasattr(m,"convnet") else None
            if conv is None:
                conv=next((x for key,x in m.named_children() if x.original_name=="InteractionBlock"),None)
            if conv is None:raise RuntimeError(f"InteractionBlock not located for {name}")
            i,j=d["edge_index"]
            f=conv.linear_1(d["node_features"][:len(d["pos"])],None,None)
            if conv.scatter_norm_factor is not None:f=f*conv.scatter_norm_factor
            s=conv.tp_scatter
            result.append((name,s,conv.edge_mlp(d["edge_embedding"]),f,d["edge_attrs"],i,j))
        d=m(d)
    return result


def edge_vjp_replay(model,data):
    d,p,cell,delta=bare_input(data)
    v,i,j=edges(d)
    payload=data.copy()|{"edge_vectors":v.detach().requires_grad_(True)}
    out=model.model(payload)
    q=out["edge_forces"]
    gp,gs=torch.autograd.grad(v,(p,delta),grad_outputs=q,create_graph=False,retain_graph=False)
    return dict(total_energy=out["total_energy"].detach(),forces=-gp.detach(),
                stress=gs.detach().view(1,3,3)/torch.linalg.det(cell).abs())
