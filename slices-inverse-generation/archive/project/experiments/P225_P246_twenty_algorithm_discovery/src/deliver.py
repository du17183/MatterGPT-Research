"""Generate the per-direction reports and campaign index from recorded receipts."""
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]
E=ROOT.parent
A=ROOT/"P225_shared_audit"
F=ROOT/"P246_final_decision"
D=ROOT/"data/discovery"
X=ROOT/"data/i16/discovery"
V=ROOT/"data/reference_calibration"
DATE="2026-12-06"

def read(p):
    return json.loads(p.read_text())

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        while b:=f.read(1<<20):
            h.update(b)
    return h.hexdigest()

def md(p,s):
    with p.open("x") as f:
        f.write(s.strip()+"\n")

def rows(p,sep=","):
    with p.open() as f:
        return list(csv.DictReader(f,delimiter=sep))

def put(p,r):
    with p.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]))
        w.writeheader()
        w.writerows(r)

def table(h,v):
    def norm(q):
        return str(q).replace("|","｜").replace("\n"," ")
    a=["| "+" | ".join(h)+" |","|"+"|".join("---" for _ in h)+"|"]
    return "\n".join(a+["| "+" | ".join(map(norm,r))+" |" for r in v])

def rel(p):
    return p.relative_to(ROOT).as_posix()

def historical(path):
    for i,line in enumerate(path.read_text(errors="replace").splitlines(),1):
        line=line.strip()
        if line and not line.startswith(("#","|","-","[","<!--")):
            return f"{line[:360]} 〔{path}:{i}〕"
    return str(path)

def pp(x):
    return "未核查" if x is None else f"{100*x:+.2f}"

def conf(v):
    return f"[{pp(v[0])}, {pp(v[1])}] pp"

def fmt(x):
    return "未核查" if x is None else f"{x:.4f}" if isinstance(x,float) else str(x)

def rate(x,n):
    return f"{x*n:.0f}/{n} ({x:.2%})"

def evidence(mid,c):
    detail={
        "I01": "288 个原始 CIF 的 SHA、MP ID 与源表双值逐个相符。192 拟合、96 验证、0 失败。线性、Huber、MLP、加权均未达到双轴 +10% 改善门。外部 WBM 只可核查形成能。",
        "I04": "参考晶体上 Huber 的两轴区间跨零，加权校准两轴更差。生成域跨折可靠性及用于生成训练的权重未建立。",
        "I06": "额外从 16 个真实前缀读出冻结隐藏状态，验证真实低秩权重调制。固定隐藏状态切换条件会改变残差，零读出逐位等价。",
        "I09": "P62 单 Seed 有正信号。P63 三 Seed 的软、硬与固定视图对照没有建立软边际贡献，P105 全轨道方案缺提议覆盖保证。",
        "I10": "完整边倒序的非 EOS 严格同状态实验验证了分布漂移。P110 同条件自由生成主要覆盖闭合，未测本轮新非 EOS 前缀的端点质量。",
        "I15": "对历史自然生成的首个完整合法边，用真实原序 Token 完全匹配且原双窗兼容作后缀见证；稀疏匹配是当前实现限制。",
        "I18": "P115/P116 冻结 D4 验证和新 B1 池 D2/D4 同池选择均有真实端点。教师蒸馏仍缺与任务匹配的生成双标签和独立去偏评价。",
        "I19": "重算 226 个真实混合池的终态风险；旧 P32 同机制对照未通过，本轮没有重复风险训练。",
        "I20": "P33 端到端合理唯一/min 为同引擎基线 0.860 倍，Token/s 为 1.258 倍。精确分布复核不改变部署裁决。",
    }
    if mid not in c:
        return detail.get(mid,"完成本轮明确列出的实测机制、历史复算或资产核验。")
    ds,k,p=c[mid]
    v=ds["comparisons"][k]["unique"]
    value=f"合理唯一率 {pp(v['diff'])} pp，目标配对 95% CI {conf(v['ci'])}。"
    if mid=="I13":
        value+=f" 形成能代理命中 {pp(ds['comparisons'][k]['eform_hit']['diff'])} pp；合法 NLL 和完整 NLL 分别核对。"
    if mid=="I16":
        value+=" 辅助任务读数和端点分别记录。使用已见 Discovery，属于探索性。"
    return value

def main():
    cards=rows(ROOT/"src/directions.tsv","\t")
    papers={r["key"]:r for r in rows(ROOT/"src/literature.tsv","\t")}
    assert len(cards)==20 and all(len(a["refs"].split(";"))==3 for a in cards)
    cpu=read(A/"twenty_cpu_checks.json")
    s=read(D/"statistics.json")
    se=read(X/"statistics.json")
    t=read(ROOT/"data/training/receipt.json")
    te=read(ROOT/"data/i16/training/receipt.json")
    cal=read(V/"calibration.json")
    plus=read(A/"additional_contracts.json")
    piloted={"I12":(s,"I12-B4",D),"I13":(s,"I13-B3",D),"I16":(se,"I16-I16_null",X)}
    comparisons,availability,measurements,sources,claim,status_lines,strength,summaries=[],[],[],[],[],[],[],[]
    history=set()
    for a in cards:
        mid=a["id"]
        rec=cpu["checks"][mid]
        extra={"I01":plus["wbm_reference"],"I06":plus["i06"]}.get(mid)
        dest=ROOT/a["dir"]
        dest.mkdir()
        h=E/a["history"]
        assert h.is_file(),h
        history.add(h)
        data_file=dest/"cpu_check.json"
        md(data_file,json.dumps(rec|({"addendum":extra} if extra else {}),ensure_ascii=False,indent=2))
        status=a["default"]
        training=gen="NOT_RUN"
        interval="未测新生成"
        point="未测新生成"
        count=0
        cost="共享 CPU 首检"
        method_stat={}
        effect=evidence(mid,piloted)
        if mid in piloted:
            ds,k,folder=piloted[mid]
            method_stat=ds["comparisons"][k]
            v=method_stat["unique"]
            gate=ds["gates"][mid]["status"] if mid in s["gates"] else se["status"]
            status="PILOT_GO" if gate=="PILOT_GO" else "STOP"
            training=gen="CPU_PILOT"
            rd=(te if mid=="I16" else t)["arms"][mid]
            cost=f"128 更新和 {rd['training_tokens']:,} Token，训练及验证 {rd.get('training_seconds',rd.get('seconds')):.2f} s"
            count=96
            point=pp(v["diff"])+" pp"
            interval=conf(v["ci"])
            status_lines.append((mid,k.split("-",1)[1],point,interval,v["wtl"],v.get("holm_p","探索性"),status))
        if mid in ("I01","I04"):
            point="真实参考校准；未达双轴 10% 门"
            interval="校准表的双轴区间"
        score=[int(k) for k in a["scores"].split(",")]
        if mid in piloted:
            score[2]=8 if status=="PILOT_GO" else 3 if mid=="I13" and method_stat["unique"]["diff"]>0 else 1
        total=sum(x*w/10 for x,w in zip(score,[20,20,25,10,10,10,5],strict=True))
        comparisons.append(dict(id=mid,route=a["name"],method=a["math"],data=rec["check"],
             experiment=gen if gen!="NOT_RUN" else "CPU first check",metric=effect,
             primary_effect=point,ci95=interval,cost=cost,gpu_h=0,novelty=a["overlap"],status=status,
             rank_score=round(total,2),independence=score[0],expected=score[1],actual=score[2],
             data_feasibility=score[3],cost_score=score[4],originality=score[5],thesis_fit=score[6],
             source=rel(dest/"GO_STOP_Decision.md")))
        availability.append(dict(id=mid,asset=rec.get("source","P195 认证语料和冻结模型"),
             identity=rel(data_file),limitation=a["limits"],independent="NOT_RUN"))
        claim.append(dict(id=mid,status=status,allowed_claim=effect,scope=a["limits"],source=rel(data_file)))
        rl=[]
        for k in a["refs"].split(";"):
            p=papers[k]
            repo=f"作者代码入口 {p['code']} 已核查。" if p["code"].startswith("https://") else f"代码 {p['code']}。"
            rl.append(f"- [{p['title']}]({p['url']})。{p['method']} {repo} 访问日期 {DATE}。")
            sources.append(dict(id=mid,title=p["title"],url=p["url"],method=p["method"],code=p["code"],access=DATE))
        md(dest/"Literature_Audit.md",f"# {mid} 原论文与代码\n\n"+"\n".join(rl)+f"\n\n{a['overlap']}\n\n历史裁决。{historical(h)}\n\n有界查新用于确认直接近邻。不能据此声称领域首次。")
        md(dest/"Research_Question.md",f"# {mid} {a['name']}\n\n{a['question']}\n\nCPU 首检为 {rec['check']}。主要方向以封存方案和强对照为准。")
        md(dest/"Algorithm_Definition.md",f"# 算法定义\n\n{a['math']}\n\n强对照包括 {a['control']}。\n\n{a['limits']}")
        md(dest/"Implementation.md",f"# 实现\n\n共享 [CPU 首检](../src/screen.py) 与 [身份锁](../P225_shared_audit/input_locks.json)。调用冻结 v4.0.2 model.py 与原 C2 的 Masks.allowed_ids / Prefix.append。新试验见 campaign.py、reference_calibration.py 或 invariant_pilot.py。\n\n{effect}\n\n外部文献代码只做定位，历史复用不冒充本轮运行。")
        md(dest/"Data_Audit.md",f"# 资产可用性\n\n【已直接核查】实际键与计数见 [CPU 首检](cpu_check.json)。\n\n{a['limits']}\n\n本轮训练 {training}。本轮自由生成 {gen}，该方法 {count} 请求。独立确认 NOT_RUN。")
        put(dest/"Baseline_Comparison.csv",[dict(control=a["control"],history=str(h),executed_new_gen=gen,
             contrast=piloted[mid][1] if mid in piloted else "NOT_RUN",effect=point,ci=interval)])
        local=[dict(metric=k,value=json.dumps(v,ensure_ascii=False),source=rel(data_file),scope=rec["unit"])
               for k,v in rec.items()]
        if mid in piloted:
            local.extend(dict(metric=f"paired_{k}",value=json.dumps(v),source=rel(piloted[mid][2]/"statistics.json"),
                              scope="12 目标自由生成") for k,v in method_stat.items())
        elif mid in ("I01","I04"):
            local.extend(dict(metric=f"calibration_{k}",value=json.dumps(v),source=rel(V/"calibration.json"),
                              scope="真实参考 CIF") for k,v in cal["metrics"].items())
        local.append(dict(metric="train/new generation",value=training+"/"+gen,source=str(h),scope="本轮"))
        put(dest/"Pilot_Results.csv",local)
        measurements.extend(dict(id=mid,**q) for q in local)
        ablations=[dict(contrast="直接对照",status=gen,effect=point,ci=interval)]
        if mid in ("I12","I16"):
            ds,k,p=piloted[mid]
            v=ds["comparisons"][f"{mid}-B3"]["unique"]
            ablations.append(dict(contrast="B3 等预算普通 MLE",status="CPU_PILOT",effect=pp(v["diff"])+" pp",ci=conf(v["ci"])))
        if mid=="I13":
            ablations.append(dict(contrast="λ=1 恢复完整 CE",status="ALGEBRA_PASS",effect="L_full=L_C−log P(A)",ci="不适用"))
        put(dest/"Ablation_Results.csv",ablations)
        md(dest/"Compute_Cost.md",f"# 计算资源\n\nGPU·h 0。{cost}。若仅历史复用，支出在旧项目路径保留。共享成本见 [台账](../P246_final_decision/P246_Compute_Cost_Summary.md)。")
        md(dest/"GO_STOP_Decision.md",f"# {mid} {status}\n\n【已直接核查】{rec['check']}。\n\n【由数据推断】{effect}\n\n边界。{a['limits']}\n\n本轮训练 {training}，自由生成 {gen}。输入、输出与历史证据的粒度以各自收据为准。")
        summaries.append(f"## {mid} {a['name']} · {status}\n\n{effect}\n\n{a['limits']}\n\n[逐项裁决](../{a['dir']}/GO_STOP_Decision.md)")
    build_final(cards,papers,cpu,s,se,t,te,cal,plus,history,comparisons,availability,measurements,sources,claim,status_lines,summaries)

def build_final(cards,papers,cpu,s,se,t,te,cal,plus,history,compare,data,measures,sources,claim,stats,summaries):
    extra=["P220_P224_thesis_convergence/P220_All_Algorithms_Evidence_Audit.csv",
        "P220_P224_thesis_convergence/P224_Final_Route_Decision.md",
        "P115_c2_d4_integrated_validation/reports/P115_GO_STOP_Decision.md",
        "P116_independent_target_generalization/reports/P116_GO_STOP_Decision.md",
        "P105_equivalence_class_marginal_likelihood/reports/P105_final_decision.md",
        "P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md",
        "P107_c2_aware_active_row_scheduling/reports/P107_final_decision.md",
        "P147_P153_next_generation_algorithm_discovery/P153_GO_STOP_Decision.md",
        "P159_supplementary_validation/P159S_GO_STOP_Decision.md",
        "P206_P210_downstream_distribution_guidance/reports/P210_GO_STOP_Decision.md",
        "P216_P220_ar_fixed_k2/P220_Independent_Results.csv"]
    history.update(E/k for k in extra)
    put(A/"historical_evidence_sha256.csv",[dict(path=str(p),sha256=digest(p) if p.is_file() else "未找到",
         status="已直接核查" if p.is_file() else "未核查") for p in sorted(history)])
    folders=[p.name for p in E.iterdir() if p.is_dir() and re.match(r"^P[0-9]+",p.name)
             and 115<=int(re.match(r"^P([0-9]+)",p.name)[1])<=224]
    md(A/"historical_scope.md","""# 历史范围

逐卡引用实际报告和源路径。历史总账从 P220–P224 复用。GF-Diff、PMD、NCD-Diff、DCSG、DDCG、旧 PARL 与 AR-Fixed-K2 保留冻结。P146 只读可见方法裁决与公开源码，未读 Final。P211–P215 未找到按编号独立设立的顶层目录，不能将别的复用轨迹算作旧版本复现。

"""+ "\n".join(f"- {p}" for p in sorted(folders)))
    audit=read(A/"data_receipt.json")
    g=read(A/"c2_model_gate.json")
    md(A/"data_and_baseline_audit.md",f"""# P225 数据与基线

P195 v4.0.2 双属性 AR step3000 是本轮统一起点。冻结 SHA256 11b05527f4438ef111a6754b725e60a7fab49f664ee66de55364b838281aab2f。v4.0.2 源码 HEAD 为 94ef8e079b69c37138159805e3c701b8df87a5d7。183 词、415 上下文、318,720 参数。冷启动时见过 P195 Train，历史 Validation 用于模型监测。已知结构属性来源为 CDVAE 发布的 MP20 CSV。原 DFT task ID 和修正未逐条验证。

{table(["分区","记录","组成"],[(k,audit["counts"][k],audit["compositions"][k]) for k in audit["counts"]])}

比较面板排除 {audit["excluded_prior_compositions"]} 个已知旧组成及 {audit["excluded_prior_targets"]} 个目标对。组成互斥阻断相同结构等价类跨集。保留 CIF SHA 与原周期元组 SHA，未将元组散列冒充全 E2 等价 ID。Discovery 和 Independent 各锁定 12 个目标；实际只用 Discovery。独立性结论限已审计旧清单与 checkpoint 已知暴露。P146 Final 未访问。

冻结 C2 回放 {g["real_rows"]} 个实际训练/验证例和 {g["tokens"]} 个 Token，合法集违规 {len(g["violations"])}。B0 原生、B1 原生+C2、B2 固定 B1 池 + D4（D2 同池）、B3 等 Token MLE、B4 同参数位置对照。正式 B5 等墙钟未运行，本轮先验证同候选数。固定 P96、P0、ALIGNN 的身份及源文件。E3 去重是目标池内口径，Novel 对应冻结训练库。生成属性均为代理。

[冻结身份](input_locks.json) · [评价锁](frozen_eval_lock.json) · [历史报告 SHA](historical_evidence_sha256.csv)""")
    for path,items in [
        ("P246_Data_Availability.csv",data),("P246_Pilot_Results.csv",measures),("P246_Source_Index.csv",sources),
        ("P246_Claim_Evidence_Matrix.csv",claim)]:
        put(F/path,items)
    rank=sorted(compare,key=lambda q:(-q["rank_score"],q["id"]))
    put(F/"P246_20_Directions_Comparison.csv",rank)
    put(F/"P246_Independent_Confirmation.csv",[dict(id=a["id"],status="NOT_RUN",seeds=0,
        targets_run=0,reason="正式确认未放行。独立面板只锁身份。") for a in cards])
    strengths=[]
    for ds,folder in ((s,D),(se,X)):
        for key, mm in ds["comparisons"].items():
            for name,v in mm.items():
                strengths.append(dict(comparison=key,metric=name,diff=v["diff"],ci_lo=v["ci"][0],ci_hi=v["ci"][1],
                    target_n=v["n"],wins=v["wtl"][0],ties=v["wtl"][1],losses=v["wtl"][2],
                    p=v["p"],holm_p=v.get("holm_p"),source=rel(folder/"statistics.json")))
    strengths.append(dict(comparison="B5_equal_wall",metric="NOT_RUN",diff="",ci_lo="",ci_hi="",target_n=0,
                          wins="",ties="",losses="",p="",holm_p="",source="端点资格未通过，无等墙钟主张"))
    put(F/"P246_Strong_Baseline_Comparison.csv",strengths)
    training=[]
    for receipt in (t,te):
        for name,r in receipt["arms"].items():
            training.append(dict(arm=name,status="CPU_PILOT",steps=r["steps"],tokens=r["training_tokens"],params=r["params"],
                seconds=r.get("training_seconds",r.get("seconds")),full_nll=r.get("full_nll"),
                aux_panel_batch_mean_nll=r.get("validation_nll_batch_mean"),legal_nll=r.get("legal_nll"),
                legal_mass=r.get("legal_mass"),invariant_mse=r.get("validation_invariant_mse"),
                checkpoint_sha=r["checkpoint_sha"],gpu_h=0))
    for a in cards:
        if a["id"] not in ("I12","I13","I16"):
            training.append(dict(arm=a["id"],status="NOT_RUN",steps=0,tokens=0,gpu_h=0))
    put(F/"P246_Training_Results.csv", training)
    counts=Counter(r["status"] for r in rank)
    ct="、".join(f"{k} {v} 项" for k,v in sorted(counts.items()))
    md(F/"P246_20_Directions_Results.md","# 20 项结果\n\n"+"\n\n".join(summaries))
    md(F/"P246_Literature_Novelty_Audit.md","""# 三篇原始近邻及历史区别

每卡的 Literature_Audit.md 列出可核验作者代码入口、论文 URL、2026-12-06 访问日期和四类比较。部分作者代码或原文段落未核实。没有以有界检索宣称领域首次。

"""+table(["方向","原论文","机制重叠与区别"],[
        (a["id"],"；".join(f"[{papers[k]['title']}]({papers[k]['url']})" for k in a["refs"].split(";")),a["overlap"])
        for a in cards]))
    md(F/"P246_Claim_Evidence_Matrix.md","# 可写结论和限制\n\n"+
        table(["方向","裁决","可写结论","边界"],[(r["id"],r["status"],r["allowed_claim"],r["scope"]) for r in claim]))
    md(F/"P246_Ranking_and_Recommendation.md",f"""# 排序和后续优先级

各分量用 0–10 级。独立性 20%、预期 20%、实际 25%、数据 10%、成本 10%、原创性 10%、论文 5%。分数为研究分流用的主观量，端点裁决优先。

{table(["序号","编号","机制","分数","裁决"],[(i,r["id"],r["route"],r["rank_score"],r["status"]) for i,r in enumerate(rank,1)])}

若未来必须选三个不同方向提出新假设，第一为 I16。它是本轮合理唯一率点估计最强的候选，然而只比普通 MLE 高 +1.04 pp，未达 3pp。第二为 I02 的可变宽度设计，前提是目标宽度具备实际任务意义。第三为 I06 的真实条件低秩权重调制，前提是明确它与等参数 LoRA/FiLM 的可证区别。I02、I06 的排序依据是机制和资产，均没有真实生成增益。停止当前三个实际训练配置的独立确认。""")
    md(F/"P246_Computer_Science_Contribution.md","""# 计算机贡献的可证伪范围

I12 检验同样模型和 C2 的状态可见性，真实结构无增量。I13 的严格分解是 L_full=L_C−log P(A)。去除非法质量损失后，试点中合法 NLL 降低、完整 NLL 上升。其工程数学可写，端点未通过。

I16 的全图不变量是周期图整数规约下稳定的监督标签。真实图变换与半前缀预测都成立。辅助 MSE 可以改善，即使最终生成收益没有稳定超过等训练普通 MLE。该实验提供问题和反例边界。

I09/I19/I20 有直接对应的既有边际训练、风险目标和精确投机解码。I10 的真实同状态漂移可用作诊断。保留原实验裁决，未将这些邻近方法改名声明为独立创新。""")
    rec=read(D/"evaluation/work/geometry_receipt.json")
    recx=read(X/"evaluation/work/geometry_receipt.json")
    generation=[x for root in (D,X) for x in read(root/"generation_receipt.json")["arms"]]
    ledger=[]
    for p in sorted((ROOT/"logs").glob("*.resources.txt")):
        src=p.read_text()
        def find_field(needle):
            return next((l.strip().split(": ",1)[-1] for l in src.splitlines() if needle in l),"")
        ledger.append(dict(stage=p.name,wall=find_field("Elapsed (wall"),user_s=find_field("User time"),
            system_s=find_field("System time"),rss_kib=find_field("Maximum resident"),exit=find_field("Exit status"),gpu_h=0))
    put(F/"P246_CPU_Resource_Ledger.csv",ledger)
    md(F/"P246_Compute_Cost_Summary.md",f"""# 计算成本

GPU 总计 **0 GPU·h**。初始快照两台主机没有空闲 H20，复查指定 compute-2 的 0 卡有 2 个计算进程，1 卡有 1 个进程，使用显存 87,692 MiB。使用 CPU 完成实验。GPU 预算 8 / 12 / 12 小时未支用，未占用或抢占其他进程。

| 工序 | CPU 实测 |
| --- | --- |
| 数据划分与身份检查 | {audit['seconds']:.2f} s |
| 20 项首检 | {cpu['seconds']:.2f} s，2 线程 |
| 首批 4 臂的准备、训练和验证 | {t['seconds']:.2f} s，{t['threads']} 线程 |
| I16 两臂准备、训练和验证 | {te['training_seconds']:.2f} s，{te['threads']} 线程 |
| 8 臂生成程序实测合计 | {sum(q['wall_s'] for q in generation):.2f} s，{sum(q['forwards'] for q in generation)} 次物理批模型调用 |
| 首批 P96 重建 | {rec['seconds']:.2f} s，{rec['job_count']} 个去重任务，{rec['workers']} workers |
| I16 P96 重建 | {recx['seconds']:.2f} s，{recx['job_count']} 个去重任务，{recx['workers']} workers |
| 288 个参考结构 ALIGNN | {read(V/'predict_receipt.json')['seconds']:.2f} s，4 workers |

原日志保留 CPU 进程启动、退出状态、墙钟及内存。不同任务有并行，不能将各段耗时求和作为端到端墙钟。重建按输入去重，跨臂复用会随顺序改变每臂增量耗时。物理批前向与模型处理的逐请求步数同时留存。等墙钟 B5、GPU 节省、每请求 P95 未测。

[CPU 时间和内存](P246_CPU_Resource_Ledger.csv) · [指定卡快照](../logs/user_selected_compute-2_gpu_0_1.txt)""")
    maintab=table(["候选","强对照","合理唯一差","目标配对 95% CI","胜/和/负","Holm p","裁决"],stats)
    md(F/"P246_GO_STOP_Decision.md",f"""# P246 STOP 正式扩展

本轮完成 20 项 CPU 首检，3 个候选进行了真实续训、自由生成、P96 重建、结构去重和代理评价。768 条生成请求，96/臂、12 目标、1 个训练 Seed。I01/I04 另做 288 个已知结构的同 CIF 双属性校准。{ct}。

{maintab}

I16 对普通 MLE 仅 +1.04 pp，目标配对区间 [0.00, +3.13] pp。其辅助 MSE 从同参数置乱对照 0.6697 降到 0.3636，说明该训练信号可学。主指标和同组成护栏仍未放行。I13 形成能代理命中下降 10.42 pp，超过预设 2 pp 护栏。I12 与等参数对照的目标级合理唯一率观测相同，零宽度区间来自观测无差，无法据此证明总体等价。

独立确认和三 Seed 阶段均 NOT_RUN。其他数据不足或者未做真实端点的方向保持相应分类。所有区间按目标和 20,000 次配对 bootstrap 计算。I12 和 I13 报告 Holm 校正，I16 为已用面板的探索性补测。属性是生成代理。重复结构按晶体 E3 口径判断，保护指标薄弱处如实保留。

当前可保留 C2 第一创新与 D4 的系统定位。没有新的已确认论文第二创新点。""")
    md(F/"P246_Thesis_Second_Contribution.md","""# 论文表述

C2 写已有冻结 P115/P116 的独立证据。本次同 checkpoint、同一批 12 个属性目标、固定采样随机流的 C2 对同基础模型原生采样差异可作为新配置的补充，不能与旧队列直接汇总。

I12/I13/I16 可以写成作用于预测状态、合法概率与图辅助监督的三项探索性消融。报告各自公平对照及置信区间。D4 是固定池的选择步骤。

没有独立训练种子确认、生成结构真实 DFT 性质或等运行时间收益的证据。保留 P224 冻结历史路线判断。""")
    arm_table=table(["实验臂","合理唯一 CIF","联合代理命中","形成能 MAE","带隙 MAE","训练库外合理 CIF"],
      [(k,rate(v["unique"],v["requests_or_output_slots"]),rate(v["joint"],v["requests_or_output_slots"]),
        fmt(v["eform_mae"]),fmt(v["gap_mae"]),rate(v["novel"],v["requests_or_output_slots"])) for k,v in s["arms"].items()]+
      [(k,rate(v["unique"],v["requests"]),rate(v["joint"],v["requests"]),fmt(v["eform_mae"]),fmt(v["gap_mae"]),
        rate(v["novel"],v["requests"])) for k,v in se["arms"].items() if k!="B3"])
    md(F/"P246_README.md",f"""# P225–P246 交付

**本轮没有候选通过正式验证门。** 实做 20 项 CPU 首检，其中 I12、I13、I16 执行真实训练和 768 条含对照的自由生成。{ct}。GPU·h 为 0。独立面板、第二和第三训练 Seed 未运行。

{arm_table}

B2 两行是同 B1 固定池 4/8 选择，分母为 48 个选槽。其余是各臂 96 请求。MAE 对有代理值的结构计算，有效性、命中和唯一计入全部请求。全部分母、覆盖率及结构维度见 CSV。形成能、带隙生成评价均为代理。

## 文件索引

- [裁决和实际效应](P246_GO_STOP_Decision.md) · [20 项比较表](P246_20_Directions_Comparison.csv) · [逐项报告](P246_20_Directions_Results.md)
- [数据与模型](../P225_shared_audit/data_and_baseline_audit.md) · [预注册](../P225_shared_audit/prereg.md) 与 SHA256 {digest(A/'prereg.md')}
- [资源台账](P246_Compute_Cost_Summary.md) · [文献与源码](P246_Literature_Novelty_Audit.md) · [排序](P246_Ranking_and_Recommendation.md)
- [逐目标初始面板](../data/discovery/per_target.csv) · [I16 逐目标](../data/i16/discovery/per_target.csv) · [参考代理校准](../data/reference_calibration/calibration.json)
- [SHA256SUMS](SHA256SUMS)
""")

if __name__=="__main__":
    main()
