"""Hash the actual stage reports, graph/reconstruction entry points, and P370 paired evidence."""
from collections import defaultdict
from pathlib import Path
from statistics import correlation, median

from combo387 import EX, OUT, P370, P386, csvrows, read, sha, table


def need(pattern, relative):
    roots=sorted(EX.glob(pattern))
    assert len(roots)==1, pattern
    path=roots[0]/relative
    assert path.is_file(),path
    return path


def main():
    p=OUT/"P387_component_audit"
    assets=[
        ("B","P348_P352*","src/derivatives.py","ordered root accumulation, FP64 finite differences"),
        ("B","P363_P370*","src/p96_worker.py","isolated P96 executor, B1 / B6 / B8 / B11"),
        ("B","P363_P370*","src/ordered_fd.py","executed arms, exact seeds and reserved roster integrity"),
        ("B","P363_P370*","src/fd_tiling.py","bounded ordered tiling"),
        ("B","P363_P370*","P370_Paired_Effects.csv","published interval"),
        ("B","P363_P370*","P370_Ordered_FD_Results.csv","solvers, raw receipt keys, P96 paired timing"),
        ("C","P190_P194*","P190_failure_attribution/P190_Oracle_Repair_Report.md","node coverage oracle replay, different failure definition"),
        ("C","P268_P290*","src/native_repair.py","C2 lawful suffix support, historical full redraw and repair"),
        ("C","P268_P290*","P272_I04_counterexample_backtracking/repair_attempts.csv","original natural failures and each arm"),
        ("C","P363_P370*","src/repair_pilot.py","subclause-order, same action support, no heuristic pruning"),
        ("C","P363_P370*","P370_Backtracking_Results.csv","development outcomes, native vs geometry"),
        ("D4","P111_diversity*","src/select111.py","D2 quality and D4 MaxMin with fallback"),
        ("D4","P111_diversity*","src/metrics111.py","structural equivalence, D4 score, raw metric thresholds"),
        ("D4","P115_c2_d4*","reports/P115_D4_Effect_Analysis.md","fair K8→R3"),
        ("D4","P116_independent*","reports/P116_GO_STOP_Decision.md","outside P115 held cohort report"),
        ("D01","P314_P337*","P337_final_report/P337_Independent_Confirmation.csv","frozen system optimization report"),
        ("D01","P338_P342*","P342_independent_confirmation/P342_Independent_Results.csv","historical gate and no-run boundary"),
        ("K2","P45_advanced*","src/mtp45.py","parallel auxiliary head"),
        ("K2","P46_mtp*","src/arch46.py","replication structure"),
        ("K2","P83_k2_*","README.md","equal compute report lineage"),
        ("K2","P86_large*","README.md","search before validation"),
        ("K2","P88_adam*","README.md","entropy vs structural placement"),
        ("K2","P89_fixed*","README.md","multiseed fixed coverage"),
        ("K2","P371_P375*","P375_MTP_Final_Assessment.md","equal exposure and equal time distinction"),
        ("M01","P376_P380*","src/probability_audit.py","exact branch weights and absorbing EOS"),
        ("M01","P376_P380*","P380_GO_STOP_Decision.md","Gold Mass gate"),
        ("Gold Anchor","P381_P386*","src/m01_sidecar.py","exact mixture with no training"),
        ("Gold Anchor","P381_P386*","P386_M01_GoldAnchor_Sidecar.md","branch TV precision"),
        ("S01","P371_P375*","P375_Experiment_Roadmap.md","proxy before native benchmark"),
        ("S01","P381_P386*","src/bench.py","actual B6 ordered_c common execution"),
        ("S01","P381_P386*","P386_Paired_Effects.csv","observed B5−B7 on same P96 backend"),
        ("S01","P381_P386*","P386_Scheduling_Trace.csv","actual dispatch, queue, phase and release events"),
    ]
    data=[]
    for name,mask,rel,note in assets:
        try:
            file=need(mask,rel)
        except AssertionError:
            data.append(dict(component=name,path=mask+"/"+rel,sha="",status="SOURCE_NOT_FOUND",note=note))
        else:
            data.append(dict(component=name,path=file.relative_to(EX),sha=sha(file),status="FOUND",note=note))
    table(p/"P387_Source_Ledger.csv",data)
    fields=("component","input","output","stage","dependency","separately_executable","overlap","distribution_effect","new_state_if_combined")
    rows=[
        ("B","initial geometry, FP64 objective","ordered finite differences and solver receipt","P96 Stage 2",
         "D01 ordered coordinates, bound step and GFN target","yes, P370 B6","probe materialization with D01","normally exact, maxfun risk","native evaluation-budget semantic counter"),
        ("C","naturally failed EOS with C2 graph and clause evidence","one verified near-terminal image edit","post native terminal",
         "frozen C2 and native checker; P96 to score outcome","yes","native recheck and subsequent P96","new local candidate family","remaining budget, admissible repair values"),
        ("D4","completed CIF, P0 quality, fingerprint distance","three selected slots","post P96",
         "frozen quality and fingerprint; P111","yes","metric scoring shared with D2","changes selected subset only","novelty need and selected/dedup set"),
        ("D01","ordered GFN path data, coordinates","coordinate lift in original accumulation order","P96 objective",
         "frozen Stage 2 data","yes, P370 B1","nested within B6 ordered lift","no change if equivalent","shared numerical baseline"),
        ("K2","frozen training sequence and future labels","shared Transformer main and auxiliary logits","training",
         "teacher forced data, equal compute controls","yes","main plus auxiliary head","changes generated sequence distribution","semantic state supervision mask"),
        ("M01","C2 prefix and frozen teacher","two-step distribution marginal of legal paths","training target",
         "C2 branch legality, teacher exact calls","yes on CPU","teacher branch computation","unverified","stores complete verified branch supports"),
        ("M01-Gold Anchor","true path and marginal distributions","fixed or state weighted normalized target","training target",
         "M01 + known gold transition","yes on CPU","same teacher schedule","unverified","state-specific alpha locked pre-training"),
        ("S01","structure features and live stage durations","async dispatch and resource admission","P96 CPU scheduler",
         "P370 B6 in P386, fixed workers","yes","overlap with B solver time","CIF equivalence checked","true heterogeneous worker costs still absent"),
    ]
    table(p/"P387_Component_Registry.csv",[dict(zip(fields,x)) for x in rows])
    table(p/"P387_Component_Interface.csv",[dict(zip(fields,x)) for x in rows])
    combinations=[
        ("B+C","real matched CPU developers","failure witness and priced repair vs redraw","native maxfun or failure domain"),
        ("B+D4","real D4 reranking on completed CIF, lightweight gate diagnostic","budget/quality cost competition","D4 does not save upstream CPU by itself"),
        ("C+D4","real repaired candidate endpoints and D4 reranking","estimated novelty in recovery priority","post-edit quality unavailable before compute"),
        ("B+C+D4","all 8 factorial cells on same paired replay","coordinate repair value with selection and remaining budget","needs independent strongest pair margin"),
        ("C2-state-K2/M01","CPU-only prior to probability gate","state-specific supervision mixture","branch TV below gate blocks training"),
        ("B+S01","historical already on B6, P392 checks rank stability","new evidence needed to alter rerank","do not repeat P386"),
    ]
    table(p/"P387_Combination_Feasibility.csv",
          [dict(combination=a,execution=b,increment=c,limitation=d) for a,b,c,d in combinations])
    r0=[r for r in csvrows(P370/"P370_Ordered_FD_Results.csv") if r["panel"]=="independent" and
        r["arm"] in ("B1","B6")]
    pairs=defaultdict(dict)
    for r in r0:
        path=P370/r["receipt"]
        receipt=read(path)
        pairs[r["case"]][r["arm"]]=r
        r["sha"]=sha(path)
        r["status_check"]=receipt["status"]==r["status"]
    assert len(pairs)==64 and all(len(x)==2 for x in pairs.values())
    table(p/"P387_P370_128_Receipts.csv",r0)
    ordered=[z for _,z in sorted(pairs.items())]
    wr=[[float(z[k]["wall_s"]) for z in ordered] for k in ("B1","B6")]
    rank=lambda seq:[sorted(seq).index(v) for v in seq]
    rho=correlation(rank(wr[0]),rank(wr[1]))
    top=lambda seq:set(sorted(range(len(seq)), key=lambda i:-seq[i])[:16])
    overlap=len(top(wr[0])&top(wr[1]))
    solver={}
    for k in ("B1","B6"):
        v=[float(z[k]["stage2_s"])/float(z[k]["wall_s"]) for z in ordered
           if int(z[k]["optimized"])>0 and z[k]["stage2_s"]]
        solver[k]=dict(n=len(v),median=median(v))
    gold=OUT/"P392_B_S01_conditional"
    (gold/"P392_B_S01_Cost_Shift.md").write_text(f"""# P392 成本结构

P370 B1 对 B6 的 64 个原独立请求直接回执，墙钟秩 Spearman ρ={rho:.4f}，最慢四分之一重合 {overlap}/16。进入优化器的请求上，Stage 2 在完整 P96 中的占比中位数从 {solver['B1']['median']:.1%} 变为 {solver['B6']['median']:.1%}。相对原阶段收益会变化，相关性不能断言存在更优的派工顺序。

P381–P386 的 B0–B7 调度臂实际均运行 P370 B6 ordered_c，因而原结果已经给出 B+S01 对 B+LPT 的直接开发对照。S01 批降时 −2.15%，95% CI [−7.03%, +2.65%]。本次成本变化没有提出一条经过持出验证、能独立胜过 LPT 的新特征。按门记 NOT_RUN。[历史实现](../P387_component_audit/P387_Source_Ledger.csv)
""")
    table(gold/"P392_Scheduling_Pilot.csv",[
        dict(status="NOT_RUN",scope="new solver-aware S01",baseline="B+LPT",paired_archive=64,
             spearman=rho,slowest_quartile_intersection=overlap)])
    (gold/"P392_GO_STOP_Decision.md").write_text("# P392 决策\n\nNOT_RUN。P386 已实测 B+S01，无新的持出调度信号。\n")
    print("source matches",sum(x["status"]=="FOUND" for x in data),len(data),"P370 pair checks",sum(r["status_check"] for r in r0),len(r0),flush=True)


if __name__=="__main__":
    main()
