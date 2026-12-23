"""Recheck the frozen family gates and report comparable proper scores."""
from collections import defaultdict
from pathlib import Path
import csv,json, shutil
import numpy as np
from data189 import dump,write_csv,sha
from paths206 import D,R,REPORT
from train207 import Data,paired,terms,mean_by_target

m=R/"models/union"
prior=json.loads((m/"decision.json").read_text())
actual=R/"models/history/training_source.py"
dump(m/"executed_source_receipt.json",dict(
     weight_updates_source=str(actual.relative_to(R)),sha=sha(actual),
     provenance="Training process imported the earlier source before two report-only amendments. Source file hash captured at the end of fit may reflect disk after the amendments. Core optimizer and prediction unchanged; gates audited from archived predictions."))
data=Data(D/"union_dataset.json")
rows=list(csv.DictReader((m/"Predictions.csv").open()))
fit=defaultdict(dict)
for r in rows:fit[r["model"]][r["request_id"]]=float(r["pred_J"])
p={k:np.array([v[q["request_id"]] for q in data.rows]) for k,v in fit.items()}
test=np.r_[data.split["Test_target"],data.split["Test_both"]]
val=data.split["Validation"]
valscore=lambda k:mean_by_target(terms(data.joint[val],p[k][val]),data.groups[val])
base=prior["baseline"]
best_bin=min([r for r in p if r.endswith("_V2")],key=valscore)
v=paired(data,p[best_bin],p[base],test)
b=paired(data,p[best_bin],p[base],test,"brier")
binary=bool(valscore(best_bin)<valscore(base) and v["improvement"]>=.01 and v["lo"]>0 and b["improvement"]>=0)
nearest=next(r for r in p if r.startswith("Nearest_"))
contrasts=[(prior["candidate"],base),(best_bin,base),("MLP_V4","MLP_V2"),("MLP_V4","MLP_V3"),
           ("MLP_V4","MLP_V4_rho0"),("MLP_V4","MLP_V4_no_R"),("MLP_V4",nearest),
           (prior["candidate"],nearest),(nearest,base)]
full=[]
for a,b1 in contrasts:
    for k,idx in (("UnseenTargetCombined",test),("TargetOnly",data.split["Test_target"]),("Both",data.split["Test_both"]),
                ("CompositionOnly",data.split["Test_composition"])):
        for key in ("log_loss","brier"):
            full.append(dict(candidate=a,reference=b1,split=k,metric=key,**paired(data,p[a],p[b1],idx,key)))
write_csv(REPORT/"P210_Joint_Distribution_Ablation.csv",full)
core={(q["candidate"],q["reference"],q["metric"]):q for q in full if q["split"]=="UnseenTargetCombined"}
local=core["MLP_V4","MLP_V2","log_loss"]
assert local["lo"]>0 and local["improvement"]>.01
q={"formal":prior,"binary_candidate":best_bin,"binary_formal_released":binary,"binary_logloss":v,
   "direct_comparator_mechanism_signal":local,"discovery208_version_sha":sha(D/"p208_discovery_lock.md"),
   "negative_gap_observation_layer":True}
dump(D/"P207_gate_review.json",q)
for s,dst in (("Scores.csv","P210_Success_Probability_Prediction.csv"),("Calibration.csv","P210_Calibration_Results.csv"),
             ("Learning_Curves.csv","P207_Training_Curves.csv"),
             ("Predictions.csv","P207_Probability_Prediction.csv"),("Calibration.csv","P207_Calibration_Results.csv")):
    shutil.copyfile(m/s,REPORT/dst)
shutil.copyfile(REPORT/"P210_Joint_Distribution_Ablation.csv",REPORT/"P207_Joint_Distribution_Ablation.csv")
print(q,flush=True)
