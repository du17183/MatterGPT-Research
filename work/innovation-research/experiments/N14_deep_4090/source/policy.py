"""Frozen causal controller inference, with an explicit numerical backoff."""
from pathlib import Path
import pickle
import numpy as np


def load_policy(file,device="cpu"):
    if file.suffix==".pickle":
        frozen=pickle.loads(file.read_bytes())
        model,clfs=frozen["model"]
        def scores(features):
            z=(features[-1:]-frozen["mu"])/frozen["sd"]
            if frozen["name"]=="Logistic":
                p=np.zeros((1,2))
                p[:,model.classes_]=model.predict_proba(z)
                cost=-np.log(p.clip(1e-6))[0]
                risk=frozen["base_risk"]
            else:
                cost=model.predict(z)[0]
                risk=np.array([rf.predict_proba(z)[0,list(rf.classes_).index(1)] if 1 in rf.classes_ else 0.
                               for rf in clfs])
            return cost,risk,bool(np.abs(z).max()<7.)
    else:
        import torch
        if device=="cpu":
            torch.set_num_threads(1)
        mdl=torch.jit.load(str(file),map_location=device).eval()
        def scores(features):
            x=np.zeros((1,8,features.shape[1]),dtype=np.float32)
            x[0,-len(features):]=features
            with torch.inference_mode():
                y,risks,valid=mdl(torch.from_numpy(x).to(device))
            return y.detach().cpu().numpy()[0],risks.detach().cpu().numpy()[0],bool(valid[0])
    def choose(features):
        z,risk,valid=scores(features)
        usable=valid and np.isfinite(z).all() and np.isfinite(risk).all()
        allowed=risk<.45
        if not usable or not np.any(allowed) or abs(z[0]-z[1])<.06:
            return False,"reuse"
        best=int(np.argmin(np.where(allowed,z,np.inf)))
        return True,("reuse","full")[best]
    return choose
