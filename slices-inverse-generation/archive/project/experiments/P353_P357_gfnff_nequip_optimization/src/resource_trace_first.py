"""Test a stage-cost ranking against oracle and simple dispatch using measured CPU requests."""
from collections import defaultdict
from heapq import heapify,heappop,heappush
import numpy as np
from scipy.stats import spearmanr
from common353 import A,D,csvout,csvread

def schedule(order,n=8):
    heap=[(0.,i) for i in range(n)];heapify(heap)
    for row in order:
        time,ix=heappop(heap)
        heappush(heap,(time+float(row["p96_wall_s"]),ix))
    return max(v for v,_ in heap)

def main():
    ds=csvread(A/"P353_Target_Build_Profile.csv")
    arms=[]
    for r in ds:
        # No future timings for the candidate. True NBF atom count is post-build in this replay;
        # upper bound uses only a parsed pre-stage graph.
        r["proxy"]=0 if not r["nbf_build_calls"] or int(r["nbf_build_calls"])==0 else (27*int(r["n"]))**3
    for label,subset in (("all",ds),*((key,[v for v in ds if v["stratum"]==key]) for key in ("fast","slow","failure"))):
        values=np.asarray([v["proxy"] for v in subset],float)
        costs=np.asarray([float(v["p96_wall_s"]) for v in subset])
        r=spearmanr(values,costs).statistic
        elapsed0=schedule(subset)
        elapsed1=schedule(sorted(subset,key=lambda x:x["proxy"],reverse=True))
        ideal=schedule(sorted(subset,key=lambda x:float(x["p96_wall_s"]),reverse=True))
        arms.append(dict(id="Q19",case_id="trace_"+label,stratum=label,requests=len(subset),score_rho=float(r),baseline_ns=round(elapsed0*1e9),
           candidate_ns=round(elapsed1*1e9),oracle_LPT_s=ideal,passed=None,measured_durations=True,evaluated_on_actual_jobs=False,
           interpretation="8 lane fixed trace specification; prerequisite of joining Stage2 eligibility flags; scheduling replay only"))
    csvout(D/"schedule_trace.csv",arms)
if __name__=="__main__":main()
