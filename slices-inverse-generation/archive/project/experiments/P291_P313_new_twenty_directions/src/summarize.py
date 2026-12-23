"""Aggregate completed pilots with target/workload paired uncertainty."""
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import mean,median,quantiles
import csv,json,math,os,re

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT.parent/"P268_P290_constrained_generation_second_contribution"
A=ROOT/"P291_baseline_audit"
L=ROOT/"P292_literature_audit"
F=ROOT/"P313_final_report"
H=F/"independent"
I=ROOT/"P290_I07_GPU_followup"
P={j:ROOT/f"P{292+j}_J{j:02}" for j in range(1,21)}
prior=OLD/"P290_final_report"
refperf=next(ROOT.parent.glob("P108_*/reports/P108_B2_performance_baseline.md"))

def read(path,sep=","):
    with path.open() as s:return list(csv.DictReader(s,delimiter=sep))
def jread(path):
    return json.loads(path.read_text())
def write(path,data):
    with path.open("w",newline="") as s:
        w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for row in data for k in row)))
        w.writeheader()
        w.writerows(data)
def put(path,text):
    path.write_text(text.strip()+"\n")
def link(path,label=None,start=F):
    return f"[{label or path.name}]({os.path.relpath(path,start)})"
def md(rows,fields):
    cell=lambda s:str(s).replace("|","∣").replace("\n"," ")
    cols=[v for _,v in fields]
    return "\n".join(["| "+" | ".join(cols)+" |","| "+" | ".join("---" for _ in cols)+" |"]+
        ["| "+" | ".join(cell(r.get(k,"")) for k,_ in fields)+" |" for r in rows])
def rr(id,name="pilot.csv"):
    return read(P[id]/name)
def sub(rows,field,value):
    return [r for r in rows if r[field]==value]
def num(rows,v):
    return [float(r[v]) for r in rows if r.get(v,"")!=""]
def tally(rows,t):
    return sum(str(r[t])=="True" for r in rows)
def med(rows,v):
    return median(num(rows,v))
def avg(rows,v):
    return mean(num(rows,v))
def pct(x):
    return f"{100*x:.2f}%"
def ci(xs,rng=291313):
    a=Random(rng)
    q=quantiles(sorted(mean(a.choices(xs,k=len(xs))) for i in range(20000)),n=1000,method="inclusive")
    return mean(xs),q[24],q[974]

effects=[]
def paired(identifier,source,data,field,ref,objective,col,group,relative=False):
    buckets=defaultdict(lambda:defaultdict(list))
    for r in data:
        buckets[tuple(r[x] for x in group)][r[field]].append(float(r[col]))
    diffs=[]
    for g,m in buckets.items():
        if ref in m and objective in m:
            a,b=median(m[ref]),median(m[objective])
            diffs.append((a-b)/a if relative else a-b)
    assert diffs, (identifier,ref,objective)
    e,lo,hi=ci(diffs)
    effects.append(dict(id=identifier,scope=source,contrast=f"{ref} - {objective}",metric=col,
                        scale="fraction reduction" if relative else "raw",effect=e,lo95=lo,hi95=hi,n_blocks=len(diffs),
                        ci_unit="+".join(group),method="paired group median; percentile 20000",adjustment="exploratory"))
    return e,lo,hi

def note_ci(x,percent=True):
    f=lambda y:f"{100*y:.2f}%" if percent else f"{y:.4f}"
    return f"{f(x[0])} [{f(x[1])}, {f(x[2])}]"

cg=read(A/"P291_gpu_profile.csv")
phase=read(H/"backbone_gpu.csv")
j6gpu=rr(6,"gpu.csv")
j6c=read(H/"J06_optimized_gpu.csv")
jg2=rr(2,"gpu.csv") if (P[2]/"gpu.csv").is_file() else []
jt6=rr(6,"triton_baseline.csv") if (P[6]/"triton_baseline.csv").is_file() else []
i07=read(I/"measurements.csv")
i07guard=read(I/"numerical_guards.csv")
ids_lock=jread(H/"input_receipt.json")
jrestore=rr(12,"live_restore_cpu.csv")
simd=[]
for i,p in enumerate(sorted(H.glob("simd_*.csv"))):
    simd += [dict(r,target=ids_lock["target_order"][i]) for r in read(p)]
assert len(simd)==12*39
i07s={a:med(sub(i07,"method",a),"gpu_us") for a in ("dense","gather","fused")}
gpu_meds={a:med(sub(cg,"mode",a),"gpu_us") for a in ("dense_head","kv_decode_total","mask_softmax_argmax")}
phase_us=med(phase,"gpu_us")
sm={a:med(sub(j6c,"arm",a),"gpu_us") for a in ("cached_decode_full","native_multinomial","dense_id_cdf","cuda_legal_cdf")}
ceil7=gpu_meds["dense_head"]/gpu_meds["kv_decode_total"]
ceil6=sm["native_multinomial"]/(sm["cached_decode_full"]+sm["native_multinomial"])
j6_nat=paired("J06","P259 target-block frozen replay",j6c,"arm","native_multinomial","cuda_legal_cdf","gpu_us",("batch","offset"),True)
j6_same=paired("J06","P259 same CDF order and uniforms",j6c,"arm","dense_id_cdf","cuda_legal_cdf","gpu_us",("batch","offset"), True)
j6_soft=paired("J06","discovery plus two cohorts, sorted stable semantic contract",j6gpu,"method","dense_steps","fused","gpu_us",("cohort","batch","input_dtype","k","p"),True)
i07a=paired("I07 historical","3 real archived worksets",i07,"method","gather","fused","gpu_us",("cohort","batch","width"),True)
i07b=paired("I07 historical","3 real archived worksets",i07,"method","dense","fused","gpu_us",("cohort","batch","width"),True)
j14=paired("J14","P259 independent archive, optimized C++ baseline",simd,"arm","scalar","simd","ns_per_mask",("target",),True)
j15=paired("J15","P259 independent archive",simd,"arm","scalar","phase_specialized","ns_per_mask",("target",),True)
j17=paired("J17","simulated FIFO service, three workloads",rr(17),"method","fifo","steal","seconds",("cohort",),True)
j18=paired("J18","H20 single periodic pair, 3 cohorts",rr(18,"gpu.csv"),"method","fast_27","certified","gpu_us",("cohort","batch"),True)
j19rows=[]
for r in rr(19):
    for m,k in (("fp64","full_ns"),("cert","cert_with_fallback_ns"),("fixed","fixed_refine_ns")):
        j19rows.append(dict(r,method=m,ns=r[k]))
j19=paired("J19","P96 true graph blocks, CPU",j19rows,"method","fp64","cert","ns",("cohort","target"),True)
j12=paired("J12","CPU real SlotKV snapshots",jrestore,"method","full_kv","interval_kv","restore_ns",("target",),True)
j12bos=paired("J12","CPU real SlotKV snapshots",jrestore,"method","from_bos","interval_kv","restore_ns",("target",),True)
j20=paired("J20","fixed service sensitivity simulation",rr(20),"cap","0","8","seconds",("cohort",),True)
if jt6: trit=paired("J06","direct strong same CDF CUDA/Triton",jt6,"method","triton","cuda","gpu_us",("cohort","batch"),True)
else: trit=None
write(F/"P313_Paired_Effects.csv",effects)
hist = read(prior/"P290_20_Directions_Comparison.csv")
backlog=[r for r in hist if r["decision"]=="BUDGET_LIMITED"]
assert len(backlog)==6
ledger_files=sorted((ROOT/"logs").glob("*gpu_ledger.txt"))
ledger={p.stem:dict(line.split("=",1) for line in p.read_text().splitlines()) for p in ledger_files}
held_i=float(ledger["i07_gpu_ledger"]["gpu_h_upper"])
held_j=sum(float(v["gpu_h_upper"]) for k,v in ledger.items() if k!="i07_gpu_ledger")
max_abs=max(num(i07guard,"max_abs"))
last_ref="GPU 2 通过独占预检，之后在该卡运行已完成的 GPU 任务。"
trit_text=("同序 Triton 对照在两次 SSH 握手失败之后完成。" if jt6 else "Triton 对照的两次额外 SSH 连接在建立会话前关闭，已保留源码及失败日志。")
backfill=f"""# P290 待测工作与独立回补

P290 的 20 项原登记经过原 SHA 清单校验。既有裁决保留。原六个等待 GPU 的方向单列，历史 I07 回补属于 P290，不计入本轮 20 项。

| 原任务 | 本轮状态与证据 |
| --- | --- |
| I07 合法 Token 稀疏输出头 | 历史 GPU 微基准已补测。最大 logit 偏差 {max_abs:.3g}，同外给分位选择和 TOP1 无变化。Dense→Gather→融合中位 {i07s['dense']:.2f}→{i07s['gather']:.2f}→{i07s['fused']:.2f} μs。 |
| I08 GPU 周期图状态转移 | 原 ABI 编译和 CPU 证据保留，原端到端 GPU 对照仍 BUDGET_LIMITED。 |
| I09 mask 分层压缩 | 未重跑原项目，仍 BUDGET_LIMITED。 |
| I10 前向异步重叠 | 未重跑原项目，仍 BUDGET_LIMITED。 |
| I11 CPU/GPU 自适应调用 | 未重跑原项目，仍 BUDGET_LIMITED。 |
| I12 连续批状态调度 | 未重跑原项目，仍 BUDGET_LIMITED。 |

I07 相对普通合法行 gather 的分组配对耗时降幅 {note_ci(i07a)}。输出头在冻结 cached decode 中仅占约 {pct(ceil7)}（跨微基准保守量级，完整 E2E 另需实测）。I07 达成算子效率证据，原样不升级为第二创新点。使用 GPU 2 UUID GPU-REDACTED，独立保守记账 {held_i:.6f} GPU·h。

{link(prior/'P290_20_Directions_Comparison.csv',start=A)} · {link(I/'measurements.csv',start=A)} · {link(I/'numerical_guards.csv',start=A)} · {link(ROOT/'logs/i07_gpu_ledger.txt',start=A)}。
"""
put(A/"P291_Historical_Backlog.md",backfill)
put(F/"P313_P290_Backlog_Status.md",backfill.replace("](../P290_I07","](../P290_I07"))
put(A/"P291_GPU_Availability.md",f"""
# GPU 资源

{last_ref} compute-1 初查与尾查 8 张均有进程。compute-2 GPU 2 两次预检 10 MiB、0%、无计算进程。完成 I07、主体核与冻结模型 profile、确认组及后续强对照。其它用户进程未触碰。每段 2 秒采一次设备进程，退出后再查，持卡时间以启动至退出的保守墙钟上界。I07 {held_i:.6f} GPU·h，本轮 {held_j:.6f} GPU·h。{trit_text}

[主机一最后检查](../logs/compute-1_final_snapshot.txt) · [I07 主机二预检](../logs/i07_gpu_preflight.txt) · [本轮预检](../logs/new_gpu_preflight.txt) · [确认 GPU 进程](../logs/confirm_gpu_exclusive_sample.txt) · [GPU 退出](../logs/confirm_gpu_postflight.txt)。
""")
cpu_old=jread(OLD/"P268_baseline_audit/P268_profile_receipt.json")
c_old=read(OLD/"P268_baseline_audit/P268_Generation_Cost_Baseline.csv")
kbytes=max(int(r["kv_slab_bytes"]) for r in cg)
peak=jread(ROOT/"logs/new_gpu_receipt.json")["max_allocated"]
stats=[
 dict(stage="Transformer decode",value=phase_us,unit="us/batch",scope="P259 same native SlotKV with LM head replaced by identity for this isolated timing",share="not additive across archived cohorts"),
 dict(stage="KV Decode including original head",value=gpu_meds["kv_decode_total"],unit="us/batch",scope="P195 warmed forced prefix single step; B1/8/32",share="measured scope"),
 dict(stage="Dense LM Head",value=gpu_meds["dense_head"],unit="us/batch",scope="GPU same hidden size 96→183",share=pct(ceil7)+" of matched decode estimate"),
 dict(stage="CPU C2",value=med(cg,"cpu_C2_us_batch"),unit="us/batch",scope="warmed C2 with same prefix support cache; excludes host-to-GPU",share="unseparated in end-to-end"),
 dict(stage="C2 Cold-ish exact mask all valid rows",value=cpu_old["component_ns"]["mask_ns"]/1e6,unit="ms total",scope="P268 CPU 2260 row states",share="archive only"),
 dict(stage="Native Sampling",value=sm["native_multinomial"],unit="us/batch",scope="P259 native multinomial + mask/softmax; separate GPU timer",share=pct(ceil6)+" of decode+sample envelope"),
 dict(stage="KV slab peak",value=kbytes/2**20,unit="MiB",scope="P195 batch32 two branches 1 block each, horizon 416 FP32",share="under 0.1% of one H20"),
 dict(stage="Peak table torch allocated",value=peak/2**20,unit="MiB",scope="same experiment phase, reserved/driver memory not equated",share="measured"),
 dict(stage="P96",value=round(sum(num(c_old,"p96_b1_incremental_s")),3),unit="s",scope="sum of incremental three archived B1 96-request stages",share="only historical separated stage"),
 dict(stage="ALIGNN",value=round(sum(num(c_old,"alignn_campaign_s")),3),unit="s",scope="measured historical campaign total of all arms, B1 stand-alone unavailable",share="unseparated for B1"),
 dict(stage="D4",value=cpu_old["d4_ns"]/1e6,unit="ms",scope="12 groups of 4 selections on already evaluated pools, P268 CPU",share="not complete workflow"),
]
write(A/"P291_Baseline_Results.csv",stats)
profile_text=f"""# P291 系统 Profile

P195 冻结模型 318,720 参数、183 词表、窗口 415。两支并行，各有一层 96 隐维和四个头。真实 GPU 上按 P107 SlotKV 重放，和全前缀原模型读出最大差 {max(num(cg,'max_error')):.3g}。已在 3 组归档 CPU/GPU 工作负载上计时，合格有效 CIF 全链新采样未开展。

历史 P107 B2 较静态 B0 的生成中位由 25.705 s 变 20.739 s，合理唯一 CIF/min 89.846→93.316。旧模型的 KV 分配 520 MiB，当前 P195 在 B=32 时只有 {kbytes/2**20:.2f} MiB，不能把两者合并。无同一次真实任务的逐段内核重叠分解，阶段数值不强制合计为 100%。

{md([{**r,"value":round(r["value"],6)} for r in stats],[("stage","阶段"),("value","实测"),("unit","单位"),("scope","口径"),("share","占比/空项")])}

{link(refperf,start=A)} · {link(A/'P291_gpu_profile.csv',start=A)} · {link(H/'backbone_gpu.csv',start=A)} · {link(OLD/'P268_baseline_audit/P268_Generation_Cost_Baseline.csv',start=A)}。
"""
put(A/"P291_System_Profile.md",profile_text)
put(F/"P313_System_Profile.md",profile_text.replace("](P291_gpu_profile.csv)","](../P291_baseline_audit/P291_gpu_profile.csv)").replace("](../P313_final_report/independent/","](independent/"))
put(A/"P291_GO_STOP_Decision.md","""# P291 决策

GO，继续本批 20 项。P290 历史 I07 实机微基准成功并归入独立预算。其它五项保留原待实测状态。当前 P195 的 KV 容量与短窗不构成已观察的显存瓶颈，KV 方向限于预定先导。真实固定前缀性能与完整 CIF 系统收益分别记录。
""")

# Literature provenance and per-direction experimental summary.
directions=read(ROOT/"manifests/directions.tsv","\t")
papers={r["key"]:r for r in read(ROOT/"manifests/related_work.tsv","\t")}
links=[]
for item in directions:
    keys=item["refs"].split(",")
    assert len(keys)>=3 and all(k in papers for k in keys)
    for k in keys:
        item_ref=dict(id=item["id"],**papers[k],access_date="2026-12-07",source_type="论文/官方仓库或文档")
        links.append(item_ref)
write(L/"P292_Related_Work_Comparison.csv",links)
write(L/"P292_Algorithm_Novelty.csv",[
    {**r,"assessment":"与现有固定 Plan Buffer 核心相同" if r["id"]=="J09" else
     "差异可单独测试；独立贡献须另过强基线、输出等价和实际收益"} for r in directions])
write(L/"P292_Data_Availability.csv",[dict(id=r["id"],inputs=r["input"],frozen="P195/C2/P96/ALIGNN/D4 保留",
                  observed_baseline=r["strong_baseline"],raw=link(P[j]/"pilot.csv",start=L))
                for j,r in enumerate(directions,1)])
write(L/"P292_Experiment_Feasibility.csv",[
 dict(id=r["id"],requires_training="否（J01/J05 公开训练版仅核查）",
      cpu_pilot="实测或归档 trace 的数值/服务重放",gpu_measurement=(P[j]/"gpu.csv").is_file(),
      single_h20="可按正确性/微基准合同测试", cost="见 P313 成本；各实验共用 GPU 上下文，不重复摊销",
      method=r["implementation"],risk=r["main_risk"]) for j,r in enumerate(directions,1)])
lit_body="""# 20 个方向的文献、源码与新颖性审计

检索日期为北京时间 2026-12-07。每项有三项直接相关的论文或作者实现，并用相关方法段与本地代码定位比较。公开方法包括未安装的运行时和需另行训练的模型；具体实跑基线以实验输出为准。论文里的性能数字均未带入 MatterGPT。PolyGraph §3 已明确最大 grid、常驻 device plan 及活跃大小守卫，因此 J09 直接降为工程复现。J14 可作为 SIMD 特化实现对照，但通用向量化先例与 P173/P290 已有准确状态规则持续限制原创性。
"""
for r in directions:
    text=[]
    for k in r["refs"].split(","):
        src=papers[k]
        text.append(f"- {src['title']}。{src['relevant_mechanism']}。[原文]({src['url']}) · [源码或方法入口]({src['code_or_documentation']})。")
    lit_body+=f"\n\n## {r['id']} {r['method']}\n\n{r['mechanism']}。历史重叠为 {r['related_local']}。主要风险为{r['main_risk']}。\n\n"+"\n".join(text)
put(L/"P292_Literature_Audit.md",lit_body)
put(F/"P313_Literature_Audit.md",lit_body)
put(L/"P292_GO_STOP_Decision.md","""# P292 结论

20 项进入最低探索，全部有独立先导定义和可运行对照。J09 的 PolyGraph 重复先标明，微基准只作为工程对照。J01 与 J05 的公开方法要求不同层数或训练后的模型。本批继续冻结模型，只执行可复核代理实验，不以代理测试给公开方法排序。
""")

q1=rr(1)
q2=rr(2)
j1top=avg(q1,"top1")
j1disc=sub(q1,"cohort","disc")
def agreement_at_half_rows(rows,margin):
    g=defaultdict(list)
    for r in rows:g[r["target"]].append(r)
    return mean(avg(sorted(v,key=lambda r:float(r[margin]),reverse=True)[:max(1,len(v)//2)],"top1") for v in g.values())
j1legal=agreement_at_half_rows(j1disc,"legal_margin")
j1whole=agreement_at_half_rows(j1disc,"all_margin")
def prec(name):
    x=sub(q2,"method",name)
    return f"{pct(avg(x,'top1'))}（证书 {tally(x,'cert')}/{len(x)}）"
j3=rr(3);j4=rr(4);j5=rr(5);j7=rr(7);j8=rr(8);j9g=rr(9,"gpu.csv");j10g=rr(10,"gpu.csv")
j11=rr(11);j13=rr(13);j16=rr(16);j18g=rr(18,"gpu.csv");j19r=rr(19);j20r=rr(20)
j17r=rr(17)
natives=lambda table,key,method,value:med(sub(table,key,method),value)
j6n=lambda arm:natives(j6c,"arm",arm,"gpu_us")
r12=lambda arm:natives(jrestore,"method",arm,"restore_ns")/1e6
j17n=lambda arm:natives(j17r,"method",arm,"seconds")
j18n=lambda arm:natives(j18g,"method",arm,"gpu_us")
edge=jread(P[18]/"edge_cases_gpu.json") if (P[18]/"edge_cases_gpu.json").exists() else None
skew_note=(f"斜晶胞边界例真距离 {edge['periodic_gauge'][0]['gpu']:.6f} Å，27 镜像在两种胞基下给 {edge['periodic_gauge'][0]['naive_27']:.6f} 和 {edge['periodic_gauge'][2]['naive_27']:.6f} Å。" if edge else "")
rig18=max(num(j18g,"max_error_A"))
j19n=lambda key:med(j19r,key)/1000
cn=lambda v,field:int(sum(num(v,field)))
kh=ids_lock["states"]
t6note=(f"加对等 Triton 后 CUDA 增量 {note_ci(trit)}。" if trit else
       "同序 Triton 实测因 SSH 中断未完成；同输出 contract 的 Torch 已测。")
objectives=[
 ("STOP",f"1282 真实位置跳过晶系分支时合法 Top1 一致 {pct(j1top)}。Discovery 按目标取 margin 排名前半，合法 {pct(j1legal)}、全词表 {pct(j1whole)}。",
  "两个并行分支各一层，CALM/LayerSkip 需要的中间深度缺失。未证明按合法排名可安全跳过分支。","按结构描述；无传统早退"),
 ("INCONCLUSIVE",f"真实 head 的静态 FP16 {prec('fp16_operand')}；BF16 {prec('bf16_operand')}；FP8 {prec('fp8_e4m3_operand')}；INT8 {prec('int8_operand_rowwise')}。",
  "上界可行，但逐项界要额外 matmul 或离线校准。H20 静态 FP16/BF16/FP8 head 已测，动态执行、INT8 真 kernel 与真实端点未证。","CPU 数值描述；实机低精度见可用证据"),
 ("STOP",f"实测 FP32 KV slab 峰值 {kbytes/2**20:.2f} MiB。非对称 2bit 的平均 TV {avg(sub(j3,'method','asymmetric_2bit'),'tv'):.4f}，相位尾混合 {avg(sub(j3,'method','phase_tail_4bit'),'tv'):.4f}。",
  "数值回放仅量化重编码。未观测到此短窗系统的实际显存瓶颈，停止扩量。","36 个目标读出"),
 ("STOP",f"每臂 36 个前缀，保留约半 KV。端点优先 Top1 {pct(avg(sub(j4,'method','endpoint_norm'),'top1'))}，范数 {pct(avg(sub(j4,'method','key_norm'),'top1'))}。",
  "结构启发没有超过范数保留，且与完整 KV 的真实预测差大。","按目标描述"),
 ("INCONCLUSIVE",f"真实 12 目标，Greedy 普通 {cn(j5,'ordinary_calls')}、无训练块验证 {cn(j5,'block_calls')} 次前向，首轮验证 {cn(j5,'first_verified')} 个位置。",
  "只有冻结权重的 block 诊断；未越过普通 AR，未移植训练型 Jacobi Forcing。","无训练、无 sampling 等价"),
 ("CONDITIONAL GO",f"H20 上同序无排序 CDF {j6n('dense_id_cdf'):.2f}→{j6n('cuda_legal_cdf'):.2f} μs。原生 multinomial {j6n('native_multinomial'):.2f} μs。缓存解码+采样的最大可消除份额约 {pct(ceil6)}。",
  "可保留实现。算子之外无 10% 端到端收益，融合方法已有前驱。"+t6note,note_ci(j6_same)+" 核耗时降幅"),
 ("STOP",f"1282 真行与稳定排序完全一致。块认证扫描 {cn(j7,'total_legal')} 个合法值后仍需检查 {cn(j7,'scanned_after_bounds')} 候选。",
  "在 dense 固定输出上添加读入，没有相对 Radix 或 torch.topk 的强新杠杆。GPU 只计公开对照。","精确功能；无新 GPU 性能"),
 ("ENGINEERING_ONLY",f"CPU/GPU Philox {cn(rr(8,'gpu.csv'),'exact_words')} 组字相同，换 batch 行顺序不改变已核对请求的随机字。",
  "现成计数器可复用；旧 sampler、整个模型与完整 native 周期状态未统一作为独立常驻系统。","固定输入一致性"),
 ("STOP",f"最大形状静态图的 eager→replay 中位 {natives(j9g,'arm','eager','gpu_us'):.2f}→{natives(j9g,'arm','graph','gpu_us'):.2f} μs，容量越界不写。",
  "动态 Plan Buffer 与 PolyGraph 核心同构。可用工程复现，无法申报独立算法。","单 kernel 合成 payload"),
 ("STOP",f"H20 用真实 KV 长度，padded SDPA→逐行无 padding {natives(j10g,'mode','padded','gpu_us'):.2f}→{natives(j10g,'mode','packed_individual','gpu_us'):.2f} μs。",
  "逐行启动抵消省 padding。FlashInfer 未装，不能将对照结果推广到成熟 ragged kernel。","3 组请求按 shape 分层"),
 ("STOP",f"真实 36 个目标，独立 KV {cn(j11,'independent_rows')} 行，Trie {cn(j11,'trie_rows')}，16-row COW 页 {cn(j11,'cow_page_rows')}。",
  "普通 Trie 比 COW 小，固定页浪费吞噬共享余额。未执行 live beam GPU。","静态容量精确计数"),
 ("ENGINEERING_ONLY",f"18 目标真实 CPU KV+RNG 恢复，六个位置 logits 逐位相同。BOS 重放/全保存/间隔保存恢复中位 {r12('from_bos'):.2f}/{r12('full_kv'):.2f}/{r12('interval_kv'):.2f} ms。",
  "间隔恢复换取更小快照，恢复时间不赢全快照。真实交易恢复、跨设备迁移和 I/O 未计。",note_ci(j12)+" 相对全快照"),
 ("ENGINEERING_ONLY",f"36 条真实日志上注入单差均定位首差。摘要链中位 {med(j13,'digest_log_bytes'):.0f} B，完整状态 {med(j13,'full_log_bytes'):.0f} B，裸 Token {med(j13,'plain_bytes'):.0f} B。",
  "无真实新增故障，保留为追溯工具；故障注入不等同生产复现。","每请求描述"),
 ("CONDITIONAL GO",f"P259 留出 {kh} 个 mask 位步全相同。12 目标 AVX2 相对优化 scalar C++ 降 {note_ci(j14)}。",
  "只验证 mask 热路径，完整 parser、跨设备以及生产桥接时间未通过；经典 SIMD 适配原创性弱。",
  note_ci(j14)+" 热路径"),
 ("STOP",f"离线编译相位模板派发相对优化 scalar {note_ci(j15)}。",
  "减少相位条件的候选未表现稳定增量。这里是静态模板先导，运行时 JIT 未实施；考虑编译费用仍先停止。",
  note_ci(j15)+" 热路径"),
 ("STOP",f"108 个冻结请求的完整周期边集合与独立全量解析一致 {tally(j16,'exact')}/{len(j16)}；中位 {med(j16,'inc_ns')/1000:.1f} vs {med(j16,'parse_ns')/1000:.1f} μs。",
  "解析更慢；缺跨后缀可重用的连续几何，未改 P96 或重建新 CIF。","结构解析描述"),
 ("INCONCLUSIVE",f"使用实际保留的 P96 服务时间，4 worker 的 FIFO→WorkStealing 事件重放 {j17n('fifo'):.2f}→{j17n('steal'):.2f} s。",
  "理想重放对动态 FIFO 几乎持平；未做 NUMA/活体进程池或 worker 利用率独立测试。",note_ci(j17)+"；3 工作负载，探索性"),
 ("STOP",f"108 个真实 CIF 选定原子对。H20 界内精确枚举最大误差 {rig18:.3g} Å。27 邻域 GPU→精确 {j18n('fast_27'):.2f}→{j18n('certified'):.2f} μs。{skew_note}",
  "当前样本简单，精确枚举更贵。完整 P96 geometry 和复杂斜格点吞吐未证明。",
  note_ci(j18)+" 相对 27 镜像"),
 ("STOP",f"{len(j19r)} 个 P96 forest 实际线性系统，{tally(j19r,'passes')}/{len(j19r)} 取得证书。FP64/证书含回退中位 {j19n('full_ns'):.1f}/{j19n('cert_with_fallback_ns'):.1f} μs。",
  "逆范数证书的成本高于直接求解。固定一次 refinement 更便宜但仍需误差护栏。",note_ci(j19)+" 相对 FP64"),
 ("INCONCLUSIVE",f"三组归档服务重放，容量 8 的相对耗时变化 {note_ci(j20)}，全部请求完成。",
  "可降低队列峰值；真实串流、CPU/GPU idle 和逐请求 ALIGNN 缺数据，无实测端到端收益。",
  "回放模型区间，不能代替实机"),
]
results=[]
for j,(a,(verdict,effect,limit,uncertainty)) in enumerate(zip(directions,objectives,strict=True),1):
    n=P[j]
    g=sorted([*n.glob("*csv"),*n.glob("*.json")])
    path=str((n/"pilot.csv").relative_to(ROOT))
    result=dict(**a,verdict=verdict,effect=effect,uncertainty=uncertainty,limitation=limit,
                cost="共享阶段支出，见成本表", novelty="候选机制可独立对照；未达到论文新颖性/端到端门",
                evidence=path,files="; ".join(str(p.relative_to(ROOT)) for p in g))
    results.append(result)
    put(n/"README.md",f"""
# {a['id']} {a['method']}

**{verdict}**。{limit}

- 新决策。{a['mechanism']}。
- 主要对照。{a['strong_baseline']}。
- 实测或档案回放。{effect}
- 不确定度。{uncertainty}
- 历史重叠。{a['related_local']}。
- 源码。{" · ".join(link(ROOT/"src"/p,start=n) for p in a["implementation"].split("; "))}。
- 原始产物。{" · ".join(link(f,start=n) for f in g)}。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
""")
write(F/"P313_20_Directions_Comparison.csv",results)
group=[("Model_Inference_Results",1,5),("GPU_Kernel_Results",6,10),("Runtime_Results",11,15),
       ("CIF_Reconstruction_Results",16,20)]
for label,first,last in group:
    write(F/f"P313_{label}.csv",results[first-1:last])
put(F/"P313_20_Directions_Results.md","# 第二批 20 项逐项结果\n\n"+md(results,[("id","编号"),("method","方向"),("effect","观察"),
    ("uncertainty","95% CI 或限制"),("verdict","裁决"),("limitation","不放行依据")]))
put(F/"P313_Algorithm_Novelty_Audit.md","# 本地重叠及独立贡献条件\n\n"+md(results,[("id","编号"),("mechanism","新增机制"),
    ("related_local","历史路径"),("strong_baseline","强对照"),("limitation","裁决依据")])+
    "\n\n[论文、方法段与作者实现](P313_Literature_Audit.md)。")
