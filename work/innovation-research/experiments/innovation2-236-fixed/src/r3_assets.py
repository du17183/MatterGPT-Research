"""Materialize the R3 build tree only from an accepted fixed-scheduling experiment."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from shutil import copy2
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
EXP=HERE.parent
WORKSPACE=EXP.parents[3]
RAW=EXP/"raw"
sys.path.insert(0,str(EXP.parent/"innovation2-r3/src"))
import prepare_r3
from manuscript_assets import write_table, append_records

ARMS=("fenced","shared","fixed")


def read(path):
    return json.loads(path.read_bytes())


def pct(x):
    return f"{x:+.2f}\\%"


def f(x):
    return f"{x:.2f}"


def main():
    accepted,q=[read(RAW/f"{phase}-audit.json") for phase in ("independent","qdiag")]
    if not (accepted["complete"] and accepted["passes"] and q["complete"] and q["passes"]):
        raise SystemExit("R3 requires all six independent blocks to pass and Q diagnostic output parity")
    if not all(all(z["changes_pct"][key]>=10 for key in ("fenced","shared")) and z["parity_ok"]
               for z in accepted["blocks"].values()):
        raise SystemExit("R3 threshold verification failed")
    build=Path(sys.argv[1]).resolve()
    prepare_r3.acceptance=lambda:("fixed236-independent","fixed236-qdiag")
    prepare_r3.prepare(WORKSPACE/"outputs/thesis-r2",build)
    word=build/"tools/build_word.py"
    word.write_text(word.read_text().replace('}inline"))==9','}inline"))==8'))
    ev=build/"evidence/r3"
    ev.mkdir()
    for name in ("independent-audit","qdiag-audit"):
        copy2(RAW/f"{name}.json",ev/f"{name}.json")
    for name in ("confirmation","q-diagnostic","external-seal","roster-a","roster-b","roster-c",
                 "roster-d","roster-e","roster-f","roster-q"):
        copy2(EXP/"config"/f"{name}.json",ev/f"{name}.json")
    for name in ("independent-telemetry","qdiag-telemetry"):
        copy2(RAW/f"{name}.jsonl",ev/f"{name}.jsonl")
    for src,dst in (("confirm","r3-prior-original"),("refined","r3-prior-readiness"),
                    ("cost","r3-prior-cost"),("ablation","r3-prior-ablation"),("q-diagnosis","r3-prior-q-replays")):
        if src!="q-diagnosis":
            src+="-audit"
        copy2(EXP.parent/"innovation2-r3/raw"/f"{src}.json",ev/f"{dst}.json")
    for result in sorted(RAW.glob("Q-inner-probe-*/result.json")):
        copy2(result,ev/f"{result.parent.name}.json")
    for name in ("r3_q_timeline","r3_confirm"):
        for ext in ("pdf","png"):
            copy2(EXP/"reports"/f"{name}.{ext}",build/"manuscript/figures"/f"{name}.{ext}")
    totals=accepted["totals"]
    effects=accepted["effect"]
    n=sum(len(b["arms"]["fixed"]["pools"]) for b in accepted["blocks"].values())
    values=dict(RthreeTargets=str(n),RthreeRequests=str(3*n),
        RthreeUnique=str(totals["fixed"]["reasonable_unique"]),RthreeSelected=str(totals["fixed"]["d4_unique"]),
        RthreeFencedCifs=f(totals["fenced"]["cifs_min"]),RthreeSharedCifs=f(totals["shared"]["cifs_min"]),
        RthreeArmsCifs=f(totals["fixed"]["cifs_min"]))
    for arm,tag in (("fenced","Fenced"),("shared","Shared")):
        g=[b["changes_pct"][arm] for b in accepted["blocks"].values()]
        values.update({f"Rthree{tag}Gain":pct(effects[arm]["pooled_pct"]),f"RthreeMin{tag}":pct(min(g)),
              f"RthreeMax{tag}":pct(max(g)),f"RthreeCI{tag}":", ".join(f(n) for n in effects[arm]["block_bootstrap_ci_pct"])})
    for arm,tag in (("fenced","Fenced"),("shared","Shared"),("fixed","Proposed")):
        values[f"RthreeFirst{tag}"]=f(median(b["component_clocks"][arm]["first_native_checked_pool_s"]
                                          for b in accepted["blocks"].values()))
    for key,value in effects["shared"]["mean_timing_s"].items():
        names={"start_to_first_s":"Front","first_to_last_geometry_s":"Geometry",
               "last_geometry_to_last_d4_s":"Delivery","total_s":"Total"}
        values["RthreeShared"+names[key]]=f"{value:+.2f}"
    man=build/"manuscript"
    (man/"tables/r3_macros.tex").write_text("\n".join(r"\newcommand{"+chr(92)+k+"}{"+value+"}"
                                                     for k,value in values.items())+"\n")
    (ev/"manuscript-values.json").write_text(json.dumps(values,indent=2)+"\n")
    blocks=accepted["blocks"]
    config=read(EXP/"config/confirmation.json")["cohorts"]
    rows=[(key.upper(),str(config[key]["weights"]),
          *(f(b["arms"][arm]["total_s"]) for arm in ARMS),
          str(b["arms"]["fixed"]["reasonable_unique"]),
          *(pct(b["changes_pct"][arm]) for arm in ("fenced","shared"))) for key,b in blocks.items()]
    write_table(man/"tables/r3_confirm.tex","六个独立区组的冷启动到 D4 结果",
      "Cold-start to D4 results in six independent blocks","tab:r3-confirm","@{}lXrrrrrr@{}",
      ("组","权重","首池/s","共享/s","本文/s","唯一数","较首池","较共享"),rows)
    labels=(("cost original","原成本调度版"),("shared original","原共享版"),
            ("fixed","固定并行版"),("fixed-sync","固定同步等待"),("fixed-inline","固定同进程"),
            ("shared","本轮共享版"))
    keys=("first_native_checked_pool_s","geometry_broker_ready_s","last_B3_s","last_D4_s")
    qrows=[]
    for arm,name in labels:
        k=q["Q_timeline"][arm]
        qrows.append((name,*(f(k["clock"][key]) for key in keys),f(k["heavy_request"]["stage_s"]["get_inner_p_target"])))
    write_table(man/"tables/r3_q_diagnosis.tex","Q 组在同输入下的阶段时钟",
        "Stage clocks for matching inputs in block Q","tab:r3-q","@{}Xrrrrr@{}",
        ("方法","首池/s","共享就绪/s","B3结束/s","D4结束/s","目标构造/s"),qrows)
    with (ev/"paired-confirmation.csv").open("w",newline="") as dest:
        w=csv.writer(dest)
        w.writerow(("block","checkpoint","arm","wall_s","reasonable_unique","d4_unique","cifs_min"))
        for key,b in blocks.items():
            for arm,row in b["arms"].items():
                w.writerow((key,config[key]["weights"],arm,row["total_s"],row["reasonable_unique"],
                            row["d4_selected_unique"],row["cifs_min"]))
    units=(("R3-236-A","5.2","六区组冷启动吞吐及逐请求配对","independent",f"{n} 个组成，{3*n} 请求/臂"),
           ("R3-236-B","5.3","Q 组控制变量、末端关键路径及受限诊断","qdiag","Q 区组 12 个组成，36 请求/臂"))
    for id_,section,claim,phase,u in units:
        name=f"evidence/r3/{phase}-audit.json"
        sha=sha256((build/name).read_bytes()).hexdigest()
        append_records(build/"evidence/Thesis_Claim_Evidence_Matrix.csv",
            [dict(claim_id=id_,section=section,claim=claim,experiment=phase,
              source_csv_or_evidence=name,sha256=sha,sample_units=u,denominator=u,
              public_status="R3包内",reproducibility_scope="独立在线对照" if phase=="independent" else "同输入诊断")],"claim_id")
        append_records(build/"evidence/Thesis_Experiment_Index.csv",
            [dict(id=id_,design=claim,sample=u,checkpoints="9301/9302/9303" if phase=="independent" else "9301",
                  scope="RTX 4090 冷启动到 D4",primary_file=name,sha256=sha,public="R3包内")],"id")


if __name__=="__main__":
    main()
