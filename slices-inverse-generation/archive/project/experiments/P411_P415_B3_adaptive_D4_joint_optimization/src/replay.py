"""Resource-lane replay with physical outcomes revealed at actual completion events."""
from collections import defaultdict,deque,Counter
from dataclasses import dataclass,field
from heapq import heappop,heappush
from itertools import count
from time import perf_counter
from common import ARCHIVE, key, read
from data import equivalent
from P412_Early_Stopping_Algorithms import decision
from selector import HistoricalEvaluator,State,greedy_classes

CPU_WORKERS=10
CAPS=(76.,114.,152.)
VERIFIED=3096
PROPERTY_PER_VALID=sum(read(ARCHIVE/"evaluation/work"/k/"receipt.json")["wall_s"]
                       for k in ("alignn","p0"))/VERIFIED
# Total archival metric wall includes pair matching. Use a conservative fingerprint
# allowance shared between arms, and separately report the explicit match work.
GEOM_AMORTIZED=read(ARCHIVE/"metric_receipt.json")["seconds"]/6144
NO_FORECAST=[dict(valid=0.,joint=0.,p0=0.,d01_cost=1.,b3_cost=1.) for _ in range(8)]

def uses_forecast(policy):
    return policy.order in ("R3","R3_D01","R5","R6","R8","R9","R9_D01") or policy.stopping=="E4" or policy.dual

def uses_features(policy):
    return uses_forecast(policy) or policy.order in ("R2","R7")

def init_cost(pool,policy,prediction):
    if pool["decode"]=="C2" and uses_features(policy):
        return sum(x["feature_seconds"] for x in pool["candidates"])+(prediction[2] if uses_forecast(policy) else 0.)
    return 0.

def read_for_prediction(pool,predictions):
    return predictions.get((pool["target"],pool["checkpoint"]),(NO_FORECAST,(0.,0.),0.))

def fixed_request(pool,policy,backend,prediction,engine):
    forecasts,calibration,_=prediction
    public=pool["candidates"]
    state=State()
    visited=[]
    calls=0
    cpu=0.
    wall=0.
    control=0.
    pairtime=0.
    physical=0
    stop_reason=""
    trace=[]
    while True:
        rem=[i for i in range(8) if i not in state.rows]
        if policy.stopping=="fixed" and policy.order=="R0":
            index=rem[0] if rem and len(visited)<policy.fixed else None
            why="fixed_K"
            rank=0.
        else:
            started=perf_counter()
            index,why,rank=decision(policy,state,public,forecasts,calibration,rem)
            control+=perf_counter()-started
        if index is None:
            stop_reason=why
            break
        visited.append(index)
        cost=pool["outcomes"][index]["cost"][backend]
        cpu+=cost["cpu"]
        wall+=cost["wall"]
        calls+=int(cost["called"])
        physical+=cost["physical"]
        pairtime+=engine.reveal(index,state)
        trace.append(dict(draw=index,order=len(visited),rank=rank,reveal_status=cost["status"]))
    t=perf_counter()
    out=state.metrics()
    control+=perf_counter()-t
    chosen=out["selected"]
    settled=[pool["outcomes"][i] for i in chosen]
    unique_good=sum(o["valid"] for i in visited if (o:=pool["outcomes"][i]))
    evaluation=unique_good*PROPERTY_PER_VALID+len(visited)*GEOM_AMORTIZED+pairtime
    return dict(target=pool["target"],checkpoint=pool["checkpoint"],category=pool["category"],
                backend=backend,decoder=pool["decode"],policy=policy.name,
                calls=calls,requested=8,visited=visited,skipped=[i for i in range(8) if i not in visited],
                skipped_calls=sum(pool["candidates"][i]["eligible"] for i in range(8) if i not in visited),
                cpu=cpu,wall=wall,policy_s=control+init_cost(pool,policy,prediction),matcher_s=pairtime,
                eval_s=evaluation,total_service=wall+evaluation+control+init_cost(pool,policy,prediction),
                physical_count=physical,reason=stop_reason,trace=trace,
                selected_ids=[pool["candidates"][i]["id"] for i in chosen],
                selected_hashes=[o["geom_sha"] for o in settled if o["valid"]],
                joint_hashes=[o["geom_sha"] for o in settled if o["valid"] and o["joint"]],**out)

@dataclass
class PoolState:
    body: dict
    policy: object
    backend: str
    prediction: tuple
    evaluator: object
    state: State=field(default_factory=State)
    sent: set=field(default_factory=set)
    state_reason: str=""
    done: bool=False
    end: float|None=None
    policy_s: float=0.

    def pending(self):
        return len(self.sent)-len(self.state.rows)

    def may_submit(self):
        return self.state_reason and not self.pending() and not self.done

    def suggest(self,left):
        remaining=[i for i in range(8) if i not in self.sent]
        t=perf_counter()
        if self.policy.stopping=="fixed" and self.policy.order=="R0":
            if len(self.sent)>=self.policy.fixed:
                result=(None,"fixed_K",0.)
            else:
                result=(remaining[0],"dispatch",0.)
        else:
            pred,d,_=self.prediction
            result=decision(self.policy,self.state,self.body["candidates"],pred,d,remaining,left)
        overhead=perf_counter()-t
        self.policy_s+=overhead
        return result,overhead

def fixed_budget(pools,policy,backend,predictions,match_database,limit, *, event_log=None):
    """FIFO generation; work-conserving P96 slots; a shared evaluation lane."""
    order=sorted(pools,key=lambda p:key(str((p["target"],p["checkpoint"],p["sampling_seed"]))))
    all_pools=[]
    ready=[]
    events=[]
    evaluation=deque()
    ticks=count()
    genome_time=0.
    milestones=[]
    costs=[]
    spent={"P96_cpu":0.,"evaluation_s":0.,"generation_gpu":0.,"controller_s":0.}
    current_cpu=0
    eval_busy=False
    now=0.
    dispatched=0
    complete_calls=0
    def event(time,action,j,i=None):
        heappush(events,(time,next(ticks),action,j,i))
        if event_log is not None:
            pool=all_pools[j].body
            event_log.append(dict(event="schedule_"+action,t_wall=now,finish_wall=time,target=pool["target"],
                                  checkpoint=pool["checkpoint"],draw=i))

    def spend(kind,start,stop,amount):
        costs.append((kind,start,stop,amount))
        factor=min(1,max(0.,(limit-start)/(stop-start))) if stop>start else 1.
        spent[kind]+=amount*factor

    for k,p in enumerate(order):
        pred=read_for_prediction(p,predictions)
        all_pools.append(PoolState(p,policy,backend,pred,HistoricalEvaluator(p)))
        g=p["archived_generation_s"]
        spend("generation_gpu",genome_time,genome_time+g,g)
        genome_time+=g
        c=init_cost(p,policy,pred)
        spend("controller_s",genome_time,genome_time+c,c)
        event(genome_time+c,"ready",k)

    def submit(j,reason):
        current=all_pools[j]
        current.done=True
        current.end=now
        y=current.state.metrics()
        if "incomplete_pool" in reason:
            y=current.state.metrics(())
        out=[current.body["outcomes"][i] for i in y["selected"]]
        milestones.append(dict(target=current.body["target"],checkpoint=current.body["checkpoint"],
                              category=current.body["category"],time_s=now,reason=reason,
                              visited=len(current.state.rows), actual_calls=sum(
                                  current.body["candidates"][i]["eligible"] for i in current.state.rows),
                              uninspected=[i for i in range(8) if i not in current.state.rows],
                              e3_hashes=[r["geom_sha"] for r in out if r["valid"]],
                              joint_hashes=[r["geom_sha"] for r in out if r["valid"] and r["joint"]], **y))

    def schedule():
        nonlocal current_cpu,eval_busy,dispatched
        if not eval_busy and evaluation:
            j,i=evaluation.popleft()
            t=all_pools[j]
            pool=t.body
            o=pool["outcomes"][i]
            dur=GEOM_AMORTIZED+bool(o["valid"])*PROPERTY_PER_VALID+sum(
                pool["pair_known"][i][h][1] for h in t.state.rows)
            spend("evaluation_s",now,now+dur,dur)
            eval_busy=True
            event(now+dur,"evaluate",j,i)
        if policy.stopping=="fixed":
            for j in ready:
                t=all_pools[j]
                if t.may_submit():
                    submit(j,t.state_reason)
        while current_cpu<CPU_WORKERS:
            options=[]
            for j in ready:
                t=all_pools[j]
                if t.done or t.state_reason:
                    continue
                if policy.stopping!="fixed" and t.pending():
                    continue
                if policy.stopping=="fixed" and len(t.sent)>=policy.fixed:
                    continue
                if not policy.dual:
                    options=[(0,j)]
                    break
                _,_,priority=decision(t.policy,t.state,t.body["candidates"],t.prediction[0],t.prediction[1],
                                     [i for i in range(8) if i not in t.sent],limit-now)
                options.append((-priority,j))
            if not options:
                return
            _,j=min(options)
            t=all_pools[j]
            (i,reason,_),overhead=t.suggest(limit-now if policy.dual else None)
            spend("controller_s",now,now+overhead,overhead)
            if i is None:
                t.state_reason=reason
                if t.may_submit():
                    submit(j,reason)
                continue
            t.sent.add(i)
            cost=t.body["outcomes"][i]["cost"][backend]
            start=now+overhead
            dur=cost["wall"]
            t.state_reason="fixed_K" if policy.stopping=="fixed" and len(t.sent)==policy.fixed else ""
            spend("P96_cpu",start,start+dur,cost["cpu"])
            event(start+dur,"reconstructed",j,i)
            current_cpu+=1
            dispatched+=int(cost["called"])

    while events and events[0][0]<=limit:
        now,_,kind,j,i=heappop(events)
        t=all_pools[j]
        if event_log is not None:
            event_log.append(dict(event=kind,t_wall=now,target=t.body["target"],checkpoint=t.body["checkpoint"],draw=i))
        if kind=="ready":
            ready.append(j)
        elif kind=="reconstructed":
            current_cpu-=1
            complete_calls+=int(t.body["candidates"][i]["eligible"])
            evaluation.append((j,i))
        elif kind=="evaluate":
            eval_busy=False
            t.evaluator.reveal(i,t.state)
            if policy.stopping!="fixed":
                (upcoming,reason,_),overhead=t.suggest(limit-now if policy.dual else None)
                spend("controller_s",now,now+overhead,overhead)
                if upcoming is None:
                    t.state_reason=reason
                    event(now+overhead,"decision_complete",j)
        elif kind=="decision_complete":
            if t.may_submit():
                submit(j,t.state_reason)
        schedule()

    grouped=defaultdict(list)
    total_targets={p["target"]:(p["category"],[]) for p in order}
    for record in milestones:
        grouped[record["target"]].append(record)
    target_table=[]
    for target,(category,_) in sorted(total_targets.items()):
        data=sorted(grouped[target],key=lambda r:r["checkpoint"])
        known=match_database.get(target,{})
        unique={}
        for kind in ("e3","joint"):
            xs=[h for d in data for h in d[kind+"_hashes"]]
            classes=greedy_classes(range(len(xs)),lambda i,j:equivalent(known,xs[i],xs[j]))
            unique[kind]=len(set(classes.values()))
        target_table.append(dict(target=target,category=category,complete_pools=len(data),unique=unique["e3"],
                                 joint_unique=unique["joint"],limit=limit))
    actual_unique=sum(r["unique"] for r in target_table)
    last=max((r["time_s"] for r in milestones),default=0.)
    summary=dict(policy=policy.name,decoder=order[0]["decode"],backend=backend,budget_s=limit,
                 complete_pools=len(milestones),targets_with_submitted_pools=len(grouped),
                 complete_targets=sum(len(x)==3 for x in grouped.values()), total_targets=len(total_targets),
                 total_pools=len(order),reasonable_unique=actual_unique,joint_unique=sum(r["joint_unique"] for r in target_table),
                 CIF_per_min=actual_unique*60/limit,dispatched_P96=dispatched,completed_P96=complete_calls,
                 running_P96=max(0,dispatched-complete_calls),inflight_cpu_lanes=current_cpu,
                 pending_evaluator=len(evaluation)+int(eval_busy),uncompleted_candidate_slots=sum(8-len(p.state.rows)
                    for p in all_pools if not p.done),
                 skipped_unattempted_finalized=sum(len(r["uninspected"]) for r in milestones),
                 unused_tail_s=max(0.,limit-now) if not events else 0.,last_submit_s=last,
                 average_unique_per_target=actual_unique/len(total_targets),
                 **spent)
    if event_log is not None:
        event_log.append(dict(event="cutoff",t_wall=limit,**summary))
    return summary,target_table,milestones
