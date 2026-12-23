"""Measure real frozen Stage 2 problems against CPU TRF."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from hashlib import sha256
import os
from pathlib import Path
import pickle
import sys
from time import perf_counter
import numpy as np
from scipy.optimize import least_squares
from scipy.linalg import svdvals

p = argparse.ArgumentParser()
p.add_argument("source", type=Path)
p.add_argument("out", type=Path)
p.add_argument("upstream", type=Path)
p.add_argument("--maximum", type=int, default=32)
p.add_argument("--cpu-repeats", type=int, default=2)
p.add_argument("--solver-limit", type=int, default=32)
p.add_argument("--calibration", type=Path)
a = p.parse_args()
sys.path.insert(0, str(a.upstream/"src"))
from slices.core import SLICES
import torch
from gpu_stage2 import Packet, Batch, Ragged, solve
from stage2_residual import Stage2Residual

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
a.out.mkdir(parents=True, exist_ok=False)
dev = "cuda"
decoder = SLICES(relax_model="none")
candidates = sorted(a.source.glob("pool_*/*/state_0.pickle"))
if a.calibration:
    candidates+=sorted(a.calibration.glob("pool_*/*/state_0.pickle"))
assert len(candidates) >= 4, len(candidates)
if len(candidates)>a.maximum:
    candidates = [candidates[i] for i in np.linspace(0,len(candidates)-1,a.maximum).astype(int)]

def read(path):
    with path.open("rb") as stream:
        state = pickle.load(stream)
    native = Stage2Residual(decoder.func, state["args"])
    return Packet(state, native)

tick = perf_counter()
packets = [read(path) for path in candidates]
setup = perf_counter() - tick
(a.out/"inputs.json").write_text(json.dumps(dict(paths=[str(f) for f in candidates],setup_host_s=setup,
                                                gpu=torch.cuda.get_device_name(0), torch=str(torch.__version__)),indent=2)+"\n")

def dump(name, rows):
    with (a.out/name).open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)

def sync():
    torch.cuda.synchronize()

def time_call(fn, reps=7):
    fn()
    sync()
    results=[]
    for _ in range(reps):
        tick = perf_counter()
        f, g = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        f.record()
        result = fn()
        g.record()
        sync()
        results.append((perf_counter()-tick, f.elapsed_time(g)/1e3))
    return np.median(results,axis=0), result

def precision(mode):
    torch.backends.cuda.matmul.fp32_precision = "tf32" if mode=="tf32" else "ieee"
    return torch.float64 if mode=="fp64" else torch.float32

def representations(items, rep, kind):
    if rep=="ragged":
        return [(list(range(len(items))),Ragged(items,kind,dev))]
    groups = {}
    for idx, packet in enumerate(items):
        key = (0,) if rep=="padded" else (packet.shape if rep=="exact_shape" else
                                        tuple((k + w - 1)//w for k,w in zip(packet.shape, (12,32,16,64))))
        groups.setdefault(key, []).append(idx)
    packed = [(indices, Batch([items[i] for i in indices], kind, dev)) for indices in groups.values()]
    return packed

parity = []
performance = []
sizes= [n for n in (1,2,4,8,16,32,64) if n <= len(packets)]
for mode in ("fp64","fp32","tf32"):
    kind = precision(mode)
    for count in sorted(set(sizes + [len(packets)])):
        items = packets[:count]
        for rep in ("padded","bucket","exact_shape","ragged"):
            torch.cuda.reset_peak_memory_stats()
            (host, device), packs = time_call(lambda: representations(items,rep,kind),3)
            (wall, kernels), _ = time_call(lambda:[batch.eval(batch.x) for _,batch in packs])
            alloc = torch.cuda.max_memory_allocated()
            performance.append(dict(precision=mode, representation=rep, crystals=count, groups=len(packs),
                                    host_pack_transfer_wall_s=host, pack_device_span_s=device,
                                    resident_eval_wall_s=wall, resident_device_span_s=kernels, peak_allocated_bytes=alloc))
    packed = representations(packets, "padded", kind)[0][1]
    rag = Ragged(packets,kind,dev)
    rng = np.random.default_rng(508511)
    for point in (0,1,2,3,4):
        points=[]
        for packet in packets:
            state=packet.state
            x=state["x0"] if point==0 else ((state["lo"]+state["hi"])*.5 if point==1 else
                                             state["lo"]+rng.random(len(state["lo"]))*(state["hi"]-state["lo"]))
            points.append(x)
        xx = packed.x.clone()
        for idx, x in enumerate(points):
            xx[idx,:len(x)] = torch.tensor(x,dtype=kind,device=dev)
        r,j,sig,margin = packed.eval(xx)
        values,dvs,rag_sigs = rag.eval(torch.cat([xx[k,:len(x)] for k,x in enumerate(points)]))
        for idx, (x, packet) in enumerate(zip(points,packets)):
            r0,s0,_,j0 = packet.exact.terms(x,derivatives=True)
            rr,jj = packed.unpad(idx,r,j)
            rr,jj = rr.cpu().double().numpy(), jj.cpu().double().numpy()
            n,g,b,c = packet.shape
            pb,pp = packed.bond.shape[1],packed.cutoff.shape[1]
            s = sig[idx].cpu().numpy()
            s = np.r_[s[:b],s[pb:pb+c],s[pb+pp:pb+pp+c]]
            parity.append(dict(case=packet.state["case"],precision=mode,point=point,vars=n,
                               gram_rows=g,covered_rows=b,uncovered_rows=c,
                               objective_frozen=packet.exact.scalar(x),objective_device=float(rr@rr),
                               rel_r=float(np.linalg.norm(rr-r0)/max(1.,np.linalg.norm(r0))),
                               rel_j=float(np.linalg.norm(jj-j0)/max(1.,np.linalg.norm(j0))),
                               gram_max_abs=float(np.max(np.abs(rr[:g]-r0[:g]),initial=0.)),
                               covered_max_abs=float(np.max(np.abs(rr[g:g+b]-r0[g:g+b]),initial=0.)),
                               uncovered_max_abs=float(np.max(np.abs(rr[g+b:]-r0[g+b:]),initial=0.)),
                               signature_match=s.tobytes()==s0,
                               cutoff_margin_min=float(margin[idx].min()) if c else ""))
            rag_r=np.concatenate([v[owner==idx].cpu().double().numpy() for v,owner in zip(
                values,(rag.gram_owner,rag.bond_owner,rag.pair_owner))])
            rag_j=np.concatenate([v[owner[row]==idx].cpu().double().numpy() for v,owner,row in zip(
                dvs,(rag.gram_owner,rag.bond_owner,rag.pair_owner),(rag.gram_row,rag.bond_row,rag.pair_row))]).reshape(-1,n)
            mask=np.concatenate([v[owner==idx].cpu().numpy() for v,owner in zip(
                rag_sigs,(rag.bond_owner,rag.pair_owner,rag.pair_owner))])
            parity[-1].update(ragged_rel_r=float(np.linalg.norm(rag_r-r0)/max(1.,np.linalg.norm(r0))),
                              ragged_rel_j=float(np.linalg.norm(rag_j-j0)/max(1.,np.linalg.norm(j0))),
                              ragged_signature_match=mask.tobytes()==s0)
dump("parity.csv",parity)
dump("kernel_timings.csv",performance)
conditioning=[]
for item in packets:
    exact=item.exact
    r,sig,active,j=exact.terms(item.state["x0"],derivatives=True)
    singular=svdvals(j)
    rank=int(np.sum(singular > 1e-12*singular[0]))
    conditioning.append(dict(case=item.state["case"],nvar=j.shape[1],rank=rank,active_uncovered=active,
                             sigma_max=float(singular[0]),sigma_min=float(singular[-1]),
                             cond_2=float(singular[0]/singular[-1]) if singular[-1] else "inf"))
dump("stage2_conditioning.csv",conditioning)

def cpu_trial(packet):
    exact = packet.exact
    state = packet.state
    t = perf_counter()
    result=least_squares(exact.fun, state["x0"],jac=exact.jac,bounds=(state["lo"],state["hi"]),
                         ftol=1e-9,xtol=1e-9,gtol=1e-7,max_nfev=150,method="trf")
    return dict(case=state["case"], objective=exact.scalar(result.x), evaluations=result.nfev,
                success=bool(result.success), projected_gradient=float(result.optimality),
                row_s=perf_counter()-t)

cpu_rows=[]
gpu_rows=[]
summary=[]
kind = precision("fp64")
assert max(row["rel_j"] for row in parity if row["precision"]=="fp64") < 2e-9
assert all(row["signature_match"] and row["ragged_signature_match"] for row in parity if row["precision"]=="fp64")
assert max(row["ragged_rel_j"] for row in parity if row["precision"]=="fp64") < 2e-9
mode_rows=(
    ("M0_fp64_chol","chol",None), ("fp64_compact","chol",None), ("fp64_qr","qr",None), ("fp64_svd","svd",None),
    ("M1_fp32","chol",None), ("M2_fixed","chol","fixed"),("M3_periodic","chol","periodic"),
    ("M4_error","chol","error"),("M5_branch","chol","branch"),("M6_joint","chol","joint"),
    ("M7_guarded","chol","guarded"),("M8_mixed_chol_refine","mixed_refine",None),
)
candidates_out={}
for limit in sorted(set([min(8,len(packets)),min(a.solver_limit,len(packets))])):
    items = packets[:limit]
    for workers in (1, 4):
        for rep in range(a.cpu_repeats):
            t = perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                values=list(pool.map(cpu_trial,items))
            cpu_rows.extend([dict(workers=workers,repeat=rep,batch=limit,**value) for value in values])
            summary.append(dict(batch=limit,method=f"cpu_trf_{workers}",run=rep,
                                host_wall_s=perf_counter()-t))
    if limit==min(8,len(packets)):
        singles=[Batch([item],kind,dev) for item in items]
        (single_wall,single_span),_ = time_call(lambda:[solve(x) for x in singles],3)
        summary.append(dict(batch=limit,method="fp64_serial_gpu",run="median_3",
                            host_wall_s=single_wall,device_span_s=single_span))
    for method,linear,guard in mode_rows:
        t = perf_counter()
        high = Batch(items,torch.float32 if method=="M1_fp32" else kind,dev)
        low = Batch(items,torch.float32,dev) if guard else None
        sync()
        pack=perf_counter()-t
        (wall,dt), (xx,stats,singular) = time_call(
            lambda:solve(high,low,linear=linear,mode=guard,compact=method=="fp64_compact"),3)
        xx = xx.detach().cpu().numpy()
        for idx, packet in enumerate(items):
            state=packet.state
            x=xx[idx,:len(state["x0"])].astype(np.float64)
            if method=="M0_fp64_chol" and limit==min(a.solver_limit,len(packets)):
                digest=lambda vec:sha256(np.asarray(vec,dtype="<f8").tobytes()).hexdigest()
                candidates_out[state["case"]]=dict(x=x.tolist(),x0_sha=digest(state["x0"]),
                    bounds_sha=digest(np.stack((state["lo"],state["hi"]))),
                    f0=state["f0"],fx=packet.exact.scalar(x),
                    projected_gradient=float(stats["projected_gradient"][idx]),
                    internal_stop=bool(stats["internal_stop"][idx]))
            gpu_rows.append(dict(case=state["case"],batch=limit,method=method,linear_fallback_total=singular,
                                 native_final=packet.exact.scalar(x), native_initial=state["f0"],
                                 bounds_ok=bool(((x>=state["lo"])&(x<=state["hi"])).all()),
                                 **{k:v[idx].item() for k,v in stats.items()}))
        summary.append(dict(batch=limit,method=method,run="median_3",host_wall_s=wall,
                            device_span_s=dt,host_pack_s=pack))
        dump("solver_gpu.csv",gpu_rows)
dump("solver_cpu.csv",cpu_rows)
dump("solver_timings.csv",summary)
(a.out/"geometry_candidates.json").write_text(json.dumps(candidates_out,indent=2)+"\n")
