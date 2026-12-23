"""Direct loaded B0 architecture and archived training identity."""
import os,torch
from core159 import ROOT,MAN,P,INIT,EXP,read,save,sha,table
from condition141 import setup

assert not os.environ["CUDA_VISIBLE_DEVICES"]
torch.set_num_threads(1)
l=read(MAN/"frozen_baselines.json")["B0"]
m,g,c,h=setup("cpu","CURRENT_C2",INIT)
assert sha(l["path"])==l["sha256"]==h
rec=read(next(EXP.glob("P93_*"))/"runs/9301/training/MLE/done.json")
assert rec["parameters"]==sum(p.numel() for p in m.parameters())
j=dict(path=l["path"],sha256=h,parameters=rec["parameters"],trainable=sum(p.numel() for p in m.parameters() if p.requires_grad),
      depth_formed_H_layers=len(m.blocks_1),depth_crystal_system_layers=len(m.blocks_2),embedding_shape=list(m.tok_emb.weight.shape),
      position_shape=list(m.pos_emb.shape),model_max_raw_window=m.get_block_size(),
      condition="eform only under frozen system with gap reference",training_archived_exposures=rec["totals"]["exposures"],
      training_archived_raw_token_count=rec["totals"]["tokens"],training_archived_updates=rec["step"],
      training_archived_gpu_event_s=rec["totals"]["gpu_event_s"],training_archived_step_wall_s=rec["totals"]["step_wall_s"])
save(MAN/"P159_B0_architecture_identity.json",j)
b=ROOT/"P159B_fair_baselines"
n=read(MAN/"frozen_baselines.json")
def summary(a,row):
    if a=="B0":return dict(arm=a,**j,weight_role="reference only")
    return dict(arm=a,**row,weight_role="matched exposure" if a in ("B1","B3") else "short budget")
table(b/"P159B_Weights_and_Budget.csv",[summary(a,r) for a,r in n.items()])
