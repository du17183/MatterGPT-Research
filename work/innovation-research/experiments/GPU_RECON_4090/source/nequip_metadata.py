"""Verify exact stored tensors and compiled metadata without executing GPU kernels."""
import argparse
import hashlib
import json
from pathlib import Path
import torch
from nequip.model.inference_models.torchscript import load_torchscript_model
from nequip.nn import graph_model
from nequip.utils.global_state import TF32_KEY

p=argparse.ArgumentParser()
p.add_argument("output",type=Path)
p.add_argument("models",nargs="+",type=Path)
a=p.parse_args()
result={}
for path in a.models:
    extras={k:"" for k in (graph_model.R_MAX_KEY,graph_model.TYPE_NAMES_KEY,graph_model.PER_EDGE_TYPE_CUTOFF_KEY,TF32_KEY)}
    model=torch.jit.load(str(path),map_location="cpu",_extra_files=extras)
    tuples=[(name,tuple(y.shape),str(y.dtype),hashlib.sha256(y.reshape(-1).contiguous().view(torch.uint8).numpy().tobytes()).hexdigest())
            for name,y in model.state_dict().items()]
    result[path.name]=dict(metadata={k:v.decode() for k,v in extras.items()},tensor_count=len(tuples),
                           tensor_digest=hashlib.sha256(repr(tuples).encode()).hexdigest(),
                           file_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
a.output.write_text(json.dumps(result,indent=2)+"\n")
