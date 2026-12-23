"""Reference early stops and cost-sensitive candidate priorities.

Policy functions receive only cheap candidate data, derived forecasts, and the
subset that has already completed. Evaluator outcomes are outside this module.
"""
from dataclasses import dataclass
from hashlib import sha256
from features import graph_distance
from selector import admitted

@dataclass(frozen=True)
class Policy:
    name: str
    order: str
    stopping: str
    threshold: float = 0.
    epsilon: float = 0.
    fixed: int = 8
    dual: bool = False

def _constant_random(r):
    return int.from_bytes(sha256(("P413 R1|"+r["id"]).encode()).digest()[:8],"big")

def quality_guard(state,y):
    return y["unique"]==3 and y["joint"]==3 and all(admitted(state.rows[i]) for i in y["selected"])

def _distance(a,b,public,calibration):
    if not b:
        return .12
    known=min(graph_distance(public[a]["graph"],public[j]["graph"]) for j in b)
    return max(0,min(1,calibration[0]+calibration[1]*known))

def marginal(i,state,public,forecasts,calibration,metrics):
    p=forecasts[i]
    active=[j for j in metrics["selected"] if state.rows[j]["valid"]]
    distance=_distance(i,active,public,calibration)
    anchor=min((state.rows[j]["score"] or 0 for j in active),default=0.)
    fill=int(metrics["unique"]<3)
    incremental=.18*max(0.,p["p0"]-anchor)+.72*max(0.,distance-metrics["geom"]/2.)
    return p["valid"]*(fill*(.6+.4*p["joint"])+(1-fill)*p["joint"]*incremental)

def decision(policy,state,public,forecasts,calibration,remaining,wall_left=None):
    y=state.metrics()
    if not remaining:
        return None,"pool_exhausted",0.
    if policy.stopping=="fixed" and len(state.rows)>=policy.fixed:
        return None,"fixed_K",0.
    if policy.stopping=="E1" and len(set(state.classes().values()))>=3:
        return None,"three_unique_found",0.
    guard=quality_guard(state,y) if policy.stopping in ("E2","E3","E4") else False
    if guard and policy.stopping=="E2":
        return None,"quality_floor",0.
    if guard and policy.stopping=="E3" and y["geom"]>=policy.threshold:
        return None,"quality_and_diversity_floor",0.
    expected={}
    if policy.stopping=="E4" or policy.order in ("R7","R8","R9","R9_D01"):
        expected={i:marginal(i,state,public,forecasts,calibration,y) for i in remaining}
    if guard and policy.stopping=="E4" and y["geom"]>=policy.threshold and max(
            expected[i]/(forecasts[i]["b3_cost"]+.05) for i in remaining)<policy.epsilon:
        return None,"predicted_cost_adjusted_improvement_below_floor",0.
    active=[j for j in y["selected"] if state.rows[j]["valid"]]
    def priority(i):
        row=public[i]
        q=forecasts[i]
        method=policy.order
        if method=="R0": return -i
        if method=="R1": return _constant_random(row)
        if method=="R2": return -row["features"][0]
        if method=="R3": return -q["b3_cost"]
        if method=="R3_D01": return -q["d01_cost"]
        if method=="R4":
            if row["confidence"] is None:
                raise ValueError("Archived generation confidence unavailable")
            return row["confidence"]
        if method=="R5": return q["valid"]
        if method=="R6": return q["valid"]/(q["b3_cost"]+.05)
        if method=="R7": return _distance(i,active,public,calibration)
        if method=="R8": return q["valid"]*(q["joint"]+.35*_distance(i,active,public,calibration))
        if method=="R9": return expected[i]/(q["b3_cost"]+.05)
        if method=="R9_D01": return expected[i]/(q["d01_cost"]+.05)
        raise ValueError(method)
    candidates=list(remaining)
    if policy.dual and wall_left is not None:
        # Admission uses estimates and lower quality gate, never actual complete-job duration.
        fit=[i for i in candidates if forecasts[i]["b3_cost"]+.10<=wall_left]
        if fit:
            candidates=fit
        elif guard and y["geom"]>=policy.threshold:
            return None,"predicted_budget_exhausted_valid_pool",0.
        else:
            return None,"predicted_budget_exhausted_incomplete_pool",0.
    i=max(candidates,key=lambda j:(priority(j),-j))
    return i,"dispatch",float(priority(i))
