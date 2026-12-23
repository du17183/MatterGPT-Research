"""Bounded-edit certificates and downstream-work admission feasibility."""
import ast
import csv
import heapq
import itertools
import json
import math
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
EX=ROOT.parent

def load(p):
    with p.open(newline="") as f:return list(csv.DictReader(f))
def write(name,rr):
    with (ROOT/"evidence"/name).open("w",newline="") as f:
        w=csv.DictWriter(f,list(rr[0]));w.writeheader();w.writerows(rr)

def first_cover(missing, edits):
    # Exact on the authorized action library due to at most 3 missing sites.
    if not missing:return 0
    dp={frozenset():0}
    for mask in edits:
        for already,cost in list(dp.items()):
            new=already|mask
            dp[new]=min(dp.get(new,1<<30),cost+1)
    return dp.get(missing)

def repair():
    parent=next(EX.glob("P190_P194*"))/"P190_failure_attribution"
    a=load(parent/"P190_Oracle_Repair_Attempts.csv")
    b=load(parent/"P190_Failure_Registry.csv")
    reg={(r["baseline"],r["request"]):r for r in b}
    grouped=defaultdict(list)
    for r in a:grouped[r["arm"],r["request"]].append(r)
    rr=[]
    for key,rows in sorted(grouped.items()):
        row=reg[key]
        missing=frozenset(ast.literal_eval(row["uncovered"]))
        masks=sorted({frozenset((u,v))&missing for q in rows for u,v,_ in ast.literal_eval(q["added"])},key=lambda x:tuple(sorted(x)))
        if not masks or not missing:continue
        best=first_cover(missing,masks)
        brute=next((k for k in range(len(masks)+1)
                    if any(frozenset().union(*v)==missing for v in itertools.combinations(masks,k))),None)
        assert best==brute
        general=math.ceil(len(missing)/2)
        assert best is None or best>=general
        valid=[q for q in rows if q["native"]=="True"]
        assert best is not None or not valid
        assert all(int(q["edits"])>=best for q in valid)
        rr.append(dict(arm=key[0],request=key[1],missing=len(missing),archived_edit_footprints=len(masks),
                       arbitrary_two_site_bound=general,restricted_exact_bound=best,actual_native_success_candidates=len(valid),
                       forbidden_budgets=sum(best is None or n<best for n in range(general,4)),
                       evidence="P190 per-attempt added endpoint sets; no newly generated edits"))
    write("top5_repair_bounds.csv",rr)
    return len(rr)

def dispatch(jobs,mode,credit):
    """Two independent workers and a serial producer. Uses estimates only to admit."""
    queue=[]
    running=[]
    begins={}
    ends={}
    time=0.
    i=0
    buffered_max=0.
    queued_weight=0.
    n=len(jobs)
    gpu_end=None
    release=0
    maxq=0
    def allowed(size):
        return (len(queue)<2 if mode=="count" else queued_weight+size<credit+1e-12) if queue else True
    while len(ends)<n:
        if gpu_end is None and i<n and allowed(jobs[i]["guess"]):
            gpu_end=time+jobs[i]["producer"]
        event=min([v for v in (gpu_end,running[0][0] if running else None) if v is not None])
        old_time,time=time,event
        if gpu_end==event:
            queue.append(jobs[i]);queued_weight+=jobs[i]["guess"];i+=1;gpu_end=None
            if i==n:release=time
        while running and running[0][0]==time:
            finish, key=heapq.heappop(running)
            ends[key]=finish
        while queue and len(running)<2:
            r=queue.pop(0);queued_weight-=r["guess"]
            begins[r["id"]]=time
            heapq.heappush(running,(time+r["duration"],r["id"]))
        maxq=max(maxq,len(queue))
        buffered_max=max(buffered_max,queued_weight)
    assert set(ends)==set(r["id"] for r in jobs)
    assert all(ends[k]>=t for k,t in begins.items())
    return dict(n=n,finish=max(ends.values()),producer_finish=release,max_queued=maxq,estimated_backlog_peak=buffered_max)

def scheduling():
    parent=next(EX.glob("P348_P352*"))/"P351_lbfgsb_integration"
    data=[q for q in load(parent/"P351_Full_P96_Runtime.csv") if q["arm"]=="B1"]
    assert data
    # Synthetic producer stage, reconstruction durations from dev, estimate uses observable edge count.
    roster=[]
    for j,r in enumerate(data):
        roster.append(dict(id=r["case_id"],producer=.25+int(r["edges"])*.002,
                           guess=0.3+int(r["edges"])*.025,duration=float(r["wall_s"])))
    rr=[]
    for tag,data in (("frozen_development_order",roster),("burst_reversed",list(reversed(roster)))):
        one={}
        for arm in ("count","credit"):
            out=dispatch(data,arm,1.8)
            assert out["n"]==len(data)
            one[arm]=out
            rr.append(dict(panel=tag,arm=arm,**out,scope="simulated producer and estimates; P351 real development CPU consumer"))
    write("top5_dispatch.csv",rr)
    return len(rr)
if __name__=="__main__":
    print("P190 verified groups",repair(),"dispatch runs",scheduling(),flush=True)
