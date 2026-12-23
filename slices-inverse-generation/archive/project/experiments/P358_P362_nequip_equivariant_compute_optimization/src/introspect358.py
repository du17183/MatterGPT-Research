"""Extract the compiled model's actual metadata, named graph and tensor identities."""
import json, sys, re
from hashlib import sha256
from importlib.metadata import PackageNotFoundError,version
from pathlib import Path
import torch
from slices.relax_backends import get_calculator

root=Path(__file__).resolve().parents[1]
audit=next(root.glob("P358_*"))

def attr(x,k):
    try:
        a=getattr(x,k)
        if torch.is_tensor(a):return dict(shape=list(a.shape),dtype=str(a.dtype),value=a.tolist() if a.numel()<=24 else None)
        return json.loads(json.dumps(a))
    except (AttributeError,TypeError,ValueError,RuntimeError):
        try:return str(getattr(x,k))
        except (AttributeError,RuntimeError):return None

def main():
    torch.set_num_threads(1)
    calc,file=get_calculator("S","cpu")
    from force358 import raw_script
    model=raw_script()
    top=model.model.func
    print("compiled",file,model.original_name,model.training,"module order",list(top._modules.keys()))
    attrs=("r_max","lmax","_lmax","l_max","normalize","normalization","num_bessels","num_basis","irreps_in","irreps_out",
           "irreps_in1","irreps_in2","instructions","weight_numel","shared_weights","internal_weights","use_sc","do_derivatives","training",
           "work_normalization","avg_num_neighbors","out_mask","normalize_edge","type_names","feature_irreps_in","irreps_edge_attr","irreps_mid","irreps_edge_sh","model_input_fields","model_dtype","in_features","out_features","n_radial")
    md=[]
    for name,m in model.named_modules():
        keys={k:a for k in attrs if (a:=attr(m,k)) is not None}
        if name.count(".")<3 or "TensorProduct" in m.original_name or "_compiled_main" in name or "sph" in name:
            print(name,m.original_name,str(keys)[:2200],flush=True)
        md.append(dict(name=name,type=m.original_name,info=keys,
                       parameters={k:attr(m,k) for k,_ in m.named_parameters(recurse=False)},
                       buffers={k:attr(m,k) for k,_ in m.named_buffers(recurse=False)}))
    versions={}
    for name in ("torch","nequip","e3nn","matscipy","ase","cuequivariance","cuequivariance-torch","openequivariance","triton","opt_einsum"):
        try:versions[name]=version(name)
        except PackageNotFoundError:versions[name]=None
    parameters={k:dict(dtype=str(v.dtype),shape=list(v.shape),numel=v.numel()) for k,v in model.named_parameters()}
    (audit/"compiled_structure.json").write_text(json.dumps(dict(name=file,order=list(top._modules.keys()),modules=md,versions=versions,parameters=parameters),indent=2)+"\n")
    (root/"model_source"/"GraphModel.unfrozen.ir.txt").write_text(str(model.graph)+"\n")
    (root/"model_source"/"GraphModel.frozen.ir.txt").write_text(str(calc.model.inlined_graph)+"\n")
    (root/"model_source"/"EnergyGraph.ir.txt").write_text(str(top.graph)+"\n")
    (root/"model_source"/"EnergyGraph.inlined.ir.txt").write_text(str(top.inlined_graph)+"\n")
if __name__=="__main__":main()
