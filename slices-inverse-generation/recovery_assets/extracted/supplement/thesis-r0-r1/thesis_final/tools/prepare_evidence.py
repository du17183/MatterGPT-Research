"""Extract paired frozen evidence and provenance, with no model execution."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
import subprocess

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidence"
DATA = E / "data"
SLICES = "94ef8e079b69c37138159805e3c701b8df87a5d7"
REMOTE = "9ed397c84c013f927f8cd143ee5c80b298b495f8"


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def save(path, records):
    assert records, path
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def one(rows, **match):
    selected = [r for r in rows if all(r[k] == str(v) for k, v in match.items())]
    assert len(selected) == 1, match
    return selected[0]


def hash_file(path):
    with path.open("rb") as stream:
        return sha256(stream.read()).hexdigest()


def run(project, clone):
    def phase(number):
        return next((project / "experiments").glob(number + "*"))

    p16 = phase("P16_")
    p115 = phase("P115_")
    p116 = phase("P116_")
    p96 = phase("P96_")
    p406 = phase("P401_P406_")
    p410 = phase("P407_P410_")
    p415 = phase("P411_P415_")
    p437 = phase("P416_P437_")
    p442 = phase("P438_P442_")
    p445 = phase("P443_P445_")
    b = p406 / "P406_final_algorithm_and_thesis"
    s = p410 / "P410_final_thesis_experiments"

    c2p = p116 / "data/test/pools_by_target_seed.csv"
    c2e = p116 / "data/test/effects.csv"
    c2report = p116 / "reports/P116_Statistics.md"
    p16r = p16 / "reports/P16_experiment_summary.csv"
    p16e = p16 / "data/P16_paired_bootstrap.csv"
    bp = b / "P406_Paired_Effects.csv"
    bcase = b / "P406_Strong_Baseline_Results.csv"
    bi = b / "P406_Independent_Confirmation.csv"
    bw = b / "P406_Budget_Control_Results.csv"
    sp = s / "P410_System_Four_Arm_Results.csv"
    se = s / "P410_Paired_Effects.csv"
    sn = s / "P410_Numerical_Consistency.csv"
    st = s / "P410_End_to_End_Runtime.csv"
    sc = s / "P410_Fixed_Budget_Results.csv"
    c2raw, c2effects, spawns = read(c2p), read(c2e), read(p16r)
    assert len(c2raw) == 768
    assert len({r["target"] for r in c2raw}) == 128
    assert len({r["composition"] for r in c2raw}) == 128
    arm_c2 = {}
    for dec in ("C0", "C2"):
        pool = [r for r in c2raw if r["decode"] == dec]
        arm_c2[dec] = (sum(round(float(r["valid"]) * int(r["K"])) for r in pool), sum(int(r["K"]) for r in pool))
    assert arm_c2 == {"C0": (2130, 3072), "C2": (2765, 3072)}, arm_c2

    external = []
    for stratum in ("all", "A", "B"):
        r = one(c2effects, stratum=stratum, layer="pool", contrast="C2−C0", metric="valid")
        lo, hi = json.loads(r["ci95"])
        external.append(dict(stratum=stratum, targets=r["n"], c0=r["base"], c2=float(r["base"])+float(r["delta"]),
                             delta=r["delta"], lo=lo, hi=hi, seed_effects=r["by_seed"]))
    save(DATA / "c2_external.csv", external)
    c2_secondary = []
    for key in ("native", "relax", "joint", "unique_ratio", "geometry", "unique_conditional_geometry", "eform_mae"):
        r = one(c2effects, stratum="all", layer="pool", contrast="C2−C0", metric=key)
        lo, hi = json.loads(r["ci95"])
        c2_secondary.append(dict(metric=key,c0=r["base"],c2=float(r["base"])+float(r["delta"]),
                                 delta=r["delta"],lo=lo,hi=hi,n=r["n"]))
    save(DATA / "c2_secondary.csv", c2_secondary)

    stats16 = read(p16e)
    abl = []
    for arm, baseline in (("C1","C0"),("N1","C0"),("N2","N1"),("C2","N2"),("C3","C2")):
        r = one(stats16, scope="pooled", key="all", arm=arm, baseline=baseline, metric="reasonable")
        surv = one(spawns, scope="pooled", key="all", arm=arm)
        prev = one(spawns, scope="pooled", key="all", arm=baseline)
        assert abs((int(surv["reasonable"])-int(prev["reasonable"]))/3-float(r["pp"]))<1e-9
        abl.append(dict(arm=arm,baseline=baseline,n=r["n"],valid=surv["reasonable"],valid_baseline=prev["reasonable"],
                        pp=r["pp"],lo=r["lo"],hi=r["hi"],wall_gpu_s=surv["gpu_infer_s"]))
    save(DATA / "c2_ablation.csv", abl)

    bis, bps, cases = read(bi), read(bp), read(bcase)
    fd = []
    for protocol in ("native","hard"):
        for suffix in ("serial","numpy","unordered","original","ordered","m512"):
            arm = f"{protocol}_{suffix}"
            agg = one(bis, protocol=protocol, arm=arm)
            only = [r for r in cases if r["arm"] == arm]
            counts = Counter((r["status"], r["trace_exact"], r["bytes"]) for r in only)
            assert len({r["composition"] for r in only}) == len(only) == 58
            # The serial receipt is the reference itself and is reported as such.
            if suffix != "serial":
                assert sum(int(r["stage2_count"]) > 0 and r["trace_exact"] == "True" for r in only) == int(agg["exact_trace"])
                assert sum(r["bytes"] == "True" for r in only) == int(agg["exact_cif"])
            eff = {} if suffix == "serial" else one(bps, protocol=protocol, candidate=arm,
                         reference=protocol+"_serial", stratum="all", metric="end_s")
            fd.append(dict(protocol=protocol,method=suffix,n=agg["n"],stage2=agg["solved"],
                           objective=agg["objective_exact"],gradient=agg["exact_grad"],
                           trace=agg["exact_trace"],cif=agg["exact_cif"],p50=agg["p50_s"],p95=agg["p95_s"],
                           relative=eff.get("effect",""),lo=eff.get("lo",""),hi=eff.get("hi","")))
    for r in fd:
        if r["method"] == "original":
            assert (r["n"],r["stage2"],r["trace"],r["cif"]) == ("58","51","51","51")
        if r["method"] == "numpy":
            assert r["trace"] == "23"
    save(DATA / "b3_comparison.csv", fd)
    budget = []
    for r in read(bw):
        budget.append({k:r.get(k,"") for k in ("arm","solver_dimension","opt_maxfun","physical_budget",
            "logical_fun_requests","physical_scalar_evaluations","batch_invocations","rejected_complete_fg","tasks","x_end_sha")})
    for prefix, expected in (("native_",15022),("hard_",14985)):
        matches = [int(r["physical_scalar_evaluations"]) for r in budget if r["arm"].startswith(prefix)]
        assert matches == [expected, expected], matches
    save(DATA / "b3_budget.csv", budget)

    suites, replays = read(sp), read(st)
    four = []
    for arm in ("A0","A1","A2","A3"):
        r = one(suites, phase="formal", arm=arm)
        time = one(replays, phase="formal", arm=arm)
        assert time["live_end_to_end_wall_s"] == "" and r["requests"] == "768" and r["output_slots"] == "288"
        four.append(dict(arm=arm,decoder=r["decoder"],backend=r["backend"],targets=r["targets"],requests=r["requests"],
                         slots=r["output_slots"],valid=r["raw_valid_count"],raw_unique=r["raw_unique_within_pool"],
                         d4_valid=r["d4_valid_count"],d4_unique=r["d4_unique_across_checkpoints_per_target"],
                         d4_joint=r["d4_joint_hit_count"],d4_geometry=r["d4_geometry"],
                         p96_service_s=time["physical_cpu_reconstruction_service_s"],
                         replay_wall_s=time["replay_end_to_end_wall_s"], per_min=time["replay_d4_reasonable_unique_per_min"]))
    assert [r["valid"] for r in four] == ["496","684","496","684"]
    assert [r["d4_unique"] for r in four] == ["226","263","226","263"]
    save(DATA / "system_four_arms.csv", four)
    effect = read(se)
    chosen = [r for r in effect if r["metric"] in ("raw_valid_rate","d4_unique_per_slot","p96_relative_time_reduction",
              "replay_unique_per_min","fixed_budget_unique")]
    save(DATA / "system_paired_effects.csv", chosen)
    sched = [r for r in read(sc) if r["phase"] == "formal"]
    assert all(r["wall_clock_measured_live"] == "" for r in sched)
    assert [one(sched, arm=a, budget_s="152.0")["reasonable_unique"] for a in ("A0","A3")] == ["176","138"]
    save(DATA / "system_replay.csv", sched)
    numerical = [r for r in read(sn) if r["phase"] == "formal"]
    truth = {"true","1"}
    true = lambda r,k:r[k].lower() in truth
    cif = [r for r in numerical if true(r,"both_cif")]
    solver = [r for r in numerical if int(r["solver_calls_left"])>0]
    assert len(numerical)==1525 and all(true(r,"exact_pair") for r in numerical)
    assert len(cif)==len(solver)==1180
    assert all(true(r,"cif_bytes_equal") for r in cif) and all(true(r,"trace_equal") for r in solver)
    save(DATA / "system_numerics.csv",
         [dict(metric="candidate",checks=len(numerical),passes=sum(true(r,"exact_pair") for r in numerical)),
          dict(metric="trajectory",checks=len(solver),passes=sum(true(r,"trace_equal") for r in solver)),
          dict(metric="cif",checks=len(cif),passes=sum(true(r,"cif_bytes_equal") for r in cif))])

    def srcs(*files):
        return "; ".join(x.relative_to(project).as_posix() for x in files)

    def status(file):
        rel = file.relative_to(project).as_posix()
        gitpath = "archive/project/"+rel
        query = subprocess.run(["git","-C",str(clone),"show",REMOTE+":"+gitpath],
                               capture_output=True)
        if query.returncode:
            return "封存本地 / 公开汇总另见报告"
        return "主树同字节" if sha256(query.stdout).hexdigest()==hash_file(file) else "主树有公开版本、字节有差异"

    claims = []
    def claim(id_,sec,statement,exp,report,original,script,n,stat,interval,level):
        sources=([report]+original+[script])
        assert all(f.is_file() for f in sources), (id_,sources)
        claims.append(dict(claim_id=id_,section=sec,claim=statement,experiment=exp,report=srcs(report),
           source_csv_or_evidence=srcs(*original),analysis_script=srcs(script),sample_units=n,
           statistic=stat,confidence_interval=interval,sha256="; ".join(hash_file(f) for f in sources),
           public_status="; ".join(status(f) for f in sources),reproducibility_scope=level))
    p16report = p16/"reports/P16_component_ablation.md"
    c2source = project/"p15_20261122/src/constraints.py"
    c2mask = phase("P30_constrained_curriculum")/"src/mask30.py"
    c2stat = p116/"src/analyze116_aligned.py"
    brep = b/"P406_Thesis_Chapter_4.md"
    bstat = p406/"src/analyze.py"
    srep = s/"P410_Final_Experiment_Summary.md"
    sstat = p410/"src/analyze.py"
    p15 = project/"p15_20261122"
    claim("C00","3.2","历史900请求中396个未覆盖；127超词表、269可寻址；部分EOS在首位",
          "P14/P15",p15/"reports/P15_uncovered_node_analysis.md",
          [p15/"reports/P15_sampling_diagnosis.md"],p15/"src/infer.py","900历史请求；396诊断组",
          "原始请求分类及历史前缀 logits 复核","—","开发证据")
    claim("C01","3.3–3.7","声明、端点、覆盖预算、自然 EOS 状态合同","P15/P30",p16/"reports/P16_constraint_implementation_audit.md",
          [c2source,c2mask],phase("P30_constrained_curriculum")/"src/sample30.py","源代码","条件不变量","—","源码可复核")
    claim("C02","3.2,3.10","六臂组件消融；C1−C0 +14.3，N1−C0 +3.0，N2−N1 +15.3，C2−N2 +29.3，C3−C2 +3.0 pp",
          "P16",p16report,[p16r,p16e],p16/"src/policies.py","每臂300；3权重；1,800请求",
          "配对分层 bootstrap 20,000 次","见 c2_ablation.csv","冻结结果可核对")
    claim("C03","摘要,3.11,6","2,130/3,072→2,765/3,072；+20.67 pp","P116",
          c2report,[c2p,c2e],c2stat,"128组成×3权重×8请求/臂","全部128目标按目标区组重抽20,000次；A/B另算",
          "[16.93,24.61] pp","本地池表可复算")
    claim("C04","3.11","A +24.48 pp，B +16.86 pp；三冻结权重方向为正","P116",c2report,[c2e,p116/"data/test/per_seed.csv"],c2stat,
          "64+64目标","分层描述和目标区组 bootstrap","[18.55,30.79]；[12.50,21.61] pp","不可推为未见元素泛化")
    claim("C05","3.11","条件几何距离差近零；条件形成能 MAE 区间跨零","P116",c2report,[c2e],c2stat,
          "128目标","目标配对","见 c2_secondary.csv","完整池可核对")
    claim("B01","4.1–4.9","有界双点差分、原索引回填、保序目标、完整 FG 预算","P401–P406",b/"P406_Final_Algorithm_Definition.md",
          [p406/"P401_source_mechanism_audit/P401_Finite_Difference_Mathematics.md",phase("P348_P352_")/"src/batch_reduce.c"],
          p406/"src/objective_budget_validated.py","源码与合同","固定环境条件证明","—","公开代码与测试")
    claim("B02","4.3","冻结 NumPy 路径的标量幂与数组幂不同，差分放大量约 0.001455","P401",
          p406/"P401_source_mechanism_audit/P401_NumPy_Divergence_Analysis.md",
          [p406/"P401_source_mechanism_audit/P401_Power_Operation_Witness.csv"],p406/"src/power_witness.py","3 历史算术夹具",
          "FP64 中间值、位级对比","—","机制反例，范围有限")
    claim("B03","摘要,4.11–4.12,6","Native 完整 P96 降时 7.05%，Hard 5.14%","P406",brep,[bp,bcase],bstat,
          "同一58组成分别按两协议","配对组成 bootstrap 20,000 次，配对总时长比",
          "[3.30,10.33]%；[0.58,9.67]%","本地收据与公开汇总")
    claim("B04","4.11–4.12","每协议 B3 轨迹/CIF 51/51；NumPy 轨迹 23/51、CIF 24/51","P406",brep,[bi,bcase],
          p406/"src/trace_compare.py","58请求；51进入 Stage 2；7为参数族",
          "同输入 bitwise / CIF SHA","—","本地收据可核对")
    claim("B05","4.7","Native 15,022；Hard 14,985/15,000，拒绝不完整 FG","P403/P406",brep,[bw],
          p406/"src/objective_budget_validated.py","同一预算见证输入，每协议两臂","逐行计数与完整 FG","—","实现与见证可核")
    claim("S01","摘要,5.5","四臂各 768 请求；C2 合理 496→684，+24.48 pp","P410",srep,[sp,se],sstat,
          "32目标×3权重×8请求","按目标层内 bootstrap 20,000 次","[17.97,31.51] pp","P116 子集，独立性受限")
    claim("S02","5.5","B3 的 C0 完整 P96 降时 7.04%，C2 10.93%","P410",srep,[se,sn],sstat,
          "同候选配对，32目标区组","目标分层配对，总服务时长比",
          "[4.53,9.44]%；[7.67,13.71]%","CPU 服务实测")
    claim("S03","5.5","候选成对一致 1,525/1,525；轨迹与 CIF 各 1,180/1,180","P410",srep,[sn],sstat,
          "1,525候选对；1,180求解、同数写出","状态/FG/轨迹/CIF 校验","—","本地冻结收据")
    claim("S04","5.5,5.7","D4 合理唯一 226/288→263/288；联合代理 235/288→272/288","P410",srep,[sp,se],sstat,
          "32目标×9槽，跨权重同目标去重","目标配对","唯一率差 [4.86,21.53] pp","性质为代理")
    claim("S05","摘要,5.6,6","固定资源回放：70.50→52.92/min；152秒 176→138","P410",srep,[st,sc,se],
          p410/"src/replay_model.py","32目标，1模拟GPU通道、10 CPU worker","固定资源回放与目标配对",
          "吞吐差 [−24.50,−10.02]/min；数量差 [−70,−5]","在线未验")
    claim("S06","5.7","同池 D4 对 D2 在 C2 池条件下提高几何距离；联合质量下界 −0.955 pp","P116/P115",
          p116/"reports/P116_GO_STOP_Decision.md",[c2e],c2stat,"128组成×3权重池","目标配对；质量同时单侧下界",
          "几何 [0.04230,0.06000]","固定候选离线选择")
    claim("S07","4.13,5.9","B04 局部误差低 99.66% 但最差等预算目标高 38.85%；B16 完整开发门未过","P416–P437",
          p437/"P437_final_decision/P437_GO_STOP_Decision.md",
          [p437/"P437_final_decision/P437_Algorithm_Combination_Analysis.md"],p406/"src/kernel.py","B16 完整开发12对",
          "局部与完整 P96 分开","见原开发报告","不作独立确认")
    claim("S08","5.8–5.9","P415 STOP；后续执行优化未触发独立验证","P411–P442",
          p442/"P442_GO_STOP_Decision.md",[p415/"P415_final_contribution_decision/P415_GO_STOP_Decision.md",p442/"P442_README.md"],
          p410/"src/replay_model.py","历史开发与重放","按各冻结裁决","—","未运行的门后实验保留")
    claim("P01","2.5,5.2","P96 对断连图保留参数化结构族","P96",p96/"README.md",
          [p96/"reports/P96_disconnected_199_reconstruction.md"],p96/"src/reconstruction_backend.py",
          "199已知历史断连图","历史回归","—","后端工程范围")
    claim("S09","5.8","四槽跨晶体并行两次各8个，33.81和35.88 CIF/min",
          "P440",p442/"P442_README.md",
          [p442/"P440_parallel_perturbation_execution/P440_Multi_Reconstruction_Throughput.csv"],
          p442/"src/stat438.py","2次×8任务","候选级并发墙钟","—","开发，不是单晶体加速")
    claim("R01","5.9,6,附录","代码 READY，环境和端到端 PARTIAL，全量 BLOCKED","P445",p445/"P445_Final_Repository_Status.md",
          [p445/"P444_Rebuild_Blockers.csv",p445/"P444_Model_Weight_Manifest.csv"],p445/"scripts/verify_remote.py",
          "3公开权重、P96技术样例","远端按SHA和隔离 CPU 验证","—","复现边界按资产")
    save(E/"Thesis_Claim_Evidence_Matrix.csv", claims)
    experiments = [
       ("P14/P15","开发及失败诊断","900历史请求；60/策略小样本","3开发权重","作故障与机制背景",project/"p15_20261122/src/constraints.py"),
       ("P16","预设组件比较","6×300请求","42/43/44","只作为消融，不用于P116区间",p16report),
       ("P96","后端回归","199断连图等历史输入","不适用","工程模块",p96/"README.md"),
       ("P115","C2+D4 历史同池验证","104目标×3；2,496/解码器","9301/9302/9303","历史强基线，不合并",p115/"README.md"),
       ("P116","独立目标 C2","128目标×3；3,072/解码器","9301/9302/9303","C2正式外部目标",c2report),
       ("P406","B3强对照","58组成、51 Stage 2/协议","不增加训练重复","独立于B3开发，来自冻结P116输入",brep),
       ("P410","四臂集成","32目标×3；768/臂；288 D4槽/臂","9301/9302/9303","P116子集，回放与服务计时独立口径",srep),
       ("P415/P437/P442","负结果及工程扩展","各自开发规模","不适用","保留原判，不汇总P值",p442/"P442_README.md"),
       ("P445","公开复现核验","3生成权重及P96技术样例","9301/9302/9303","公开复现范围",p445/"P445_Final_Repository_Status.md"),
    ]
    save(E/"Thesis_Experiment_Index.csv",[dict(id=a,design=d,sample=n,checkpoints=k,scope=v,primary_file=srcs(f),
              sha256=hash_file(f),public=f==p445/"P445_Final_Repository_Status.md" and "本地终版，公开同阶段报告" or status(f)) for a,d,n,k,v,f in experiments])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=ROOT.parent)
    parser.add_argument("--verified-clone", type=Path, required=True)
    args = parser.parse_args()
    run(args.project.resolve(), args.verified_clone.resolve())
