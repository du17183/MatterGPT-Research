"""Export the already trained checkpoint with device-neutral initial states."""
import ast
from pathlib import Path
import sys
import numpy as np
import torch
from torch import nn

lab=Path(sys.argv[1])
torch.set_num_threads(1)
torch.backends.mha.set_fastpath_enabled(False)
text=(lab/"source/train_controllers.py").read_text()
tree=ast.parse(text)
model_def=next(r for r in tree.body if isinstance(r,ast.ClassDef) and r.name=="Controller")
model_text=ast.get_source_segment(text,model_def).replace(
    "self.layers(z)[0][:,-1,:]","self.layers(z,z.new_zeros((1,z.shape[0],40)))[0][:,-1,:]")
destination=lab/"models/portable"
destination.mkdir(exist_ok=True)
for base in ("GRU","Transformer"):
    for p in sorted((lab/"models").glob(f"{base}_*.weights")):
        stat=torch.load(p,map_location="cpu",weights_only=True)
        scope=dict(torch=torch,nn=nn,stack_dim=stat["mu"].numel(),mu=stat["mu"].numpy(),
                   sd=stat["sd"].numpy(),mean=stat["y_mean"].numpy(),scale=stat["y_scale"].numpy())
        exec(model_text,scope)
        model=scope["Controller"](base)
        model.load_state_dict(stat)
        original=torch.jit.load(str(p.with_suffix(".pt")),map_location="cpu").eval()
        model.eval()
        case=torch.randn((3,8,stat["mu"].numel()))
        with torch.inference_mode():
            graph=torch.jit.trace(model,case,check_trace=False)
            for a,b in zip(original(case),graph(case)):
                assert torch.equal(a,b) if a.dtype==torch.bool else torch.allclose(a,b,atol=1e-5,rtol=1e-5)
        graph.save(str(destination/p.with_suffix(".pt").name))
