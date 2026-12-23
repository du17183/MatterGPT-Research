"""Separate closure opportunities and token roles, preserving per-crystal inference units."""
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import norm
from p146 import *
from model141 import EOS
from stats146 import simple_bootstrap

def main():
    t=SEC["E"]
    models={r:np.load(t/f"{r}_complete_logits_and_masks.npz",allow_pickle=False) for r in ("T0","C_MLE","T01")}
    masks={}
    for name,z in models.items():
        keys={k.removesuffix("_legal") for k in z.files if k.endswith("_legal")}
        for k in keys:
            m=z[k+"_legal"];v=z[k+"_next"]
            if k in masks:
                assert np.array_equal(m,masks[k][0]) and np.array_equal(v,masks[k][1])
            else:masks[k]=(m,v)
    roles=defaultdict(list)
    crisp=defaultdict(list)
    for r in csv_rows(t/"P146E_Conditional_Logit_Response.csv"):
        j=int(r["position"]);m,n=masks[r["id"]]
        phase=r["phase"]
        if phase=="atoms":role="atom_element_choice"
        else:role={"header":"lattice_header","second":"endpoint_second","image":"periodic_image_label","eos":"actual_EOS"}.get(phase,"endpoint_first")
        if phase=="atoms":
            from model141 import rng_vocab
            degree={rng_vocab[str(x)] for x in range(20) if str(x) in rng_vocab}
            role="edge_start_after_declaration" if int(n[j]) in degree else "atom_element_choice"
        if phase=="edge" and m[j,EOS]:role="closure_continue_choice"
        g=(r["model"],r["axis"],role,r["id"],"varying" if int(r["legal_n"])>1 else "forced")
        z={k:float(r[k]) for k in ("JS_full","JS_legal","top1_full_changed","top1_legal_changed","valid_TV_unconditioned","invalid_TV_unconditioned",
            "legal_mass_change","legal_mass_low","legal_mass_high")}
        roles[g].append(z)
        if int(r["legal_n"])>1 and role!="actual_EOS":crisp[r["model"],r["axis"],r["id"]].append(z)
    phased=[];summary=[]
    v0=defaultdict(list)
    for (a,b,c,d,e),rec in roles.items():
        v0[a,b,c,e].append(dict(id=d,n=len(rec),**{k:float(np.mean([r[k] for r in rec])) for k in rec[0]}))
    for (a,b,c,d),r in sorted(v0.items()):
        x=[v["JS_legal"] for v in r];y=[v["JS_full"] for v in r]
        dv,l,h=simple_bootstrap(x,y)
        ss=dict(model=a,property=b,event=c,support=d,crystals=len(r),positions=sum(v["n"] for v in r),legal_minus_full=dv,lo=l,hi=h)
        ss.update({k:float(np.mean([v[k] for v in r])) for k in r[0] if k not in ("id","n")})
        phased.append(ss)
    cr=defaultdict(list)
    for (a,b,k),vv in crisp.items():
        cr[a,b].append(dict(id=k,n=len(vv),**{f:np.mean([r[f] for r in vv]) for f in vv[0]}))
    for (a,b),r in sorted(cr.items()):
        x=[v["JS_legal"] for v in r];y=[v["JS_full"] for v in r]
        dv,l,h=simple_bootstrap(x,y,relative=True)
        vf=np.mean([v["valid_TV_unconditioned"] for v in r]);iv=np.mean([v["invalid_TV_unconditioned"] for v in r])
        summary.append(dict(model=a,property=b,crystals=len(r),choice_positions=sum(v["n"] for v in r),
            full_JS=np.mean(y),legal_JS=np.mean(x),legal_vs_full_relative=dv,lo=l,hi=h,
            illegal_fraction=iv/(vf+iv),legal_mass=np.mean([(v["legal_mass_low"]+v["legal_mass_high"])/2 for v in r]),
            top1_changed=np.mean([v["top1_legal_changed"] for v in r])))
    table(t/"P146E_Phased_Choices_CrystalBootstrap.csv",phased)
    table(t/"legal_full_js_group_summary.csv",summary)
    print(summary,flush=True)
if __name__=="__main__":main()
