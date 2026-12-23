"""Produce all P258-P260 tables from the persisted experiment receipts."""
from collections import Counter,defaultdict
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import statistics

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT.parent
A=ROOT/"P256_i13_failure_attribution"
B=ROOT/"P257_apcl_implementation"
C=ROOT/"P258_apcl_training_generation"
K=ROOT/"P259_best_of_k_teacher_distillation"
F=ROOT/"P260_final_decision"
D=ROOT/"data"

def read(p):
    return json.loads(p.read_text())

def rows(p):
    with p.open() as h:
        return list(csv.DictReader(h))

def sha(p):
    g=hashlib.sha256()
    with p.open("rb") as h:
        while v:=h.read(1<<20):
            g.update(v)
    return g.hexdigest()

def save(p,data):
    with p.open("x") as h:
        h.write(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n")

def put(p,formatted):
    if p.exists():
        assert p.read_bytes()==formatted, f"Refusing to replace mismatched report {p}"
        return
    with p.open("xb") as f:
        f.write(formatted)

def csv_out(p,rr):
    columns=list(dict.fromkeys(k for r in rr for k in r))
    f=io.StringIO(newline="")
    w=csv.DictWriter(f,fieldnames=columns)
    w.writeheader()
    w.writerows(rr)
    put(p,f.getvalue().encode())

def md(p,x):
    put(p,(x.strip()+"\n").encode())

def cp(p,q):
    if p.suffix==".md":
        def migrated(match):
            from os.path import relpath
            target=match.group(1)
            if "://" in target or target.startswith("#"):
                return match.group(0)
            resolved=(p.parent/target).resolve()
            return "]("+relpath(resolved,q.parent)+")"
        md(q,re.sub(r"\]\(([^)]+)\)",migrated,p.read_text()))
    else:
        put(q,p.read_bytes())

def table(h,data):
    return "\n".join(["| "+" | ".join(h)+" |","|"+"|".join("---" for _ in h)+" |"]+
           ["| "+" | ".join(str(v).replace("|","｜") for v in row)+" |" for row in data])

def pp(x):
    return f"{100*x:+.2f} pp" if x is not None else "未核查"

def ci(z):
    return f"[{100*z[0]:+.2f}, {100*z[1]:+.2f}] pp" if None not in z else "未核查"

def nval(x):
    return f"{x:.5f}" if x is not None else "未核查"

def count(x,n):
    return f"{x*n:.0f}/{n}" if x is not None else "未核查"

def effects(v):
    out=[]
    for role,metrics in v["comparisons"].items():
        for n in ("unique","eform_hit","gap_hit","joint","eform_mae","gap_mae"):
            obj=metrics[n]
            out.append(dict(comparison=role,metric=n,difference=obj["diff"],ci_lo=obj["ci"][0],
                ci_hi=obj["ci"][1],targets=obj["n"],wtl=obj["wtl"],p=obj["p"],holm=obj.get("holm_p")))
    return out

def contrast(v,keys):
    r=[]
    for b in keys:
        q=v["comparisons"][b];u=q["unique"];e=q["eform_hit"];j=q["joint"]
        r.append((b,pp(u["diff"]),ci(u["ci"]),pp(e["diff"]),pp(j["diff"]),u["wtl"]))
    return table(["对照","合理唯一差","目标配对 95% CI","形成能命中差","联合代理命中差","胜/和/负"],r)

def arm_table(data):
    return table(["臂","合理唯一","形成能命中","带隙命中","联合代理命中","库外合理"],[
        (k,count(x["unique"],x["requests"]),count(x["eform_hit"],x["requests"]),
         count(x["gap_hit"],x["requests"]),count(x["joint"],x["requests"]),count(x["novel"],x["requests"]))
        for k,x in data["arms"].items()])

def stage_cost(root):
    g=read(root/"generation_receipt.json")
    geo=read(root/"evaluation/work/geometry_receipt.json")
    al=read(root/"evaluation/work/alignn/receipt.json")
    p0=read(root/"evaluation/work/p0/receipt.json")
    pre=read(root/"metric_receipt.json")
    return dict(n=g["requests"],gen_s=sum(a["wall_s"] for a in g["arms"]) if "arms" in g else None,
       forwards=sum(a["forwards"] for a in g["arms"]) if "arms" in g else g["forwards"],
       geo=geo["seconds"],geo_jobs=geo["job_count"],geo_statuses=geo["statuses"],cpu_workers=geo["workers"],
       p0_s=p0["wall_s"],alignn_s=al["wall_s"],dedup_s=pre["seconds"])

def training_info(stage):
    t=read(D/stage/"training/receipt.json")
    return [dict(arm=k,device=t["device"],seed=t["seed"],**r) for k,r in t["arms"].items()]

def complete_apcl(apcl):
    smoke=read(B/"apcl_smoke_receipt.json")
    assert all(r["pass_smoke"] for r in smoke)
    tr=read(D/"apcl/training/receipt.json")
    rec=training_info("apcl")
    csv_out(C/"P258_APCL_Training_Results.csv",rec)
    all_curves=[]
    for arm in tr["arms"]:
        all_curves.extend(dict(arm=arm,**r) for r in rows(D/"apcl/training"/f"{arm}_learning.csv"))
    csv_out(C/"P258_Training_Curves.csv",all_curves)
    checks=[(r["n"],r["updates"],nval(r["initial_NLL"]),nval(r["final_NLL"]),r["pass_smoke"]) for r in smoke]
    md(B/"P257_GO_STOP_Decision.md",f"""# P257 PASS，放行 P258

{table(["真实结构","更新","初始完整 NLL","最终完整 NLL","通过"],checks)}

训练目标合法性、EOS、padding、两个 KL 和数值梯度通过。试验臂与参照锁定，不用小样本学习曲线推断生成收益。
""")
    main=contrast(apcl,["A5-A0","A5-A0F","A5-A1","A5-A3","A5-A6","A5-A7"])
    whole=tr["validation"]
    guard=table(["臂","合法目标概率","非法质量","Full KL","Legal KL","Legal JS 形成能","Legal JS 带隙"],[
        (a,*[nval(r[k]) for k in ("target_legal","invalid_mass","full_kl_ref","legal_kl_ref","legal_js_energy_only","legal_js_gap_only")])
        for a,r in whole.items()])
    md(C/"P258_GO_STOP_Decision.md",f"""# P258 STOP 本轮 APCL

{main}

{guard}

A5 与 A3 比较固定和自适应。A5 与 A6 比较全词表参考 KL。A7 为等边际权重随机对照。A0F 用 {tr['arms']['A0F']['steps']} 步做约等 FLOPs，其预算相对 A5 独立运行（含 reference）为 {tr['a0f_matched_ratio']:.4f}。其余臂统一 128 步与 136,362 Token。A25/A75 仅跑训练与冻结前缀验证，不参与生成胜者选择。另做了合法集大小、语义阶段和三信号组合的等 Token 前缀消融，定义在各自训练前写定，落盘晚于主门约 2.61 秒，三者均未运行自由生成。

正式主比较上的区间使用 12 目标配对、Holm 与锁定护栏。形成能、带隙和联合命中为冻结 ALIGNN 代理。D4 仅在同一 A5 池单列。小规模实际条件干预未参与主门。P258 未通过，启动 I18。

[额外状态消融](P258_State_Ablation_Prefix_Results.csv)
""")
    cost=stage_cost(D/"apcl/discovery")
    md(C/"P258_Compute_Cost.md",f"""# P258 成本

CPU 预处理和师生训练 {tr['cpu_seconds']:.2f}s。共同缓存 FP32 reference 计 {tr['cache']['teacher_calls']} 前向、{tr['cache']['bytes']:,} 字节与 {tr['cache']['seconds']:.2f}s。各 KL/自适应臂的独立成本列估计额外冻结前向，不将共享预计算当免费。推理无额外模型。新候选共 {cost['n']} 个，批前向 {cost['forwards']} 次，P96 {cost['geo_jobs']} 个去重作业用 {cost['geo']:.2f}s。ALIGNN {cost['alignn_s']:.2f}s。GPU 0 GPU·h。其余逐臂与阶段见日志。
""")
    return main,guard,cost

def complete_teacher(i18):
    q=read(K/"teacher_data_gate.json")
    tr=read(D/"teacher/training/receipt.json")
    csv_out(K/"P259_Training_Results.csv",training_info("teacher"))
    qq=rows(K/"P259_Teacher_Selection_Results.csv")
    every=defaultdict(list)
    for row in qq:
        every[row["rule"]].append(row)
    measures=table(["规则","池","加权 E MAE","加权 bandgap MAE","加权联合命中"],[
        (r,len(z),*(f"{statistics.mean(float(q[k]) for q in z):.4f}" for k in ("eform_mae","gap_mae","joint")))
        for r,z in sorted(every.items())])
    hist=read(K/"teacher_candidates_with_probs.json")
    dense=sum(len({r["within_pool_cluster"] for r in g["items"]})<len(g["items"]) for g in hist)
    md(K/"P259_Candidate_Selection_Analysis.md",f"""# 旧教师池的真实数据复用

{q['all_pools']} 池、{q['raw_requests']} 个总请求，最终 {q['eligible_rows']} 个可核实的独立 E3 候选。{q['eligible_pools']} 池达到 ≥3 个入选的门。{dense} 池含至少一对属于同几何簇但不同 E3 的候选，因此簇频惩罚在这组池中有作用。每个教师候选保存 E3 证书、原始种子、完整 Token、两类概率、冻结 CIF 与候选权重。

{measures}

旧池的属性是代理，T1/T3 选择和质量汇报有同源性。未增加教师样本，也未使用后续学生评价目标选择教师。所有历史失败保留在 manifest。D4 只比对已有选择算法。

[实际 Token 概率与候选](teacher_candidates_with_probs.json) · [原请求审计](P259_Teacher_Data_Manifest.csv)
""")
    cost=stage_cost(D/"teacher/discovery")
    div=[dict(arm=k,geometry=v["geometry"],samecomp=v["samecomp_geometry"],
              novelty=v["novel"],composition_unique=v["composition_unique"],max_share=v["composition_max_share"])
         for k,v in i18["arms"].items()]
    csv_out(K/"P259_Diversity_Analysis.csv",div)
    cmp=contrast(i18,["KD5-B1","KD5-D1","KD5-KD2","KD5-KD3","KD5-KD4","KD5-KD6"])
    s={r["arm"]:r for r in read(D/"teacher/discovery/generation_receipt.json")["arms"]}
    pc=q["teacher_cost"]
    offline=sum(r["gen_s"]+r["recon_incremental_s"]+r["nominal_alignn_alloc_s"] for r in pc)+tr["arms"]["KD5"]["seconds"]+q["seconds"]
    e=sum(r["gen_s"]+r["recon_incremental_s"]+r["nominal_alignn_alloc_s"] for r in pc)/q["raw_requests"]
    # Same reconstruction/evaluation average is applied to each generated request in this hypothetical cost comparison.
    student=s["KD5"]["wall_s"]/s["KD5"]["requests"]
    teacher=s["B1"]["wall_s"]/s["B1"]["requests"]
    marginal=e-sum(r["gen_s"] for r in pc)/q["raw_requests"]
    gap=8*(teacher+marginal)-(student+marginal)
    cut=int(math.ceil(offline/gap)) if gap>0 else None
    md(K/"P259_Compute_Amortization.md",f"""# 教师成本与摊销

本轮教师新生成 0，请求预算来自先前实测的 192 条候选。冻结甲乙各臂的生成、重建及按实际去重作业分摊的 ALIGNN 概算分别保留。历史支出和当期重放均不能算作免费。实际监督样本 {q['pilot_trainage']} 个，同池质量筛选与概率回放合计 {q['seconds']:.2f}s（含 I/O）。KD5 本轮学生训练 {tr['arms']['KD5']['seconds']:.2f}s，单路径 CPU 生成 {student:.3f}s/请求。C2 检查包含于生成时间，没有单独的影响归因。

假设相同平均请求的重建和预测成本，固定八候选教师每次相对学生多花约 {gap:.3f}s。历史教师端点、概率/选池和训练等投入约 {offline:.2f}s。在相同目标质量的前提下，粗略盈亏平衡为 {cut if cut is not None else '无'} 次请求。此为资源摊销情景，无 P0 独立摊销，也不构成达同等质量的实证。蒸馏未过主门，不能推导可部署节省。

[机器收据](teacher_data_gate.json) · [学生权重收据](../data/teacher/training/receipt.json)
""")
    token_table=table(["臂","有效 Token","训练 FLOP 估计","相同结构曝光"],[
        (k,r["tokens"],r["est_FLOPs"],r["struct_slots"]) for k,r in tr["arms"].items()])
    md(K/"P259_GO_STOP_Decision.md",f"""# P259 STOP 本轮 I18

{cmp}

{token_table}

KD5 的真实端点未通过原定的三项最小改进门。D1 以原生成数据的真标签训练，并逐槽匹配 KD5 序列长。其余候选策略的天然序列长度不同，实际 Token/FLOP 偏差保留，不声明训练算力完全等同。一个训练 Seed、12 个目标、代理同源且没有新的独立 DFT 真值，限定了可写的结论。
""")
    return cmp,cost,measures,token_table

def report_costs(ac,tc,apcl,i18):
    phase_rows=[]
    cost_rows=[]
    for stage,cost,result in (("APCL",ac,apcl),("I18",tc,i18)):
        directory="apcl" if stage=="APCL" else "teacher"
        result_path=D/directory/"discovery"
        wall=sum(cost[k] for k in ("gen_s","geo","p0_s","alignn_s","dedup_s"))+result["seconds"]
        qualified=sum(r["joint_unique"]*r["requests"] for a,r in result["arms"].items() if not a.endswith(("_D2","_D4")))
        phase_rows.append((stage,cost["n"],cost["forwards"],f"{cost['gen_s']:.2f}",cost["geo_jobs"],
              f"{cost['geo']:.2f}",f"{cost['p0_s']:.2f}",f"{cost['alignn_s']:.2f}",
              f"{cost['dedup_s']+result['seconds']:.2f}",f"{qualified*60/wall:.3f}"))
        training=read(D/directory/"training/receipt.json")
        raw=list(map(json.loads,(result_path/"raw.jsonl").open()))
        for r in read(result_path/"generation_receipt.json")["arms"]:
            name=r["arm"]; tr=training["arms"].get(name,{})
            n=sum(s["logical_tokens"] for s in raw if s["arm"]==name)
            cost_rows.append(dict(stage=stage,arm=name,requests=r["requests"],physical_forwards=r["forwards"],
              sample_seconds=r["wall_s"],logical_tokens=n,tokens_per_second=n/r["wall_s"],
              train_seconds=tr.get("seconds"),train_tokens=tr.get("tokens"),train_flops=tr.get("est_FLOPs",tr.get("model_train_flops")),
              extra_reference_flops=tr.get("ref_forward_FLOPs"),
              gpu_hours=0))
    csv_out(F/"P260_Per_Arm_Cost.csv",cost_rows)
    md(F/"P260_Compute_Cost_Summary.md",f"""# P256–P260 成本

| 资源 | 用量 |
| --- | --- |
| GPU | 0 GPU·h，预算上限 12 |
| 运行设备 | compute-1 CPU。两台 H20 主机预检均无完全空闲卡 |
| P256 预测 | 3 个冻结模型，96 个验证结构，36,996 条模型位置记录 |
| P258 A0F/A5 预算 | 单臂模型 FLOPs 差约 {(read(D/"apcl/training/receipt.json")['a0f_matched_ratio']-1)*100:+.3f}%，计入冻结参考前向 |
| I18 训练 | D1 与 KD5 逐训练槽近似等 Token。其余教师策略的长度偏差逐臂报告 |

{table(["阶段","请求","物理 batch 前向","采样 s","去重重建作业","P96 s","P0 s","ALIGNN s","统计与去重 s","合格唯一/分钟"],phase_rows)}

端到端吞吐以各阶段的合计合理唯一且双代理达标数除以该阶段各活动壁钟之和。使用阶段间统一的 CPU 后端，通过共享重建和代理缓存减少重复作业。该口径不作为单臂吞吐提升证据。属性扰动为额外的 168 次诊断，不进入主试验表。训练成本另计。历史教师 P96、ALIGNN 和选择非免费，收据、运行分配、条件性盈亏平衡及共享限制单列。没有任何一臂确认质量非劣后的吞吐优势。

[逐臂成本](P260_Per_Arm_Cost.csv) · [P258 成本](../P258_apcl_training_generation/P258_Compute_Cost.md) · [教师摊销](../P259_best_of_k_teacher_distillation/P259_Compute_Amortization.md) · [资源预检](../logs/gpu_preflight.txt)
""")

def main():
    apcl=read(C/"P258_gate.json")
    i18=read(K/"P259_gate.json")
    assert apcl["go"] is False and i18["go"] is False, "A positive pilot requires independent confirmation"
    main_effect,validation,ac=complete_apcl(apcl)
    teacher_effect,tc,teacher_select,teacher_tokens=complete_teacher(i18)
    report_costs(ac,tc,apcl,i18)
    for p,q in (
        (A/"P256_I13_Reproduction.md","I13_Reproduction.md"),
        (A/"P256_Property_Degradation_Analysis.md","I13_Property_Degradation_Analysis.md"),
        (A/"P256_Token_Level_Attribution.csv","Token_Level_Attribution.csv"),
        (B/"P257_APCL_Mathematical_Definition.md","APCL_Mathematical_Definition.md"),
        (B/"P257_Loss_Ablation.csv","APCL_Loss_Ablation.csv"),
        (C/"P258_APCL_Training_Results.csv","APCL_Training_Results.csv"),
        (C/"P258_Generation_Results.csv","APCL_Generation_Results.csv"),
        (K/"P259_Teacher_Selection_Results.csv","Teacher_Selection_Results.csv"),
        (K/"P259_Training_Results.csv","I18_Training_Results.csv"),
        (K/"P259_Generation_Results.csv","I18_Generation_Results.csv"),
    ):
        cp(p,F/("P260_"+q))
    teacher=K/"teacher_candidates_with_probs.json"
    info={r["stable_id"]:r for p in read(teacher) for r in p["items"]}
    csv_out(F/"P260_Teacher_Data_Manifest.csv",[
      dict(r,weight=info[r["stable_id"]]["weight"] if r["stable_id"] in info else None,
           property_rank_zero_based=info[r["stable_id"]]["property_rank"] if r["stable_id"] in info else None,
           in_frozen_D4=info[r["stable_id"]]["in_D4"] if r["stable_id"] in info else None,
           replay_asset=teacher.relative_to(ROOT) if r["stable_id"] in info else None)
      for r in rows(K/"P259_Teacher_Data_Manifest.csv")])
    fr=rows(C/"P258_Free_Generation_Condition_Response.csv")
    supplemental=rows(C/"P258_State_Ablation_Prefix_Results.csv")
    for phase in ("apcl","teacher","response"):
        pv=D/phase
        raw=pv/"discovery/raw.jsonl"
        train=D/("apcl" if phase=="response" else phase)/"training"
        weight=read(train/"receipt.json")
        raw_sha=read(pv/"discovery/generation_receipt.json")["output_sha"]
        key_recs=[]
        for x in map(json.loads,raw.open()):
            arm=x["arm"].split("_",1)[0] if phase=="response" else x["arm"]
            stage=weight["arms"].get(arm,{})
            seed=x["sampling_seed"]
            salt=None
            if phase=="response":
                salt="P258 standalone response:"+x["target_id"]
                seed=int(hashlib.sha256(json.dumps(("P197 AR pairing",salt),sort_keys=True).encode()).hexdigest()[:15],16)
            key_recs.append(dict(request=x["row_id"],phase=phase,arm=arm,recorded_step=x["step"],
                checkpoint_updates=stage.get("steps",0),checkpoint_sha=stage.get("checkpoint_sha",x.get("checkpoint_sha")),
                recorded_pair_key=x["sampling_seed"],actual_batch_rng_seed=seed,engine_salt=salt,
                draw=x["draw_index"],raw_sha=raw_sha))
        csv_out(F/f"P260_{phase}_Run_Identities.csv",key_recs)
    csv_out(F/"P260_APCL_Property_Response.csv",[
        *(dict(evidence_scope="teacher_forced",**r) for r in rows(C/"P258_Property_Response.csv")),
        *(dict(evidence_scope="free_completion_small",**r) for r in fr),
        *(dict(evidence_scope="state_weight_validation_only",**r) for r in supplemental)])
    md(F/"P260_Run_Metadata_Notes.md","""# 生成身份补记

主试验复用 P225 锁定采样入口。原始日志中固定的 step 字段不适用于 A0F 或 I18，真实更新数以模型 SHA 对应的训练收据为准。响应诊断入口的原始 sampling_seed 字段是配对标识，随机数实际来自冻结 ar.generate 的 Torch 种子派生。三个身份 CSV 保留原字段并逐请求补记实际步数、权重和种子。原始日志与 SHA 仍完整保留。这两处记录问题不改变参与推理的实际权重、随机流、配对或统计结果。

[P258 主试验](P260_apcl_Run_Identities.csv) · [I18 主试验](P260_teacher_Run_Identities.csv) · [属性干预](P260_response_Run_Identities.csv)
""")
    csv_out(F/"P260_Paired_Effects.csv",[
        *(dict(route="APCL",**r) for r in rows(C/"P258_Paired_Effects.csv")),
        *(dict(route="I18",**r) for r in rows(K/"P259_Paired_Effects.csv"))])
    keys=("requests","reasonable","unique","duplicates","novel","novelty_unresolved","geometry","samecomp_geometry",
          "composition_unique","composition_max_share","clusters")
    csv_out(F/"P260_Diversity_Analysis.csv",[
        dict(route=route,arm=arm,**{k:stats[k] for k in keys})
        for route,v in (("APCL",apcl),("I18",i18)) for arm,stats in v["arms"].items()])
    csv_out(F/"P260_Independent_Confirmation.csv",[
       dict(method=m,status="NOT_RUN",reason=r,independent_targets=0,additional_train_seeds=0,gpu_h=0) for m,r in (
       ("APCL","P258 conjunctive gate false"),("I18","P259 conjunctive gate false"),
       ("APCL+I18","Neither direct component passed"),("P146 Final 160","Protected archive"))])
    a=apcl["comparisons"]["A5-A0"]["unique"]
    af=apcl["comparisons"]["A5-A0F"]["unique"]
    e=apcl["comparisons"]["A5-A1"]["eform_hit"]
    kt=i18["comparisons"]["KD5-D1"]["unique"]
    pr=table(["APCL，验证前缀","完整词表非法概率","合法形成能 JS","合法带隙 JS"],[
        (arm,nval(values["invalid_mass"]),nval(values["legal_js_energy_only"]),nval(values["legal_js_gap_only"]))
        for arm,values in read(D/"apcl/training/receipt.json")["validation"].items()
        if arm in ("B1","A0","A1","A3","A5","A6","A7")])
    md(F/"P260_GO_STOP_Decision.md",f"""# SECOND_CONTRIBUTION_NOT_FOUND

**APCL：STOP。** A5 相对等 Token MLE 得到 {pp(a['diff'])} 合理唯一产出差，95% CI {ci(a['ci'])}。相对约等 FLOPs MLE 得到 {pp(af['diff'])}，95% CI {ci(af['ci'])}。相对纯合法 I13 的形成能代理命中差为 {pp(e['diff'])}，95% CI {ci(e['ci'])}。联合预注册条件未通过。

{main_effect}

**I18：STOP。** KD5 相对近等曝光普通 MLE 得到 {pp(kt['diff'])} 合理唯一产出差，95% CI {ci(kt['ci'])}。联合门未过。旧池教师的多候选优化没有被证实迁移成单路径收益。

{teacher_effect}

各组为同训练初始化、一个训练 Seed、12 个新开发目标、每目标 8 条。每个区间按目标配对重抽，主要检验用符号置换与 Holm。失败保留在 96 个请求的分母。两个发现性面板互不复用。该裁决约束继续投入，不排除尚未验证的等价类模型、独立真值或大规模训练情形。P260 独立确认和组合为 NOT_RUN。没有读取 P146 Final 160，未修改 C2、D4 模块或冻结权重。

[APCL 护栏](../P258_apcl_training_generation/P258_Quality_Guardrails.csv) · [I18 护栏](../P259_best_of_k_teacher_distillation/P259_Quality_Guardrails.csv) · [配对值与校正](P260_Paired_Effects.csv)
""")
    md(F/"P260_Claim_Evidence_Matrix.md",f"""# 结论与证据

| 判断 | 证据与限制 |
| --- | --- |
| 【已直接核查】I13 复算的形成能代理命中下降 10.42 pp | 12 个原开发目标，96 个请求，一个训练 Seed。历史结果复算。 |
| 【已直接核查】合法归一化能消除非法质量惩罚，但 I13 在实际训练后非法质量上升 | P256 统一上下文实际预测与损失恒等式。固定 logits 下合法相对赔率不变。 |
| 【由数据推断】固定前缀的整体条件响应塌缩无法解释 I13 劣化 | 形成能合法 JS 为 .000513→.000526，带隙 .000289→.000294。不能定位自由生成过程的因果 Token。 |
| 【已直接核查】APCL 的参考保持与自适应训练可实现 | 两种 KL、padding、EOS、32 与 128 条真结构学习测试。 |
| 【已直接核查】APCL 未通过实际端点主门 | 新面板上相对普通 MLE {pp(a['diff'])}，相对约等算力 MLE {pp(af['diff'])}。一个训练 Seed。 |
| 【已直接核查】24 个历史教师池和 182 个独立合理候选可回放 | 绝对属性仍是代理，同源排序只作教师分配。 |
| 【已直接核查】I18 未通过实际端点主门 | 新面板上相对普通 MLE {pp(kt['diff'])}。一次真实小训练，无三 Seed 确认。 |
| 【无法核查】独立真实双属性改善与可部署摊销 | 本轮没有独立 DFT 真值，等质量盈亏平衡只作情景模型。 |
| 【由数据推断】本轮没有可放行的第二贡献 | 对两个训练机制及预设预算成立。 |

{pr}

[旧验证前缀复算](../P256_i13_failure_attribution/P256_Property_Degradation_Analysis.md) · [APCL 训练日志](P260_APCL_Training_Results.csv) · [自由生成条件干预](../P258_apcl_training_generation/P258_Free_Generation_Condition_Response.csv) · [教师与权重](P260_Teacher_Data_Manifest.csv)
""")
    d4=apcl["comparisons"]["A5_D4 - A5_D2"]
    md(F/"P260_Second_Contribution_Ranking.md",f"""# P260 可部署优先级与第二贡献排序

{table(["优先级","方法","域","本轮数据与裁决"],[
    (1,"原始 MatterGPT+C2","单路径主基线","沿用冻结强解码与原权重，两个面板分别为本轮冻结对照"),
    (2,"MatterGPT+C2+D4","需要候选选择的独立系统配置","保持历史定位。本轮补充的是同池 A5+D4 对 A5+D2，合理唯一差 "+pp(d4["unique"]["diff"])+"，不能跨模型外推"),
    ("未放行","APCL","训练目标","正确性通过，端点主门未通过："+pp(a["diff"])+" vs 等 Token MLE"),
    ("未放行","I18","教师分配与训练","真实训练通过，端点主门未通过："+pp(kt["diff"])+" vs 普通 MLE"),
    ("未运行","APCL+I18","算法组合","两条路线均未通过预先设定的独立门")
])}

历史 C2/D4 和本轮两个面板使用不同实验范围。两个 STOP 候选的数值来自不同目标面板，没有按百分点跨面板择优。
""")
    md(F/"P260_Thesis_Recommendation.md",f"""# 论文收口

保留有独立验证的 C2 结构约束解码作为主算法贡献。D4 继续作为固定候选池预算下的系统模块与比较基线，沿用它已有的证据等级。APCL 和 I18 转为可复现的负结果，保留为什么值得测、如何做等 Token/等算力比较、以及哪些端点没有达到门槛。

建议写法

> 固定同一预训练初始化和约束解码策略后，我们检验了带参考分布保持的约束似然和按目标与结构簇加权的教师续训。两个方向分别在各自的 12 个新开发目标上评价。它们在该训练预算、冻结评价链与预设放行标准下均未确认相对公平基线的独立生成增益。

形成能和带隙命中均指冻结代理。端点的结构合理性、结构去重、新颖性与属性命中分开报告。试验没有测量真实 DFT 属性、跨训练 Seed 普适性或增加教师池后能否超过公平基线。
""")
    md(F/"P260_README.md",f"""# P256–P260 · SECOND_CONTRIBUTION_NOT_FOUND

APCL 与 I18 完成了实际 CPU 训练与 C2 自由生成。APCL 960 个主请求，I18 672 个主请求，另有 168 个诊断请求。GPU 0 GPU·h。I13 历史下降复现，新增试验未放行第二创新点。

## APCL

{arm_table(apcl)}

## I18

{arm_table(i18)}

## 复核入口

- [预注册](../prereg.md) · [算法裁决](P260_GO_STOP_Decision.md) · [论文写法](P260_Thesis_Recommendation.md)
- [形成能与带隙响应](P260_APCL_Property_Response.csv) · [教师数据](P260_Teacher_Data_Manifest.csv) · [质量、多样性与配对](P260_Paired_Effects.csv)
- [推荐排序](P260_Second_Contribution_Ranking.md) · [成本](P260_Compute_Cost_Summary.md) · [原始文献与代码](P260_Literature_Novelty_Audit.md) · [历史范围](P260_Historical_Scope.md)
- [APCL 逐目标](../data/apcl/discovery/per_target.csv) · [I18 逐目标](../data/teacher/discovery/per_target.csv) · [原始资产完整性](SHA256SUMS)

所有候选序列、失败、重建和属性后端收据、推理权重、实际样本长度与预测次数，位于同一实验根目录的阶段子目录和 data 中。未进行三 Seed 独立确认，也未接触 P146 Final。
""")

if __name__=="__main__":
    main()
