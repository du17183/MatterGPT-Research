"""Run both core arms through one recorded implementation and verify frozen outputs."""
import os,socket
from time import perf_counter
import numpy as np
import torch
from core159 import DATA,MAN,ROOT,read,table,save,sha
from decoder159 import decode_batch,arm_resources,specs,NullGuard

assert not os.environ["CUDA_VISIBLE_DEVICES"]
torch.set_num_threads(4)
arms=("B1","B3")
lock=read(MAN/"frozen_baselines.json")
panel=read(MAN/"selected_targets.json")
scope="P159|quality|independent"
archive={a:{r["request_id"]:r for r in read(DATA/("quality_cpu_"+a)/(a+"_outputs.json"))} for a in arms}
models={a:arm_resources(a,lock[a],"cpu") for a in arms}
mismatches=[]
times=[]
rng=np.random.default_rng(159530)
for j,t in enumerate(panel):
    order=list(rng.permutation(arms))
    for a in order:
        m,ac,tok,sp,_=models[a]
        q=list(specs([t],8,a,scope))
        latest,perf=decode_batch(m,lock[a]["kind"],q,lock[a],"cpu",NullGuard(),ac,tok,sp)
        n=0
        for r in latest:
            old=archive[a][r["request_id"]]
            assert r["tape_sha256"]==old["tape_sha256"]
            ok=r["token_ids"]==old["token_ids"] and r["terminal"]==old["terminal"]
            if not ok:
                mismatches.append(dict(arm=a,request_id=r["request_id"],new_terminal=r["terminal"],
                                       old_terminal=old["terminal"],new_raw_words=len(r["token_ids"]),
                                       old_raw_words=len(old["token_ids"])))
            n+=ok
        times.append(dict(arm=a,target=t["target_id"],matched_record_count=n,order=order.index(a),device="CPU",
                          host=socket.gethostname(),**perf))
    if (j+1)%32==0: print(j+1,len(mismatches),flush=True)
name=ROOT/"P159E_model_inference_efficiency"
table(name/"P159E_Full_Panel_Same_Implementation_Replay.csv",times)
table(name/"P159E_Full_Panel_Replay_Mismatches.csv",mismatches,
      ["arm","request_id","new_terminal","old_terminal","new_raw_words","old_raw_words"])
a={k:sum(float(r["wall_s"]) for r in times if r["arm"]==k) for k in arms}
save(MAN/"full_panel_cpu_replay.json",dict(groups=len(panel),rows=len(panel)*8*2,model_timing_s=a,mismatches=len(mismatches),
     relative_duration_event_minus_bpe=a["B3"]/a["B1"]-1,model_results="only diagnostic confirmed, old pipeline wall preserved",
     static_dispatch_src=sha(ROOT/"src/decoder159.py")))
