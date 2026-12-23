"""Immutable reconstruction trace audits, scheduling replay and geometry numerics."""
from collections import defaultdict
from itertools import product
from heapq import heapify,heappop,heappush
from math import ceil
from random import Random
from pathlib import Path
from time import perf_counter_ns
import csv,json
import numpy as np
from pymatgen.core import Structure
from model_pilots import ROOT,emit,traces
from lab268 import C2,TOKENS,new_state,ar
from matrix_solver import forest_system

COHORTS=("dev","val","disc")
def norm_edge(u,v,j):
    if u>v:return (v,u,*[-int(t) for t in j])
    return (u,v,*map(int,j))

def graph_rows():
    shifts={token:tuple({"+":1,"-":-1,"o":0}[c] for c in token)
            for token in C2.labels}
    j16=[];j19=[]
    for cohort in COHORTS:
        group=defaultdict(list)
        for r in traces(cohort):
            group[r["target"]].append(r)
        for target,rr in sorted(group.items()):
            for row in sorted(rr,key=lambda x:x["draw"])[:3]:
                ids=row["tokens"]
                words=[TOKENS[t] for t in ids]
                st=new_state();edges=set();elements=[];n_edges=0;self_edges=0;reverse=0
                start=perf_counter_ns()
                try:
                    for w in words:
                        if st.phase in ("header","atoms") and w in C2.elements:
                            elements.append(w)
                        if st.phase=="image" and w in shifts:
                            edge=norm_edge(st.u,st.v,shifts[w])
                            edges.add(edge)
                            n_edges+=1
                            self_edges+=st.u==st.v
                            reverse+=st.u>st.v
                        st.append(w)
                    after=perf_counter_ns()-start
                except (IndexError,KeyError,ValueError) as e:
                    j16.append(dict(cohort=cohort,target=target,row_id=row["row_id"],atoms=len(elements),raw_edges=n_edges,
                                    dedup_edges=len(edges),self_edges=self_edges,reverse=reverse,exact=False,
                                    inc_ns=perf_counter_ns()-start,parse_ns="",cif=row["cif"],failure=str(e)))
                    continue
                # Independent suffix grouping. Verified against the original P96 normalization rule.
                t0=perf_counter_ns()
                l0=next((i for i,w in enumerate(words) if w.isdecimal()),len(words))
                tail=words[l0:]
                accepted=len(tail)%3==0 and all(a.isdecimal() and b.isdecimal() and g in shifts
                     for a,b,g in zip(tail[0::3],tail[1::3],tail[2::3],strict=True))
                out={norm_edge(int(a),int(b),shifts[g]) for a,b,g in zip(tail[0::3],tail[1::3],tail[2::3],strict=True)} if accepted else set()
                ns=perf_counter_ns()-t0
                exact=bool(accepted and out==edges)
                j16.append(dict(cohort=cohort,target=target,row_id=row["row_id"],atoms=len(elements),raw_edges=n_edges,
                                dedup_edges=len(edges),self_edges=self_edges,reverse=reverse,exact=exact,
                                inc_ns=after,parse_ns=ns,cif=row["cif"],failure="" if exact else "incomplete suffix or differing normalization"))
                if not (exact and row["qualified"] and len(edges) and len(elements)):
                    continue
                e=np.asarray(sorted(edges),dtype=np.int64)
                _,_,_,A,b,*_=forest_system(len(elements),e)
                if not len(A):continue
                a=A.astype(float);b=b.astype(float)
                t0=perf_counter_ns(); xref=np.linalg.solve(a,b); t_full=perf_counter_ns()-t0
                al=a.astype(np.float32); bl=b.astype(np.float32)
                t0=perf_counter_ns(); x0=np.linalg.solve(al,bl).astype(float); t_low=perf_counter_ns()-t0
                t0=perf_counter_ns()
                res=b-a@x0
                x1=x0+np.linalg.solve(al,res.astype(np.float32)).astype(float)
                t_fixed=perf_counter_ns()-t0+t_low
                t0=perf_counter_ns()
                # Certified fallback using a float64 inverse bound plus its measured residual.
                inv=np.linalg.inv(a); ide=np.eye(len(a))
                resid=float(np.linalg.norm(ide-a@inv,ord="fro"))
                gamma=(len(a)*np.finfo(np.float64).eps)/(1-len(a)*np.finfo(np.float64).eps)
                rho=resid + gamma*(np.linalg.norm(abs(a)@abs(inv),ord="fro")+np.sqrt(len(a)))
                lower=(1-rho)/np.linalg.norm(inv,ord="fro") if rho<1 else 0.
                err_bound=float((np.linalg.norm(b-a@x0)+gamma*(np.linalg.norm(abs(a)@abs(x0))+np.linalg.norm(b)))/lower) if lower>0 else float("inf")
                take=err_bound<=1e-8
                if not take:np.linalg.solve(a,b)
                t_gate=perf_counter_ns()-t0+t_low
                e0=float(np.linalg.norm(x0-xref)); e1=float(np.linalg.norm(x1-xref))
                assert e0<=err_bound+1e-12
                j19.append(dict(cohort=cohort,target=target,row_id=row["row_id"],dimension=len(a),true_error32=e0,
                    true_error_fixed_refine=e1,residual_bound=err_bound,passes=take,
                    full_ns=t_full,fp32_ns=t_low,fixed_refine_ns=t_fixed,cert_with_fallback_ns=t_gate,
                    source="P96 Forest_System; direct float64 reference"))
    emit(16,j16);emit(19,j19)

def geometry():
    j18=[];ds=[];cells=[];bounds=[]
    for cohort in COHORTS:
        group=defaultdict(list)
        for r in traces(cohort):
            if r["cif"]:group[r["target"]].append(r)
        for target,rows in sorted(group.items()):
            for r in sorted(rows,key=lambda x:x["draw"])[:3]:
                st=Structure.from_file(r["cif"])
                if len(st)<2:continue
                cell=st.lattice.matrix
                fc=st.frac_coords
                pair=(0,len(st)-1)
                dif=fc[pair[1]]-fc[pair[0]]
                dif-=np.rint(dif)
                nearest=np.linalg.norm(dif@cell)
                # ||f+j|| <= ||L^-1||_2 * ||(f+j)L||, independent lattice proof.
                inv_bound=np.linalg.norm(np.linalg.inv(cell),ord="fro")
                bound=max(1,ceil(nearest*inv_bound+.5))
                if bound>24:continue
                image=np.array(list(product(range(-bound,bound+1),repeat=3)))
                t0=perf_counter_ns(); got=float(np.linalg.norm((image+dif)@cell,axis=1).min()); ns=perf_counter_ns()-t0
                t0=perf_counter_ns(); native=float(st.lattice.get_distance_and_image(fc[pair[0]],fc[pair[1]])[0]);ref_ns=perf_counter_ns()-t0
                image27=np.array(list(product(range(-1,2),repeat=3)))
                cheap=float(np.linalg.norm((image27+dif)@cell,axis=1).min())
                assert abs(native-got)<=1e-9,(r["row_id"],native,got)
                j18.append(dict(cohort=cohort,target=target,row_id=r["row_id"],bound=bound,condition=float(np.linalg.cond(cell)),
                                error_A=abs(native-got),error_27_A=abs(native-cheap),reference_A=native,
                                reference_ns=ref_ns,exhaustive_ns=ns,cif=r["cif"]))
                ds.append(dif);cells.append(cell);bounds.append(bound)
    np.savez_compressed(ROOT/"build/geometry_inputs.npz",frac=np.stack(ds),cell=np.stack(cells),
                        bounds=np.array(bounds,dtype=np.int32),reference=np.array([r["reference_A"] for r in j18]))
    emit(18,j18)

def score_lanes(jobs,workers,arm,seed):
    if arm=="serial":
        t=0;finish=[]
        for _,dt in jobs:t+=dt;finish.append(t)
        return t,finish,0
    if arm in ("static","steal"):
        lanes=[list(jobs[i::workers]) for i in range(workers)]
        done=[];free=[(0.,i) for i in range(workers)];heapify(free)
        rnd=Random(seed);moves=0
        while free:
            t,lane=heappop(free)
            if lanes[lane]:
                _,dt=lanes[lane].pop(0)
            elif arm=="steal":
                candidates=[i for i,x in enumerate(lanes) if x]
                if not candidates:continue
                other=rnd.choice(candidates)
                _,dt=lanes[other].pop()
                moves+=1
            else:continue
            done.append(t+dt);heappush(free,(t+dt,lane))
        return max(done),done,moves
    return score_fifo(jobs,workers)

def score_fifo(jobs,workers):
    free=[0.]*workers;done=[]
    for _,dt in jobs:
        t=heappop(free)+dt;heappush(free,t);done.append(t)
    return max(free),done,0

def scheduling():
    j17=[];j20=[]
    for cohort in COHORTS:
        rows=traces(cohort)
        for request_seed in range(8):
            seq=rows.copy();Random(291313+request_seed).shuffle(seq)
            work=[(r["row_id"],max(float(r["wall_s"] or 0),0.)) for r in seq]
            work=[(k,dt) for k,dt in work if dt>0]
            for arm in ("serial","static","steal","fifo"):
                s,d,m=score_lanes(work,4,arm,request_seed)
                j17.append(dict(cohort=cohort,repeat=request_seed,method=arm,n=len(work),seconds=s,p95=float(np.quantile(d,.95)),
                                jobs_moved=m,trace="actual archived worker service; simulated queue"))
            # Generation interarrival uses historical batch shares; per-structure ALIGNN service is unavailable.
            # Proxy service is locked at 30 ms for a sensitivity simulation.
            for cap in (0,4,8,16):
                pending=[]
                worker=[0.]*4
                predictor=0.;t=0.;held=0.;peaks=0
                finish=[]
                for r in seq:
                    gen=float(r["recorded_gen_share_s"] or 0)
                    geom=float(r["wall_s"] or 0)
                    t+=gen
                    pending=[p for p in pending if p>t]
                    if cap and len(pending)>=cap:
                        after=min(pending);held+=after-t;t=after
                        pending=[p for p in pending if p>t]
                    free=heappop(worker)
                    complete=max(t,free)+geom
                    heappush(worker,complete)
                    pending.append(complete);peaks=max(peaks,len(pending))
                    predictor=max(predictor,complete)+(.03 if r["qualified"] else 0)
                    finish.append(predictor)
                j20.append(dict(cohort=cohort,repeat=request_seed,cap=cap,requests=len(seq),completion=len(finish),seconds=max(finish),
                               p95_s=float(np.quantile(finish,.95)),gpu_pause_proxy_s=held,peak_pending=peaks,
                               scope="trace replay with fixed proxy service assumption; no real stage throughput"))
    emit(17,j17);emit(20,j20)

if __name__=="__main__":
    graph_rows()
    geometry()
    scheduling()
