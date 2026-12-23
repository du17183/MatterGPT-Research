"""Compare real trained states with initialization and compare fixed/continuous margins."""
from pathlib import Path
import numpy as np
import torch
from p146 import *
from history146 import delta_params

def main():
    torch.set_num_threads(1)
    z=torch.load(INIT["path"],map_location="cpu",weights_only=True)
    init=z.get("model",z)
    work=DATA/"training"
    expected={"B32":[256],"B128":[768],"C_MLE":[128,512,2048,5000],
              "T01_Continuous":[128,512,628],"T01_Fixed":[128,512,628],
              "T01_MLE":[128,512,628],"T01_NCE":[128,512,628],"T01_MLE_single":[384,628]}
    results=[]
    for name,steps in expected.items():
        for t in steps:
            ck=work/name/f"step_{t:05d}.pt"
            q=torch.load(ck,map_location="cpu",weights_only=True)
            assert set(q["model"])==set(init)
            results.extend(r|{"step":t,"checkpoint_sha256":sha(ck)} for r in delta_params(name,q["model"],init,"native"))
    table(ROOT/"data/new_trained_weight_deltas.csv",results)
    d=[]
    for t in (128,512,628):
        ff=work/"T01_Fixed"/f"step_{t:05d}.pt"
        cc=work/"T01_Continuous"/f"step_{t:05d}.pt"
        a=torch.load(ff,map_location="cpu",weights_only=True)["model"]
        b=torch.load(cc,map_location="cpu",weights_only=True)["model"]
        d.extend(r|{"step":t} for r in delta_params("continuous_vs_fixed",b,a,"native"))
    table(SEC["D"]/"weighted_method_vs_fixed_delta.csv",d)
if __name__=="__main__":main()
