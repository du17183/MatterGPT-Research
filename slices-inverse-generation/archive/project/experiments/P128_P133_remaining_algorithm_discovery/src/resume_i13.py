"""Move the I13 exact search to isolated, bounded workers, then resume the queue."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import signal
import time

import numpy as np
import torch

import fit
import campaign
from common import HOME, dump, write_csv
from checks import periodic_alternate


class SearchDeadline(Exception):
    pass


def alarm_handler(signum, frame):
    raise SearchDeadline()


def check_label(row):
    signal.signal(signal.SIGALRM,alarm_handler)
    signal.setitimer(signal.ITIMER_REAL,2.5)
    start=time.perf_counter()
    try:
        alt=periodic_alternate(row)
        status="DONE"
    except SearchDeadline:
        alt=np.array(row["Y"])
        status="UNKNOWN_TIMEOUT"
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
    f=np.array(row["F0"])
    e0=fit.rms(f,np.array(row["Y"]))
    e1=fit.rms(f,alt)
    return row["id"],row["fold"],float(e0),float(e1),alt,status,time.perf_counter()-start


def pre(tag,p,specs):
    if tag!="I13":
        return original(tag,p,specs)
    train=fit.RAW["train"]
    val=fit.RAW["validation"]
    modified={"train":[],"validation":[]}
    checks=[]
    with ProcessPoolExecutor(max_workers=16) as pool:
        for i,(id,fold,e0,e1,alt,status,t) in enumerate(pool.map(check_label,val+train,chunksize=1),1):
            att=np.zeros((20,3),np.float32)
            att[:len(alt)]=alt
            modified[fold].append(att)
            checks.append(dict(id=id,fold=fold,baseline_rms=e0,alternate_rms=e1,status=status,cpu_wall_s=t))
            if i%128==0:print("I13 cert",i,len(checks),flush=True)
    write_csv(p/"label_enumeration.csv",checks)
    trial=[x for x in checks if x["fold"]=="validation"]
    censored=[x for x in trial if x["status"]!="DONE"]
    base=sum(x["baseline_rms"] for x in trial)
    ave=sum(x["baseline_rms"]-x["alternate_rms"] for x in trial)
    improved=sum(x["baseline_rms"]-x["alternate_rms"]>1e-5 for x in trial)
    result=dict(validation_n=len(trial),fraction_with_changed_registration=improved/len(trial),
                validation_oracle_rms_gain=ave/base,upper_rms_gain=(ave+sum(x["baseline_rms"] for x in censored))/base,
                upper_changed_fraction=(improved+len(censored))/len(trial),timed_out_validation=len(censored),
                timed_out_training=sum(x["status"]!="DONE" and x["fold"]=="train" for x in checks),max_witnesses=64)
    if ave/base<.01 or improved/len(trial)<.03:
        reason="未认证到满足 1% 误差改善和 3% 覆盖的精确见证"
        if result["upper_rms_gain"]>=.01 and result["upper_changed_fraction"]>=.03:
            reason+="；有界搜索删失使乐观上界仍可能过门"
        result["stop_reason"]=reason
    else:
        for fold,tensors in modified.items():
            fit.DATASETS[fold]["y_alt"]=torch.tensor(np.stack(tensors))
    dump(p/"mechanism_checks_bounded.json",result)
    return result


def main():
    torch.set_num_threads(1)
    fit.init_data()
    p=HOME/"I13"
    if (p/"result.json").exists():
        raise ValueError("the original queue has already passed the gate")
    # Original exclusive-mode writer will exit if it eventually reaches this boundary.
    dump(p/"mechanism_checks.json",dict(state="moved to bounded runner",evidence="mechanism_checks_bounded.json",
                                       log="../logs/methods.log"))
    campaign.pre_admission=pre
    for key in ("I13","I14","I16"):
        print("START",key,flush=True)
        campaign.run_one(key)


original=campaign.pre_admission
if __name__=="__main__":main()
