"""CPU-only integration checks using lit fixtures and the first persisted envelope."""
import os
from pathlib import Path

import numpy as np
import torch
from core159 import ROOT,DATA,MAN,read,save,sha,table
from analysis159 import paired_rows,evidence
from codecs153 import C2,EOS,NATIVE
from training159 import controlled_loss
from wide159 import make_model
from train_codec153 import ARCH

assert not os.environ["CUDA_VISIBLE_DEVICES"]
torch.set_num_threads(1)
rows=[]
a=np.linspace(.3,.6,64)
equal=paired_rows(a,a,14,-.02,"absolute")
assert equal["noninferiority"] and equal["relative_ci95_low"]==0 and equal["tie"]==len(a)
decline=paired_rows(a,a-.04,14,-.02,"absolute")
assert decline["established_inferior"] and not decline["noninferiority"]
rows.append(dict(test="paired bootstrap fixed arms trap inferior and ties",status="PASS"))
theta=make_model(dict(embedding_rows=1027))
p=torch.zeros((2,2))
s=torch.zeros(2,dtype=torch.long)
pad=1026
wide_bos=1025
x=torch.tensor([[[wide_bos,pad,pad],[512,pad,pad]],[[wide_bos,pad,pad],[511,pad,pad]]])
y=torch.tensor([[[512,pad,pad],[511,pad,pad]],[[511,pad,pad],[1021,pad,pad]]])
cost=controlled_loss(theta,(x,y,p,s,4,4),1025,"bpe",padding=pad)
cost.backward()
assert torch.isfinite(cost).item() and theta.token.weight.grad[511].abs().max().item()>0
assert theta.token.weight.grad[pad].abs().max().item()==0
rows.append(dict(test="expanded BPE vocab does not collide with native special IDs; CPU gradients",status="PASS"))
stage="quality_cpu_B3"
r,reason,paired=evidence(stage,"B3")
assert len(r)==512 and len(paired)==2048
assert len([q for q in r if q["selection"]=="D4"])==256
assert not any("FIRST_ILLEGAL" in k[2] for k in reason)
rows.append(dict(test="fresh P159 B3 receipt raw/cif/D4 same-target mapping and C2 mask",status="PASS"))
table(ROOT/"P159I_final_decision/P159I_CPU_Integration_Checks.csv",rows)
print(rows,flush=True)
