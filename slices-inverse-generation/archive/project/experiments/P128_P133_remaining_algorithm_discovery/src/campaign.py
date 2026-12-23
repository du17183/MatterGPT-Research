"""Run the frozen experiment queue without accessing Final Holdout."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict,replace
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.stats import spearmanr
import torch

from common import HOME, EXP, dump, journal, append, write_csv, read_csv, receipt
from network import Spec, subset, wrap
from targets import relative_geometry_terms, state_loss
import fit
from arm_catalog import FULL, PRIMARY
from checks import net_smoke, pretext_smoke, build_codes, periodic_alternate, add_cycles


def setup(tag):
    p=HOME/tag
    p.mkdir(exist_ok=True)
    proto=p/"Experiment_Protocol.md"
    if not proto.exists():
        with proto.open("x") as f:
            f.write(f"# {tag} 独立执行合同\n\n")
            f.write("2026-12-02。沿统一合同和编排，不使用最终封存集。每一对共享发现面板与数据签名。按照附录约定分预算报告。\n\n")
            if tag in FULL:
                f.write("预先定义的神经臂和参数\n\n")
                for k,v in FULL[tag].items():
                    f.write(f"- {k} · {json.dumps(asdict(v),ensure_ascii=False)}\n")
            if tag in PRIMARY:
                main, baseline=PRIMARY[tag]
                f.write(f"\n主要神经比较为 {main} 相对 {baseline}。另保留共享 GNN、Stage 1/2、零残差。\n")
            f.write("\n[共同门槛](../Experiment_Protocol.md) · [运行目录](.)。\n")
    return p


def baseline_records():
    p=HOME/"shared"
    by=defaultdict(list)
    for f in ("native.jsonl","learned.jsonl"):
        for r in journal(p/f):
            by[r["arm"]].append(r)
    assert len(by["Stage1"])==len(fit.RAW["discovery"])
    return by


def pre_admission(tag,p,specs):
    result={}
    if tag=="I06":
        net_smoke()
        result["equivariance_suite"]="PASS"
    if tag=="I08":
        result=pretext_smoke()
        fit.load_pretrain()
    if tag=="I09":
        model=fit.build_load(HOME/"shared/Transformer",Spec())
        gradients=[]
        rng=np.random.default_rng(12809)
        front=list(model.blocks.parameters())
        for ids in rng.integers(len(fit.RAW["train"]),size=(24,fit.BATCH)):
            b=subset(fit.DATASETS["train"],ids)
            o=model(b)
            main=state_loss(o.f,o.c,b)
            require=torch.autograd.grad(main,front,allow_unused=True,retain_graph=True)
            for typ,val in zip(("length","angle","vector"),relative_geometry_terms(o,b),strict=True):
                alt=torch.autograd.grad(val,front,allow_unused=True,retain_graph=True)
                good=[(a.flatten(),z.flatten()) for a,z in zip(require,alt,strict=True) if a is not None and z is not None]
                u=torch.cat([a for a,z in good])
                v=torch.cat([z for a,z in good])
                cos=float(torch.dot(u,v)/(u.norm()*v.norm()).clamp_min(1e-8))
                gradients.append(dict(component=typ,main_norm=float(u.norm()),aux_norm=float(v.norm()),cosine=cos))
        write_csv(p/"task_gradients.csv",gradients)
        dec={k:sum(r["cosine"]<0 for r in gradients if r["component"]==k)/24 for k in ("length","angle","vector")}
        result.update(negative_cosine_fraction=dec,weight_sensitivity=[.02,.04,.08])
        if max(dec.values())>=.25:
            specs["Adaptive"]=Spec(loss_mode="adaptive")
        for weight in (".02",".08"):
            specs["Joint_"+weight]=Spec(loss_mode="multitask/"+weight,update_limit=2000)
    if tag=="I10":
        fit.CODES,result=build_codes(fit.DATASETS["train"],fit.DATASETS["validation"])
        torch.save(fit.CODES,p/"training_codebooks.pt")
        for name,v in list(specs.items()):
            if v.pretext not in result["qualified"]:
                del specs[name]
        if "LocalVQ" not in specs:
            result["stop_reason"]="训练码本的校准 Oracle 未超过 Stage 1 RMS"
    if tag=="I13":
        train=fit.RAW["train"]
        validation=fit.RAW["validation"]
        modified=[]
        deltas=[]
        candidates=train+validation
        for r in candidates:
            alt=periodic_alternate(r)
            f=np.asarray(r["F0"])
            y=np.asarray(r["Y"])
            deltas.append((fit.rms(f,y),fit.rms(f,alt)))
            padded=np.zeros((20,3),np.float32)
            padded[:len(y)]=alt
            modified.append(padded)
        val=np.array(deltas[len(train):])
        amount=float((val[:,0]-val[:,1]).mean()/val[:,0].mean())
        result=dict(validation_n=len(val),fraction_with_changed_registration=float(np.mean(val[:,0]-val[:,1]>1e-5)),
                    validation_oracle_rms_gain=amount,max_periodic_witness_per_record=64)
        if amount<.01 or result["fraction_with_changed_registration"]<.03:
            result["stop_reason"]="精确周期自同构替代注册的校准收益达不到 1% 或覆盖不足 3%"
        else:
            fit.DATASETS["train"]["y_alt"]=torch.tensor(np.stack(modified[:len(train)]))
            fit.DATASETS["validation"]["y_alt"]=torch.tensor(np.stack(modified[len(train):]))
    if tag=="I14":
        for split in ("train","validation"):
            result[split]=add_cycles(fit.RAW[split],fit.DATASETS[split])
        if min(v["graphs_with_independent_edge_cycle_rows"] for v in result.values())==0:
            result["stop_reason"]="独立边头没有可用的周期闭合约束"
    if tag=="I16":
        val=fit.DATASETS["validation"]
        m=val["mask"]
        d2=wrap(val["f"]-val["y"]).square().mean(-1).masked_fill(~m,0)
        n=np.asarray(m.sum(1))
        vals=-np.sort(-d2.numpy(),axis=1)
        head=[np.arange(d2.shape[1])<np.maximum(1,np.ceil(k*n))[:,None] for k in (.10,.25)]
        total=float(vals.sum())
        v=[float((vals*h).sum()/total) for h in head]
        adj=(val["a"].numpy()>0)&(~np.eye(d2.shape[1],dtype=bool)[None])
        membership=(d2.argsort(descending=True).argsort().numpy()<np.ceil(n*.25)[:,None])&m.numpy()
        within=(adj&membership[:,None]&membership[:,:,None]).sum()
        denom=adj.sum()
        null=float(sum(a.sum()*h*(h-1)/(nn*(nn-1)) for a,h,nn in zip(adj,membership.sum(1),n,strict=True) if nn>1)/denom)
        model=fit.build_load(HOME/"shared/Transformer",Spec())
        oracle=fit.predict(model,"validation",dtype="gate_oracle")
        native=np.mean([fit.rms(np.asarray(r["F0"]),np.asarray(r["Y"])) for r in fit.RAW["validation"]])
        oraclegain=1-fit.score(oracle,"validation")[0]/native
        result=dict(top10_squared_error=v[0],top25_squared_error=v[1],adjacent_pair_fraction=float(within/denom),
                    random_expected_adjacent_fraction=null,oracle_candidate_gain=float(oraclegain),
                    ceiling_uses_true_label=True)
        if oraclegain<.05:
            result["stop_reason"]="已训练残差的真实标签 Oracle 局部选择未达到 Stage 1 的 5% 改善"
    if result:
        dump(p/"mechanism_checks.json",result)
    return result


def fit_many(p,specs):
    plan=[(p,a,spec,"experiment",None) for a,spec in specs.items()]
    if not plan:
        return []
    with ProcessPoolExecutor(max_workers=min(len(plan),6)) as pool:
        return list(pool.map(fit.start_algorithm,plan))


def diagnostic_preds(tag,p,specs):
    all_preds=[]
    for name,s in specs.items():
        model=fit.build_load(p/name,s)
        preds=fit.predict(model,"discovery",fit.CODES.get(s.pretext),keep_path=tag=="I07")
        all_preds.extend(r | {"arm":name} for r in preds)
    if tag=="I07":
        rmap={r["id"]:r for r in fit.RAW["discovery"]}
        diag=[]
        for d in all_preds:
            base=rmap[d["id"]]
            old=fit.rms(np.asarray(base["F0"]),np.asarray(base["Y"]))
            for i,px in enumerate(d["path"],1):
                step=fit.rms(np.asarray(px["F"]),np.asarray(base["Y"]))
                diag.append(dict(arm=d["arm"],id=d["id"],step=i,rms=step,
                                 cell=fit.spd_error(np.asarray(px["H"]),np.asarray(base["HY"])),
                                 original_rms=old,damaged_first_good=old<=.015 and step>.015))
        write_csv(p/"iteration_rms.csv",diag)
        for a in ("Shared2","Shared4","Separate2","Deep2","Monotonic2"):
            for idx in range(1,specs[a].repeat):
                all_preds.extend([d | d["path"][idx-1] | {"arm":f"{a}_Iter{idx}"}
                                  for d in list(all_preds) if d["arm"]==a])
    if tag=="I16":
        model=fit.build_load(HOME/"shared/Transformer",Spec())
        for arm,dtype in (("RandomGate","gate_random"),("OracleGate","gate_oracle")):
            all_preds.extend(r | {"arm":arm} for r in fit.predict(model,"discovery",dtype=dtype))
    if tag=="I11":
        tr=fit.build_load(HOME/"shared/Transformer",Spec())
        gn=fit.build_load(HOME/"shared/GNN",Spec(route="gnn"))
        a,b=(fit.predict(s,"discovery") for s in (tr,gn))
        for s,t in zip(a,b,strict=True):
            assert s["id"]==t["id"]
            af,bf=np.array(s["F"]),np.array(t["F"])
            df=(bf-af+.5)%1-.5
            all_preds.append(dict(id=s["id"],F=(af+df/2).tolist(),
                                  H=((np.array(s["H"])+np.array(t["H"]))/2).tolist(),
                                  uncertainty=float(np.square(df).mean()**.5),model_s=s["model_s"]+t["model_s"],arm="Ensemble"))
    return all_preds


def risk_curves(by,p):
    q=[]
    candidates=["Gaussian","Circular","Ensemble"]
    s1={r["id"]:r for r in by["Stage1"]}
    for name in candidates:
        rows=sorted(by[name],key=lambda r:r["uncertainty"])
        err=np.array([r["fractional_rms"] for r in rows])
        rg=np.array([r["uncertainty"] for r in rows])
        for c in (.10,.25,.50,.75,1.):
            # Descriptive risk/coverage curve, not a deployment cutoff.
            n=round(c*len(rows))
            change=(sum(r["fractional_rms"] for r in rows[:n])+sum(s1[r["id"]]["fractional_rms"] for r in rows[n:]))/len(rows)
            q.append(dict(arm=name,coverage=c,accepted=n,accepted_rms=float(err[:n].mean()),fallback_policy_rms=float(change),
                          spearman=float(spearmanr(rg,err).statistic),
                          mean_uncertainty=float(rg[:n].mean()),absolute_scale_calibration_gap=float(abs(rg[:n].mean()-err[:n].mean()))))
    write_csv(p/"risk_coverage.csv",q)


def efficiency(p):
    out=[]
    plan=[]
    from shutil import copyfile
    init=HOME/"shared/TopologyMask_i08_initialization.pt"
    if not init.exists():copyfile(p/"TopologyMask/pretrain.pt",init)
    for frac in (.10,.25,.50):
        for key,warm in (("Plain",None),("Topology",str(init))):
            plan.append((p,key+str(int(frac*100)),Spec(fraction=frac,update_limit=2000),"data efficiency",warm))
    with ProcessPoolExecutor(max_workers=6) as pool:
        stats=list(pool.map(fit.start_algorithm,plan))
    for task,c in zip(plan,stats,strict=True):
        _,key,spec,_,warm=task
        model=fit.build_load(p/key,spec)
        a,b,n=fit.score(fit.predict(model,"discovery"),"discovery")
        out.append(c | dict(rms=a,cell=b,finite_cells=n,shared_pretrain_cost_in_full_report=warm is not None))
    write_csv(p/"data_efficiency.csv",out)
    return stats


def run_one(tag):
    start=perf_counter()
    p=setup(tag)
    specs=dict(FULL[tag])
    pre=pre_admission(tag,p,specs)
    if "stop_reason" in pre:
        dump(p/"result.json",dict(direction=tag,status="STOP",test="NOT_RUN",gate1=False,gate2=False,
                                  reason=pre["stop_reason"],mechanism=pre,wall_s=perf_counter()-start))
        return
    costs=fit_many(p,specs)
    preds=diagnostic_preds(tag,p,specs)
    with (p/"predictions.jsonl").open("x") as f:
        for y in preds:append(f,y)
    by=baseline_records()
    by.update(fit.evaluate_preds(preds))
    summary={k:fit.panel_stats(rows) for k,rows in by.items()}
    all_vs_native={k:fit.comparisons(v,by["Stage1"]) for k,v in by.items() if k!="Stage1"}
    cand,base=PRIMARY[tag]
    gate=fit.primary_gate(by[cand],by[base],by["Stage1"])
    base_spec=specs.get(base,Spec())
    base_dir=p if base in specs else HOME/"shared"
    budget=fit.compare_budget(p/cand,specs[cand],base_dir/base,base_spec)
    budget_rms_gain=1-budget["discovery_rms"][0]/budget["discovery_rms"][1]
    gate["equal_arithmetic"]=budget
    gate["equal_arithmetic_rms_gain"]=budget_rms_gain
    if abs(budget["fractional_cost_mismatch"])>.05 or (gate["gate1"] and budget_rms_gain<0):
        gate.update(status="STOP",gate1=False,reason="主要机制未能在预设算术匹配门中成立")
    gates=fit.comparisons(by[cand],by["Stage2"])
    a,e,z=summary[cand],summary["Stage1"],summary["Stage2"]
    wall=(e["recorded_native_s"]+a["model_s"])/z["recorded_native_s"]
    gate["stage2_comparison"]=gates
    gate["stage2_wall_ratio_descriptive"]=wall
    gate["stage2_exact_equal_timing"]=False
    hardids={r["id"] for r in by["Stage1"] if not r["legality"] or r["e2"]!="EQUAL"}
    if len(hardids)>=32:
        hard=fit.comparisons(*[[r for r in by[k] if r["id"] in hardids] for k in (cand,"Stage1")])
        gate["stage1_hard_comparison"]=hard
        gate["gate2_hard_screen_only"]=fit.pass_quality(hard) and fit.pass_quality(gate["native"])
    if tag=="I07":
        gate["against_equal_depth_single"]=fit.comparisons(by["Shared2"],by["SingleDepth4"])
        gate["capacity_guard_pass"]=fit.pass_quality(gate["against_equal_depth_single"])
        if not gate["capacity_guard_pass"] and gate["gate1"]:
            gate.update(status="STOP",gate1=False,reason="不超过等计算推理深度的单步网络")
    if tag=="I08":
        gate["against_more_supervised"]=fit.comparisons(by[cand],by["LongDirect"])
        gate["against_untrained"]=fit.comparisons(by[cand],by["Transformer"])
        if gate["gate1"] and not fit.pass_quality(gate["against_more_supervised"]):
            gate.update(status="STOP",gate1=False,reason="未确认超出等额普通监督训练")
        costs.extend(efficiency(p))
    if tag=="I11":
        risk_curves(by,p)
        if gate["gate1"]:
            gate.update(status="CONDITIONAL GO",gate2=False,reason="风险覆盖尚待验证可部署的回退收益")
    with (p/"endpoint_metrics.jsonl").open("x") as f:
        for k,v in by.items():
            if k in ("Stage1","Stage2","Transformer","GNN"):
                continue
            for item in v:append(f,item)
    write_csv(p/"cost.csv",costs)
    dump(p/"result.json",gate | dict(direction=tag,primary=[cand,base],summary=summary,vs_stage1=all_vs_native,
                                     auxiliaries={k:fit.comparisons(v,by[base]) for k,v in by.items() if k not in (base,"Stage1","Stage2")},
                                     wall_s=perf_counter()-start,mechanism=pre))
    print("RESULT",tag,gate["status"],gate["comparison"]["fractional_rms"]["relative"],flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("directions",nargs="+")
    args=parser.parse_args()
    torch.set_num_threads(1)
    fit.init_data()
    for tag in args.directions:
        print("START",tag,flush=True)
        run_one(tag)


if __name__=="__main__":
    main()
