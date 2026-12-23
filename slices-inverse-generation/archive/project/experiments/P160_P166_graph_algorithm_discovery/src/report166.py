"""Produce traceable P166 reports from the saved trials."""
from collections import Counter, defaultdict
from pathlib import Path
import re
from core166 import ROOT, DATA, MAN, PS, csv_rows, read, save, sha, table, sys
from report_content166 import DETAIL, LITERATURE

folders = {i: next(ROOT.glob(f"P{p}_*")) for i, p in
           zip(range(11, 21), (160, 161, 161, 161, 162, 162, 163, 163, 164, 164))}
files = {
    11:"Periodic_Graph_Isomorphism", 12:"Constraint_Backtracking", 13:"Completion_Counting",
    14:"Construction_Ordering", 15:"Graph_Grammar", 16:"Graph_Decomposition",
    17:"Pareto_Search", 18:"Graph_Repair", 19:"Incremental_Reconstruction", 20:"Prefix_DAG_Inference",
}
related = {
 11:["P160_N11_Isomorphism_Test.csv","Canonical_Parent_Exhaustive.csv","P160_N11_Pruning_Results.csv","Historical_E2_Comparisons.csv","Per_Group_Oracle.csv","N11_Target_Bootstrap.csv"],
 12:["N12_Exact_Search_Controls.csv"],13:["N13_Path_vs_Quotient_Counts.csv"],14:["N14_Construction_Ordering_Pilot.csv"],
 15:["N15_Heldout_Production_Coverage.csv","N15_Train_Only_Rule_Dictionaries.json"],16:["N16_Heldout_Separator_Audit.csv"],
 17:["N17_Equal_Pool_Comparisons.csv","N17_Per_Pool_Results.csv","N17_Target_Bootstrap.csv"],
 18:["N18_Radius1_Replay.csv","N18_Validator_Attempts.csv","N18_Reevaluated_Endpoints.csv","N18_E3_Fingerprint_Comparison.csv"],
 19:["N19_Incremental_Certificate_Microbenchmark.csv","N19_Frozen_P96_Service_Receipt_Times.csv"],
 20:["N20_Exact_Prefix_Replay.csv","N20_Frozen_KV_Branch_Parity.csv","N20_Shadow_Branch_Lifecycle.csv"],
}
logs = {11:["graph_canonical","arch_replay"],12:["finite_search","arch_replay"],13:["finite_search"],
        14:["ordering"],15:["periodic_grammar"],16:["graph_separators"],17:["pareto","statistics"],
        18:["repair_candidates","repair_candidates_v2","repair_candidates_v3","reconstruct_n18","reconstruct_n18_recovery","p0_n18","alignn_n18","match_n18"],
        19:["incremental"],20:["prefix_replay","kv_branch","kv_shadow"]}
analysis = {}
points = {}
upper = {}
baseline = {}
fields = {}

def md(path, body):
    with Path(path).open("x") as f:
        f.write(body.strip()+"\n")

def link(path, label=None):
    return f"[{label or Path(path).name}]({path})"

def overview(i):
    return f"N{i} {DETAIL[i]['title']}"

def format_table(header, rows):
    return "\n".join(["| "+" | ".join(map(str, header))+" |",
        "|"+"|".join("---" for _ in header)+"|"]+
        ["| "+" | ".join(str(x).replace("|","\\|") for x in row)+" |" for row in rows])

def checksum(directory):
    dest=directory/"SHA256SUMS"
    with dest.open("x") as f:
        for p in sorted(directory.rglob("*")):
            if p.is_file() and p!=dest and not p.is_relative_to(ROOT/"logs/cache"):
                f.write(f"{sha(p)}  {p.relative_to(directory)}\n")

def basics():
    a={z["cohort"]:z for z in read(DATA/"archive_summary.json")}
    t=csv_rows(folders[11]/"N11_Target_Bootstrap.csv")
    ref=[]
    for c,v in a.items():
        n=next(z for z in t if z["cohort"]==c)
        ref.append((c,f'{v["e2_duplicates"]}/{v["parsable"]}',f'{100*float(n["point"]):.2f}% [{100*float(n["ci_low"]):.2f}%, {100*float(n["ci_high"]):.2f}%]',
                    v["requests"],v["raw_duplicates"],v["literal_graph_duplicates"],v["different_serialization_e2_repeats"],
                    f'{100*v["tokens_optimistically_free_to_skip"]/v["postprompt_raw_tokens"]:.3f}%',
                    f'{100*v["tokens_after_graph_already_saturated"]/v["postprompt_raw_tokens"]:.3f}%',v["graph_compare_calls"]))
    analysis[11] = format_table(["历史队列","E2 重复/可解析","比率与目标分组 95% CI","全请求","完全相同 Token","显示规约去重","新增跨表示重复","全知 Token","图已完整之后","精确比较次数"],ref)+"""

- 主队列重复按全部请求为 595/2,496（23.84%），按可解析请求为 595/2,488（23.91%）。分母口径分别保留。测得 830 次精确 E2 判定，未知 0。主队列 E2 分类本身耗时 94.21 秒。P116、BPE、PEAR 各以自身候选池与模型为口径。
- 全知删尾的分母是有效记录的 post-prompt Token 步数，无法换算成 GPU·h。已知整图之后主队列 595 步、P116 仅 6 步，多数也没有安全机会。主队列的重复整图案例各只剩终止步可节省。
- 已知变换 144 组，新规范器可在工作上限内判定 102 组，102/102 规范元组一致，42 组标 UNKNOWN。其中 P10 独立判定还能认证 40 组，其余 2 组也报告 UNKNOWN。三个反例均通过。固定 12 边字母表上 1–5 边的 1,585 个标号边集合，分别得 7、36、115、255、406 个类，零误删类。
- 历史 K8 池的成功端点在 E2 分组内没有观察到多个已评 E3。P10/P120 的几何多解证据限制了结论，实际系统禁止用 E2 自动保留首个 CIF。
"""
    points[11]="主队列 E2 23.91%，P116 0.20%。完整图形成之后主队列只剩 0.195% Token。"
    upper[11]=("15.886% 主队列历史 post-prompt Token","全知删除重复端点的全部候选历史，非在线或端到端上界")
    baseline[11]=[("普通精确前缀","37,962 个 post-prompt Token 具备前缀共享（EOS 后 key 口径）","旧轨迹回放"),
                  ("静态 E2 终点去重","595 个主队列重复","已执行"),("规范增量有限图","零类误删，生产 NOT_RUN","已执行有限域")]
    fields[11]="普通字符串 362 次、固定图表示 380 次、E2 595 次。未使用图同构跳过模型结果。"

    n=read(DATA/"constraints_tiny.json")
    raw=csv_rows(folders[11]/"P160_N11_Pruning_Results.csv")
    hist=[]
    for c,v in a.items():
        rr=[x for x in raw if x["cohort"]==c]
        hist.append((c,len(rr),sum(bool(x["eos_impossible"]) for x in rr),
                     sum(bool(x["native_rank_dead"]) for x in rr),sum(bool(x["off_contract"]) for x in rr),
                     sum(x["geometry_status"]=="INVALID_STRUCTURE" for x in rr)))
    models=[(k,v["success"],v["calls"],v["prunes"],v["hits"]) for k,v in n["search"].items()]
    analysis[12]=format_table(["队列","请求","闭合下界证认不可达","原生 rank 新证据","C2 越约","原生图失败"],hist)+"\n\n"+format_table(
        ["有限图策略","成功/37","总访问","剪枝","缓存命中"],models)+"""

已证认不可达的前缀位于 EOS 缺失类。主队列 8/2,496（0.32%）已可由闭合预算路径解释，P116 为 46/3,072（1.50%）。不能将改进后的排序、强制输出或补采样假设折算为真实端点恢复。主队列另有 113 个参数化几何族和 19 个数值失败，拓扑回溯没有已认证修复目标。37 个有限问题的访问数减少 49.1%，额外 nogood 命中为零。历史没有保存公平预算回溯所需的分支 logits。
"""
    points[12]="37/37 有限例相同成功数，访问 440→224。主队列新增原生 rank 证据 0。"
    upper[12]=("8/2496 可识别 EOS 法","仅简单下界诊断。真实 rank 与回溯可获益上界未知")
    baseline[12]=[(m,f"{p}/37；{c} visits","有限例") for m,p,c,_,_ in models]
    fields[12]="概率/随机搜索、rank 改动、rank+缓存。闭合预算与后置原生失败分开比较。"

    analysis[13]=f"""564 个动作计数的对照中，记录到 {n['multiplicity_witness']} 个路径计数与商图类点计数不一致。代表例保留完整的 288 条合法路径却仅 1 个周期商图类，在同一例的一个动作下有 48 条路径、8 个固定表示图和同一个 E2 类。给每个动作均匀权重、按路径数权重和取终点去重，实际定义三个不同的测度。精确枚举有限图已执行。更大的图如要尝试近似计数，应先认证可满足编码和投影 E2，再用留出图测定估计偏差、方差和每步延迟。本轮未发现能达到实用成本的在线估计。"""
    points[13]="564 个动作计数中 156 个路径数与终点类数不一致。"
    upper[13]=("288 路径对应 1 E2","有限语域计数事实。真实在线上界未验证")
    baseline[13]=[("合法路径 DP","564 个状态动作计数","有限域"),("显式 E2 集合","156 个不同计数","有限域"),("ApproxMC/在线估计","未认证投影与成本","NOT_RUN")]
    fields[13]="同一终点跨动作重复。保留路径、固定坐标图、周期等价类三列。"

    n=read(DATA/"constraints_ordering.json")
    analysis[14]=format_table(["顺序","C2 replay","平均累计 log 合法集合","相对原顺序差","总 Token"],[(k,f"{z['valid']}/512",f"{z['mean_log_support']:.3f}",f"{z['mean_log_support_delta']:+.4f}",z["token_sum"]) for k,z in n["metrics"].items()])+"""
    
与原序相比，简单延后闭合是这六组的经验最低值，改善 0.27%。Train 学习排序先验仅降低 0.0263，MRV 式覆盖更差。未声称已找到全排列 Oracle 最优或生成质量改善。"""
    points[14]="512/512 回放，学习先验 log-support −0.0263，最佳简单顺序 −1.0356。"
    upper[14]=("本次枚举最优启发式 −0.27%","只是已测试排序代理，不是全局上界")
    baseline[14]=[(k,f"{z['mean_log_support_delta']:+.4f} vs 原序","固定图回放") for k,z in n["metrics"].items()]
    fields[14]="相同 Token 数；原序、随机、MRV、学习排序、低度先行与延后闭合。"

    n=read(DATA/"hierarchy_grammar.json")
    analysis[15]=format_table(["字典","覆盖/512","新事件","固定事件","BPE Token","事件节省","字段节省","字典字段"],[
      (k,v["coverage"],v["new"],v["fixed"],v["bpe"],f'{v["event_reduction"]:.2%}',f'{v["raw_word_reduction"]:.2%}',v["dictionary_scalar_fields"])
      for k,v in n["methods"].items()])+"""

字典来自 48,402 个周期三角规则实例。每类都使用 128 条规则。512/512 力求周期边多重集复原，确认 C2 逐 Token 回放。事件单位和 BPE Token 没有等效成本，不可用其比值直接估计模型吞吐。周期频率字典从总字段量 72,551 节约 1,071 字段，扣除仅按字段计的 896 字典字段后为 175（0.24%）。字典序列化/执行开销未计入。"""
    points[15]="512/512 可逆。周期频率 2.29% 事件压缩，通用频率 3.06%，门槛 10%。"
    upper[15]=("2.29% 观察到的最大周期事件缩减","当前两套周期字典比较，非任意文法上界")
    baseline[15]=[(k,f"{v['new']} vs 固定事件 31,197","同一 512 图") for k,v in n["methods"].items()]
    baseline[15]+=[("BPE","43,597 Token","不同单位，仅描述")]
    fields[15]="固定事件 vs 非周期频率、周期频率、周期 MDL。记录字典描述成本。"

    n=read(DATA/"hierarchy_separator.json")
    analysis[16]=f"""512 条图中 504 条连通。366 条连通且至少 6 个节点，严格小接口门通过 {n['pass_gate']} 条（1.64%），距离预设 50% 的通用覆盖较远。放宽门槛后有 61 条分解通过原图重组，不能算入严格门。min-fill 树宽上界的中位数 4。只验证图组合，没有神经推理或界面条件模型。"""
    points[16]="6/366 连通图通过严格分隔门，61 个较宽分解重组成功。"
    upper[16]=("6/366 小接口适用覆盖","这组接口大小/平衡/边预算的直接观察")
    baseline[16]=[("不分解","366 个域内图","Reference"),("至多双端口","6 个","CPU"),("放宽分割规则","61 次重组","CPU")]
    fields[16]="严格端口大小/平衡/边量筛与放宽诊断分离。"

    rows=csv_rows(folders[17]/"N17_Equal_Pool_Comparisons.csv")
    t={(z["cohort"],z["role"]):z for z in csv_rows(folders[17]/"N17_Target_Bootstrap.csv")}
    analysis[17]=format_table(["队列","方法","池数","有效","合格 E3","联合命中","全部不同 E3","距离","Δ合格 E3/池 95% CI"],
      [(z["cohort"],z["role"],z["pools"],z["valid"],z["good_e3"],z["joint"],z["e3"],f"{float(z['mean_distance']):.4f}",
        f"{float(t[z['cohort'],z['role']]['point']):+.4f} [{float(t[z['cohort'],z['role']]['ci_low']):+.4f}, {float(t[z['cohort'],z['role']]['ci_high']):+.4f}]") for z in rows])+"""

主队列保留 934 个有效端点时，实际 Pareto 比 D4 少 9 个合格 E3 和 34 次联合命中，同时组内距离更大。固定池的已知端点 Oracle 仅多 1（0.23%），独立 P116 多 10（0.99%），两个 P159-S 组为 0。历史 P157 的 32 目标配对里，等评价预算下晚期搜索 Oracle 相对 IID 为 −6.67%（95% CI −16.30% 至 +2.22%）。该历史试验与这里的固定池不是同数据，在线 Beam 对照未运行。"""
    points[17]="主队列 D4 439、Pareto 430、Oracle 440 个合格 E3。"
    upper[17]=("+1/439、+10/1012、0、0","逐队列固定 K8/R3，护栏强制不弱于 D4")
    baseline[17]=[(z["cohort"]+" "+z["role"],z["good_e3"],"同池同 R3") for z in rows]+[("在线 Beam","无同口径结果","NOT_RUN")]
    fields[17]="普通 P0 D2、D4、实际 Pareto 与不降护栏的 Oracle。"

    n=read(DATA/"search_repair.json")
    w=DATA/"repair_evaluation"/"evaluation"/"work"
    g=read(w/"geometry_receipt.json")
    endpoints=read(w/"endpoint_records.json")
    def predictions(arm):
        p=w/arm/"predictions.jsonl"
        if not p.is_file():
            return {}
        import json
        a=[json.loads(line) for line in p.read_text().splitlines()]
        return {z["structure_sha256"]:z for z in a}
    p0=predictions("p0")
    alignn=predictions("alignn")
    assert set(p0)==set(alignn)=={r["geometry"]["structure_sha256"] for r in endpoints if r["geometry"]["valid"]}
    matches={r["id"]:r for r in csv_rows(folders[18]/"N18_E3_Fingerprint_Comparison.csv")}
    rows=[]
    for row in endpoints:
        geo=row["geometry"]
        item=p0.get(geo["structure_sha256"],{})
        al=alignn.get(geo["structure_sha256"],{})
        label={}
        for k,v,target in (("p0",item.get("P0"),row["eform_target"]),("eform",al.get("eform"),row["eform_target"]),("gap",al.get("gap"),row["gap_target"])):
            label[k]=v
            label[k+"_mae"]=abs(v-target) if v is not None and target is not None else None
        m=matches[row["id"]]
        rows.append(dict(arm=row["arm"],original=row["original"],operation=row["operation"],status=geo["status"],
            valid=geo["valid"] and m["composition_match"]=="True", fingerprint=m["fingerprint"]=="True",
            new_to_pool=m["prior_pool_match"]=="False" and m["matcher_unknown"]=="False",
            cif=geo["cif"],cif_sha256=geo.get("cif_sha256"),structure_sha256=geo["structure_sha256"],
            p0_status=item.get("P0_error") or ("OK" if item else "UNAVAILABLE"),
            eform_status=al.get("eform_error") or ("OK" if al else "UNAVAILABLE"),
            gap_status=al.get("gap_error") or ("OK" if al else "UNAVAILABLE"),**label))
    repaired_table=folders[18]/"N18_Reevaluated_Endpoints.csv"
    if repaired_table.is_file():
        expected=[{k:"" if v is None else str(v) for k,v in row.items()} for row in rows]
        assert csv_rows(repaired_table)==expected
    else:
        table(repaired_table,rows)
    trials=csv_rows(folders[18]/"N18_Radius1_Replay.csv")
    view=[]
    for arm in n["passed"]:
        z=[r for r in rows if r["arm"]==arm]
        tr=[r for r in trials if r["arm"]==arm]
        valids=[r for r in z if r["valid"]]
        good=[r for r in valids if r["fingerprint"] and r["p0_mae"] is not None and r["eform_mae"] is not None and r["gap_mae"] is not None
              and r["p0_mae"]<=.35 and r["eform_mae"]<=.35 and r["gap_mae"]<=.5]
        view.append((arm,8,sum(int(r["tested"]) for r in tr),n["passed"][arm],len(valids),
                     sum(r["p0"] is not None and r["eform"] is not None and r["gap"] is not None for r in z),len(good),
                     sum(r["new_to_pool"] for r in good)))
    analysis[18]=format_table(["规则","原请求","候选 native 验证次数","修通 native+C2+E2","有效 CIF","三项代理齐全","通过三项代理窗","原池内新增合格 E3"],view)+f"""

- P115 主队列的本轮可编辑范围是 32/2,496（1.28%），8 条进入试点。所有队列的生成失败保留，非本试点的几何族、未完成句子和数值失败均未强行维修。三个 arm 的 21 个原生修通记录给出 {g['unique_jobs']} 个异步几何请求键。P96 回收收据状况为 {g['status_counts']}。
- 第一轮 16 worker 冷启动触发 P96 初始化 120 秒守卫。保留全部证据。以三条 CPU lane 补做尚无收据的同身份请求，复核并复用 {g.get('validated_prior_receipts',0)} 个初轮完整收据，补做 {g.get('additional_jobs',0)} 个键，保持正式 P96 单任务超时和所有输入。CPU 主机、脚本在计时账和日志。
- 性质条件为 P0 形成能绝对误差≤0.35 eV/atom、ALIGNN 形成能≤0.35 eV/atom、ALIGNN 带隙≤0.50 eV 的已有口径诊断。按原生组成和指纹验证，使用冻结双向结构匹配检测该编辑是否新增同池 E3。所有性质复算只用于编辑结果。正式门要求同 CPU/GPU 总成本的独立重抽和普通 Infilling，均为 NOT_RUN。
- 一跳编辑最小性仅对已找到的解成立。编辑半径、类型与组成固定。实际新结构差异、是否达到生成质量，以及等预算优势仍各有独立证据要求。
"""
    points[18]=f"三臂均修通 7/8 个原生图，合理 CIF 分别为 {'/'.join(str(v[4]) for v in view)}，原池新增合格 E3 为 {'/'.join(str(v[7]) for v in view)}。"
    upper[18]=("32/2496 历史适用失败","仅冻结队列的 native-invalid 失败域上限")
    baseline[18]=[(m,f"{checks} 次 native、{ok} 修通、{v} 有效 CIF、{h} 窗内", "小规模真实失败样本") for m,_,checks,ok,v,_,h,_ in view]+[("同预算重抽/普通 Infilling","没有同批成本对照","NOT_RUN")]
    fields[18]="随机、BFS、排序一跳编辑都复核完整 native/C2/E2，通过图门的结果重新重建和评价。"

    n=read(DATA/"systems_incremental.json")
    analysis[19]=f"""160 个真实图，1,702 次查询，分量与秩 1,702/1,702 一致，并与 NetworkX 分量和 P10 独立秩实现交叉验证首尾状态。在请求有相同查询需求时，全重算 {n['rebuild_seconds']:.4f} s，增量 {n['increment_seconds']:.4f} s，约 {n['rebuild_seconds']/n['increment_seconds']:.2f} 倍。只需终点时，强基线端点重算 {n['final_only_seconds']:.4f} s。测试 1 线程，删除保持按图重算。

P159-S 的 15 批历史冷重建（共 960 输入）中，953 个记录含 worker 时间，950 个收据带两个符号阶段计时。已测 worker 合计 {n['p96_measured_worker_s']:.2f} s，符号构造/求解仅 {n['p96_construct_and_solve_s']:.4f} s（{100*n['p96_measured_fraction']:.4f}%）。冷批端到端计时合计 {n['p159s_cold_wall']:.2f} s。在这些可计时检验项中不计额外干销地删除全部 1.90 s，整线墙钟也只对应 {100*n['optimistic_removing_all_measured_symtime_from_wall']:.3f}% 的上限量级。已经命中的 exact work reuse 为 0。无权把响应延迟差推广到服务利用率与最终吞吐。机器可见 180 个逻辑 CPU，标称 1.9 TiB 内存。历史共享 JuiceFS 只确认挂载类型，I/O 吞吐与队列分布未单测。增量与 P96 全量重建的等核拓扑加速生产试验为 NOT_RUN。"""
    points[19]="检查 4.42× 局部加速；可直接消除的历史冷整线时间量级至多 0.131%。"
    upper[19]=("1.9045 s / 1451.78 s = 0.131%","删除所有实测符号子阶段的乐观上界，范围限定为已计时项")
    baseline[19]=[("每查询重算","0.3549 s","固定同核真实图"),
                  ("增量分量和整数 rank","0.0803 s","固定同核真实图"),
                  ("只终点重算","0.0472 s","用于只需端点查询"),
                  ("普通 P96 worker/DAG","15 批冻结冷实测","实际历史基线")]
    fields[19]="分开比较频繁查询、只查终点及失效重算。保留独立 CPU 强基线和端到端计时分解。"

    n=read(DATA/"systems_prefix.json")
    analysis[20]=format_table(["队列","模型行","同池普通精确复用","post-prompt 行","post-prompt 可复用","新增 C2 DAG 模型行"],
       [(c,z["all_model_rows"],z["ordinary_prefix_hits"],z["postprompt_rows"],z["postprompt_reuse"],z["extra_transformer_hits_typed_vs_trie"]) for c,z in n.items()])+"""

10 组冻结模型 CPU 检验，每组两分支，独立重算与复制的 logits 逐位一致，最大误差 0。不同条件状态确实分离。另对 10 组真实前缀做 CPU 影子生命周期测试，取消一枝后公共根和另一枝状态不变，约束掩码回放一致，各枝 RNG 状态可独立恢复。复用表按模型计算触发位置的前缀身份计数，N11 的字符串式表按观察完当前 Token 的 prefix 算，二者 EOS 边界不一致。CPU 试验用了张量复制，未运行零拷贝 GPU 服务。真实调度器中的取消回收和并发隔离仍待验证。"""
    points[20]="10 组 bitwise CPU 等价，四队列相对普通前缀树新增复用模型行均为 0。"
    upper[20]=("0 新共享模型行","固定模型条件，已有完整前缀缓存的增量上界")
    baseline[20]=[("普通前缀树","主队列 85,522 模型行可复用","轨迹机会"),
                  ("C2 状态加键","新增 0","轨迹实测"),
                  ("B2/H20 端到端","未测试本候选","NOT_RUN")]
    fields[20]="模型 KV 共享与图状态/掩码共享分开计账，普通精确前缀树是强基线。"

ANSWERS=[
 "主队列 595/2,488 可解析请求（23.91%，目标聚类 95% CI 17.61%–30.46%）；P116 为 6/3,026（0.20%），BPE 14.17%，PEAR 14.27%。分母和条件差异见 N11。",
 "固定有限字母表上可证明规范构造路径完整。冻结 C2+LM 的真实前缀未认证可在线剪枝，晚期已知图只能节约极少 Token。",
 "会。相同 E2 可有不同剩余预算、合法标签域、合法后继与预测分布。禁止仅按同构合并在线预测。",
 "有。主队列检测到 8 个、P116 46 个闭合预算不可达轨迹，均落在 EOS 缺失类别。未认证额外的原生 rank 死状态。",
 "有限图中同一成功数、访问 440→224。真实加速和最终失败率尚无等预算配对证据。",
 "小图可精确计数。564 项中 156 项路径数与 E2 终点数不同，大图下实时可算性及分布修正成本未核实。",
 "512 条同图回放表明顺序改变合法集合大小。最佳简单策略只降 0.27%，学习先验降 0.0263 累计 log 单位，真实搜索成本未证实下降。",
 "成功抽取可逆周期绕行 Motif，不过最佳周期规则事件节省 2.29%，通用频率 3.06%，未达 10% 预设。",
 "严格小接口在 366 个域内连通图仅 6 个通过，当前设计不适合做通用生成路径。",
 "没有相对 D4 的固定池优势。主队列实际 430 对 439，Oracle 440。在线普通 Beam 对照未运行。",
 "图有效性恢复有实证。重新重建及属性结果见 N18，同时间重抽缺失，不能判断编辑是否比重抽经济。",
 "在相同重复查询下 4.42×，只查终点更快的是强基线。历史冷整线实测可省段的乐观量级 0.131%。",
 "整数图元数据和完全相同任务输入的产物可以安全复用。删边、初值改变和图等价导致的 3D 不确定性仍需重流水或保持原有验证。",
 "普通 prefix trie 已涵盖这批可共享的模型状态，C2 加键新共享 0 行。相对 B2 的 GPU 性能未测。",
 "N11 的规范路径、N15 带规约的产生式、N19 的整数增量查询有明确可验证的机制。其基本原理各有先例，SLICES 适配的实际独立增量尚未过门。",
 "固定同资源微基准中 N19 的局部收益最大，整线量级太小。生成端同预算没有候选确认改善合格唯一结构产出。",
 "N12 与 C2 接口最直接；N18 可在后端处理已有失败。两个方向仍缺允许放行的生产增量。",
 "没有。P165 无候选通过全部五门，正式三 Seed 确认为 NOT_RUN。",
 "应结束本批既定十方向的算法搜索，归档局部机制。若将来有新的可测系统瓶颈或新的融合定义，单列新假设和新门槛。",
]

def reports():
    basics()
    ranking=[18,12,11,19,15,17,20,16,14,13]
    top=[]
    decisions=Counter()
    a0=[]
    for i in range(11,21):
        d=DETAIL[i]
        decisions[d["state"]]+=1
        f=folders[i]
        rel=f.relative_to(ROOT)
        scoped=f/f"N{i}"
        scoped.mkdir(exist_ok=True)
        raw=[f"{rel}/{p}" for p in related[i]]
        known=d["sources"]+raw
        assert all((ROOT/p).is_file() for p in known)
        c=f"# {overview(i)}\n\n"
        old=[link(s) for s in d["old"]]
        raw_links="、".join(link(p) for p in raw)
        literature="\n\n".join(f"- {m}。{v} [{m}]({l})。[源码或核查入口]({a})。" for m,l,v,a in LITERATURE[i])
        basic_text={
            "Historical_Audit.md":d["history"]+"\n\n"+"、".join(link((ROOT/p).resolve()) for p in d["old"]),
            "Literature_Review.md":"访问时间 2026-12-03。这里记录最接近的机制及代码查证边界。\n\n"+literature,
            "Problem_Formulation.md":d["problem"], "Mathematical_Model.md":d["math"],
            "Algorithm_Design.md":d["design"],"Correctness_Proof.md":d["proof"],
            "Experiment_Protocol.md":d["protocol"]+"\n\n[锁定的预注册](/"+str(MAN/"prereg.md").lstrip("/")+")",
            "CPU_Pilot_Results.md":analysis[i]+"\n\n"+"、".join(link(ROOT/p) for p in raw),
            "Oracle_Upper_Bound.md":upper[i][0]+"。"+upper[i][1]+"。",
            "Runtime_Analysis.md":"真实运行资源与退出状态见下列 GNU time 收据。未执行的端到端生产对照为 NOT_RUN。\n\n"+
                "、".join(link(ROOT/"logs"/(x+".resources.txt")) for x in logs[i] if (ROOT/"logs"/(x+".resources.txt")).is_file()),
            "Ablation_Results.md":fields[i]+"\n\n[逐组结果](Strong_Baseline_Comparison.csv)",
            "GO_STOP_Decision.md":f"**{d['state']}**\n\n"+d["why"]+"\n\n[五道门登记]("+str(next(ROOT.glob("P165_*"))/"P165_Gate_Matrix.csv")+")",
        }
        for name,s in basic_text.items():
            md(scoped/name,c+s)
        table(scoped/"Data_Manifest.csv",[dict(path=str(ROOT/p),sha256=sha(ROOT/p),role="new_evidence") for p in known]+
              [dict(path=str(MAN/"Frozen_Input_Identity.csv"),sha256=sha(MAN/"Frozen_Input_Identity.csv"),role="shared_frozen_sources")])
        table(scoped/"Strong_Baseline_Comparison.csv",[dict(control=k,outcome=v,scope=s) for k,v,s in baseline[i]])
        table(scoped/"GPU_Training_Results.csv",[dict(direction=f"N{i}",status="NOT_RUN",gpu_h=0,reason="P165 release gates not all passed")])
        checksum(scoped)

        labels=["适用问题与历史边界","数学模型","算法与正确性","协议","CPU 与历史结果","裁决"]
        texts=[d["problem"]+"\n\n"+d["history"]+" "+"、".join(old),d["math"],d["design"]+"\n\n"+d["proof"],d["protocol"],analysis[i]+"\n\n"+raw_links,d["state"]+"。"+d["why"]]
        md(ROOT/f"P166_{files[i]}_Analysis.md",c+"\n\n".join(f"## {k}\n\n{v}" for k,v in zip(labels,texts)))
        top.append(dict(direction=f"N{i}",name=d["title"],status=d["state"],most_direct_result=points[i],
                        p165="NOT_RUN",gpu_h=0,evidence=f"P166_{files[i]}_Analysis.md",primary_control=baseline[i][0][0]))
        a0.append((f"N{i}",d["title"],d["state"],points[i],link(f"P166_{files[i]}_Analysis.md","证据")))
    all_table=format_table(["方向","候选","状态","已核查证据","报告"],a0)
    md(ROOT/"P166_All_10_Directions_Results.md",
       "# P160–P166 十方向结果\n\n本批正式 GPU 确认 0 项，使用 0 GPU·h。"
       "本轮分别保留真实档案、有限控制、CPU 重跑和可确认的权益范围。\n\n"+all_table+
       "\n\n## 19 个研究问题\n\n"+"\n".join(f"{i+1}. {x}" for i,x in enumerate(ANSWERS))+
       "\n\n[冻结输入](manifests/Frozen_Input_Identity.csv)｜[原任务](manifests/user_protocol.md)｜[结果索引](P166_Algorithm_Comparison.csv)")
    table(ROOT/"P166_Algorithm_Comparison.csv",top)
    md(ROOT/"P166_Historical_Overlap_Audit.md",
       "# 历史与重叠核查\n\n登记 146 个实际历史目录，133 个有可识别的裁决，121 个含可用归档。"
       "直接依赖 25 项与冻结哈希匹配。其他目录做登记和文档查重，未逐个重算所有旧数据 SHA。"
       "未解封旧 Final。P115 的 C2 源数据在 P113，另有来源勘误。\n\n"+
       "\n\n".join(f"## {overview(i)}\n\n{d['history']} {'、'.join(link(p) for p in d['old'])}" for i,d in DETAIL.items())+
       "\n\n[P0–P159 索引](manifests/P0_P159_Historical_Index.csv)｜[历史核验回执](manifests/history_receipt.json)｜[主队列身份](manifests/source_scope_clarification.md)")
    md(ROOT/"P166_Literature_Novelty_Audit.md",
       "# 原始文献与机制边界\n\n访问日期 2026-12-03。论文的基准结果不迁移为 MatterGPT 结论。"
       "下列链接区分已检查的公共项目和未认证作者实现的证据入口。\n\n"+
       "\n\n".join(f"## {overview(i)}\n\n"+"\n\n".join(f"- {a}。{c} [原文]({b})。[实现或审计入口]({d})。" for a,b,c,d in LITERATURE[i]) for i in DETAIL))
    table(ROOT/"P166_Oracle_Upper_Bounds.csv",
          [dict(direction=f"N{i}",result=upper[i][0],interpretation=upper[i][1]) for i in range(11,21)])
    md(ROOT/"P166_Claim_Evidence_Matrix.md","# 可写结论与边界\n\n"+
       format_table(["方向","可写事实","还需补证","状态"],[(f"N{i}",points[i],DETAIL[i]["why"],DETAIL[i]["state"]) for i in DETAIL])+
       "\n\n训练方法、材料代理提升和端到端吞吐是不同终点。P159-S 的 BPE/PEAR 数字是历史队列诊断的来源。C2、D4、P96 的旧结论继续使用各自原来的实验范围。")
    md(ROOT/"P166_Final_Innovation_Ranking.md",
       "# 研究优先级与创新准入\n\n没有通过基础门的候选。按剩余可判别问题给出诊断价值次序，正式六维加权综合分不适用。\n\n"+
       format_table(["顺序","方向","判断依据"],[(k,overview(i),DETAIL[i]["why"]) for k,i in enumerate(ranking,1)])+
       "\n\nN18 与 N12 排在前面是因为有实际失败域和可重复的局部信号。若日后能为少量失败锁定独立的等端到端成本对照，才重开对应工单。")
    md(ROOT/"P166_GO_STOP_Decision.md",
       "# P166 最终裁决\n\n**STOP 本批第二创新点确认。** "
       "七项的具体测试分支为 STOP，N12 与 N18 为 INCONCLUSIVE，N11 的生产剪枝为 IMPLEMENTATION_BLOCKED。"
       "C2 继续作为已冻结创新点，D4 维持冻结的系统与评价角色。没有候选通过独立机制和同预算实际收益两道门。\n\n"+
       all_table+"\n\n[五道门](P165_candidate_gpu_confirmation/P165_Gate_Matrix.csv)｜[可写与待证](P166_Claim_Evidence_Matrix.md)")
    md(ROOT/"P166_Optional_Formal_Confirmation_Protocol.md",
       "# 后续有条件确认协议\n\n**NOT_RUN。** 仅在某候选找到真实、可证、可测且超过强对照的增量后重启。"
       "使用未参与本批分析且未解封的全新目标，分别记录失败分母、条件、checkpoint、配对采样种子、C2 与 D4 原配置、P96 资源、代理身份。"
       "主要终点只选合格唯一 CIF/min 或同预算合格唯一结构数一种。辅助评价保留有效率、E3、双属性、距离、尾延迟、内存和完整成本。"
       "训练方法需三独立 Seed 及每 Seed 每臂每解码不少于 300 条，Pilot 最少 96 条。"
       "在新结果之前锁定 CI、实际意义门和最大规模。系统方向用相同卡、CPU 核数、workers、队列负荷和同输入配对。\n\n"
       "潜在可判别议题为 N18 的本地修复 vs 同 CPU+GPU 总成本独立重抽/Infilling，以及 N12 的附加传播 vs 原生 C2+强闭合上下界+普通回溯。"
       "只有拟议的效应比实际最低门槛更大且全保真复核通过，才可申请六 GPU·h 的正式 Pilot。当前获准启动的候选为 0 项。")
    gnext=next(ROOT.glob("P165_*"))
    table(gnext/"P165_Gate_Matrix.csv",
          [dict(direction=f"N{i}",**{f"gate{k}":value for k,value in enumerate(d["gate"])},
                outcome="NOT_RUN",why=d["why"]) for i,d in DETAIL.items()])
    md(gnext/"P165_GPU_Confirmation.md","# P165 GPU 确认\n\n**NOT_RUN。** 没有方向通过五道放行条件。GPU 分阶段上限保留，实用为 0 GPU·h。"
       "未启动模型训练、GPU 生成或 GPU 性能验收。")
    gfinal=next(ROOT.glob("P166_final*"))
    md(gfinal/"P166_Research_Questions.md","# 十九项研究问题回答\n\n"+"\n".join(f"{i+1}. {x}" for i,x in enumerate(ANSWERS)))
    md(gfinal/"README.md","# P166 材料索引\n\n[完整结果](../P166_All_10_Directions_Results.md)｜[最终裁决](../P166_GO_STOP_Decision.md)｜[证据声明矩阵](../P166_Claim_Evidence_Matrix.md)")
    for name,body in {
        "P160_N11_Periodic_Canonicalization.md":DETAIL[11]["math"]+"\n\n"+DETAIL[11]["design"]+"\n\n"+analysis[11],
        "P160_N11_Canonical_Augmentation_Proof.md":DETAIL[11]["proof"]+"\n\n[逐边穷举](Canonical_Parent_Exhaustive.csv)",
        "P160_N11_Historical_Upper_Bound.md":analysis[11],
        "P160_N11_GO_STOP_Decision.md":"**IMPLEMENTATION_BLOCKED**\n\n"+DETAIL[11]["why"],
    }.items():
        md(folders[11]/name,"# N11 周期图规范化与增量前缀\n\n"+body)

    metric=[]
    for f in sorted((ROOT/"logs").glob("*.resources.txt")):
        timing={}
        for l in f.read_text().splitlines():
            for key,field in [("User time (seconds):","user_s"),("System time (seconds):","system_s"),
               ("Elapsed (wall clock) time (h:mm:ss or m:ss):","wall"),("Maximum resident set size (kbytes):","peak_rss_kib"),("Exit status:","exit")]:
                if key in l:
                    timing[field]=l.split(key,1)[1].strip()
        metric.append(dict(stage=f.name.removesuffix(".resources.txt"),host="compute-1",gpu_h=0,**timing))
    table(ROOT/"P166_CPU_Compute_Ledger.csv",metric)
    cost=sum(float(row.get(k,0)) for k in ("user_s","system_s") for row in metric)
    md(ROOT/"P166_Compute_Cost_Summary.md",
       "# 资源账本\n\n**本轮 GPU 实计 0 GPU·h，上限 16 GPU·h。大规模训练、DFT、GPU 性能对照均未启动。**"
       f"本机 GNU time 的 CPU 用户态与系统态累加 {cost:.2f} 秒。可并行阶段的记录不得叠加作为总墙钟。"
       "CPU 的 P96、ALIGNN 与 P0 仅在 N18 的实际编辑端点调用。N20 的模型前向只在冻结 CPU FP32 支路中利用。"
       "资源文件保留初轮故障、超时、回收。资源账不纳入历史 GPU 作业。\n\n"+
       format_table(["阶段","墙钟","用户态秒","系统态秒","峰值 RSS KiB","退出"],[(z["stage"],z.get("wall",""),
        z.get("user_s",""),z.get("system_s",""),z.get("peak_rss_kib",""),z.get("exit","")) for z in metric])+
       "\n\n[机器可读账本](P166_CPU_Compute_Ledger.csv)")
    md(ROOT/"README.md","# P160–P166 周期图算法和系统探索\n\n"
       "**STOP 第二创新点确认。** 十个方向合计七项停止，两个结论不明，一个实现受阻。"
       "0 GPU·h。C2 等冻结结果未被本实验重判。\n\n"
       "[逐项结论及十九问](P166_All_10_Directions_Results.md)｜[裁决](P166_GO_STOP_Decision.md)｜[资源账](P166_Compute_Cost_Summary.md)｜"
       "[结果清单](SHA256SUMS)")

def verify():
    frozen=csv_rows(MAN/"Frozen_Input_Identity.csv")
    rows=[]
    for item in frozen:
        digest=sha(item["path"])
        assert digest==item["sha256"],item["path"]
        rows.append(item|dict(after_sha256=digest,after_status="MATCH"))
    table(MAN/"Frozen_Input_Postcheck.csv",rows)
    for p in MAN.glob("*.sha256"):
        for l in p.read_text().splitlines():
            if l.strip():
                v,name=l.split(maxsplit=1)
                filename=Path(name.strip())
                choices=(filename,ROOT/filename,MAN/filename)
                picked=next(a for a in choices if a.is_file())
                assert v==sha(picked)

if __name__=="__main__":
    op=sys.argv[1]
    if op=="reports":
        reports()
    elif op=="verify":
        verify()
    elif op=="seal":
        checksum(ROOT)
    else:
        raise ValueError(op)
