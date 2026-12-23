"""Read-only historic source and component reconciliation."""
from collections import Counter
from pathlib import Path
import importlib.metadata as md
import os
import subprocess
import sys
from p400_common import EX, OUT, PROJECT, csvrows, read, sha, table

p116=EX/"P116_independent_target_generalization"
p400=EX/"P396_P400_final_second_contribution_validation"
p406=EX/"P401_P406_ordered_fp64_algorithm_refinement"
p370=EX/"P363_P370_historical_reassessment"
phase=OUT/"P407_evidence_audit_and_protocol"
p111=EX/"P111_diversity_preserving_generation"
p96=EX/"P96_component_aware_backend_repair"
p115=EX/"P115_c2_d4_integrated_validation"

def git_id(path):
    c=subprocess.run(("git","-C",str(path.parent),"rev-parse","HEAD"),text=True,capture_output=True)
    return c.stdout.strip() if c.returncode==0 else "archive SHA only"

def rec(name,path,entry,settings,origin,checks=None):
    path=Path(path)
    assert path.is_file(), path
    digest=sha(path)
    if checks is not None:
        assert digest==checks,(name,path,digest,checks)
    return dict(component=name,source=str(path.relative_to(PROJECT)),sha256=digest,git=git_id(path),
                interface=entry,configuration=settings,anchor=origin)

def main():
    lock=read(p116/"manifests/experiment_lock.json")
    rows=[
        rec("MatterGPT original architecture",PROJECT/"repositories/SLICES-v4.0.2/MatterGPT/1_train_generate/model.py",
            "GPT model","See exact frozen P93 loaded MLE checkpoints and P116 runtime", "SLICES v4.0.2"),
        rec("P116 archive generator",p116/"src/run116_aligned.py","B2 paired tape generation","FP32 ; historical GPU only","P116"),
        rec("C0/C2 runtime",EX/"P108_b2_grouped_prefix_drift/src/b2_scheduler_adapter.py","B2 continuous active-row sampler","C0 and C2 aligned candidate interfaces","P108/P116"),
        rec("C2",EX/"P30_constrained_curriculum/src/mask30.py","dynamic prefixes -> legal tokens",
            "width=20, window=415","P30/P116",lock["config"]["service"]["c2_source_sha256"]),
        rec("Tokenizer vocabulary",EX/"P100_node_identity_reference_query/manifests/vocabulary.json","token id ↔ token",
            "P116 frozen 183-way model interface","P116",lock["config"]["service"]["vocabulary_sha256"]),
        rec("C2 prefix state",PROJECT/"p15_20261122/src/constraints.py","Grammar, State",
            "Node symbols, endpoint addresses, image, coverage, EOS","P15/P30"),
        rec("C0 decoding loop",EX/"P116_independent_target_generalization/src/run116.py",
            "unconstrained B2 rows","same tape and readout as C2","P116"),
        rec("P96",p96/"src/reconstruction_backend.py","ReconstructionBackend.reconstruct",
            "seeded raw SLICES -> status, CIF, diagnostics","P96/P116"),
        rec("P96 historical CPU lane",p96/"src/guarded_cpu96.py","GeometryDeadline.call",
            "CPU; 90 s per candidate","P96/P116"),
        rec("P96 Stage 2/D01/B3",OUT/"src/objective_budget.py","run_fit",
            "P406 hook; native_serial/native_original unchanged; add strict caps for robustness","P406/P408/P409"),
        rec("B3 Stage 2 mathematical kernel",p406/"src/kernel.py","Kernel",
            "Preserve FP64 operation/order; original B3 uses P352 ordered_c","P406"),
        rec("Budget resolver",OUT/"src/P403_Budget_Controller.py","BudgetController and replay",
            "Reject complete gradient before exceeding remaining physical budget","P403/P409"),
        rec("D4 selector",p111/"src/select111.py","take",
            "Candidate-only P0 score + geometry MaxMin; deterministic stable ties","P111/P115/P116",
            lock["files"][str(p111/"src/select111.py")]),
        rec("Selector/evaluation input",p111/"src/metrics111.py","prepare",
            "Frozen geometry standardization, angle fingerprint, RMS distances","P111/P116",
            lock["files"][str(p111/"src/metrics111.py")]),
        rec("ALIGNN/NequIP evaluation",p111/"src/property111.py","main",
            "ALIGNN eform/gap proxy; P0 separate; historical outputs reused only on exact endpoint","P111/P116",
            lock["files"][str(p111/"src/property111.py")]),
        rec("CIF validity",p96/"src/geometry_constraints.py","Geometry acceptance",
            "Same checker behind historical endpoint and real replay","P15/P96"),
        rec("E3 matcher",p115/"src/analyze115.py","select and global grouping",
            "Archived within/cross-checkpoint groups, same target","P115/P116"),
        rec("StructureMatcher",EX/"P65_evaluation_reliability_audit/src/reference65.py","matcher and pair",
            "ltol=.2, stol=.3, angle_tol=5, primitive_cell, scale, no supercell; bidirectional","P65/P116"),
        rec("Geometric fingerprint",EX/"P38_token_level_diversity_attribution/src/geometry38.py","angular, profile, metric",
            "Fixed generated same-composition shape distances","P38/P116"),
        rec("ALIGNN identity",EX/"P76_bidirectional_structure_property_mattergpt/evaluators/alignn_runtime_identity.json",
            "eform and gap archive/config/weights hashes","Fixed Python model/evaluator lock; offline","P76/P116"),
        rec("Historical ALIGNN graph/input",EX/"P110_paired_free_completion/src/properties110.py","setup and job",
            "Same CPU graph for formation energy and gap","P110/P116"),
    ]
    for model in lock["models"]:
        rows.append(rec("MLE weight seed "+str(model["training_seed"]),model["path"],
                        "Fixed C0/C2 generation","step 2000, FP32","P93/P116",model["sha256"]))
    sources=[("P15",PROJECT/"p15_20261122/reports/P15_constraint_decoding_experiment.md"),
             ("P30",EX/"P30_constrained_curriculum/reports/P30_C2_algorithm_audit.md"),
             ("P111",p111/"README.md"),("P115",p115/"README.md"),
             ("P116",p116/"reports/P116_Generalization_Results.md"),
             ("P116 raw paired GPU",p116/"data/test/generated.json"),
             ("P116 evaluated pool",p116/"data/test/pools.json"),
             ("P116 E3",p116/"data/test/global_unique_ledger.csv"),
             ("P116 D4",p116/"data/test/selected_by_target_seed.csv"),
             ("P116 ALIGNN",p116/"data/test/evaluation/work/alignn/receipt.json"),
             ("P116 P0",p116/"data/test/evaluation/work/p0/receipt.json"),
             ("P116 endpoint index",p116/"data/test/endpoint_sha256.csv"),
             ("P370",p370/"P370_Claim_Evidence_Matrix.md"),
             ("P400",p400/"P400_Claim_Evidence_Matrix.md"),
             ("P406",p406/"P406_final_algorithm_and_thesis/P406_Claim_Evidence_Matrix.md")]
    rows.extend(rec(name,path,"Reference evidence","Archive read-only","Identity checked this run") for name,path in sources)
    table(phase/"P407_Frozen_Component_Registry.csv",rows)
    target=csvrows(phase/"P407_Target_Manifest.csv")
    test={r["target"] for r in target if r["phase"]=="formal"}
    pilot={r["target"] for r in target if r["phase"]=="pilot"}
    f400=read(p400/"manifests/b_new_holdout.json")
    f406=read(p406/"manifests/independent.json")
    p352=EX/"P348_P352_structure_aware_differentiation"
    f370=read(p352/"manifests/reserved64.json")
    def ids(src):
        return {r.get("id",r.get("case_id")) for r in src if r.get("id",r.get("case_id"))}
    def targetids(src):
        return {r.get("target",r.get("target_id")) for r in src if r.get("target",r.get("target_id"))}
    def comp(src):
        return {tuple(sorted(str(r["composition"]).replace(" ",",").split(","))) for r in src if r.get("composition")}
    formaljobs=read(OUT/"manifests/formal_jobs.json")
    def raw_ids(rows):
        return {row["raw_sha"] if row.get("raw_sha") else sha_literal(row["raw"])
                for row in rows if row.get("raw")}
    def sha_literal(value):
        from hashlib import sha256
        return sha256(value.encode()).hexdigest()
    comparisons=[
        ("P407 pilot","P408 formal","target",pilot,test),
        ("P116 original pilot","P408 formal","target",{r["target_id"] for r in read(p116/"manifests/pilot_targets.json")},test),
        ("P116 original test","P408 formal","target",{r["target"] for r in target},test),
        ("P370 reserved64","P400 held-out","exact raw SLICES",raw_ids(f370),raw_ids(f400)),
        ("P370 reserved64","P406 held-out","exact raw SLICES",raw_ids(f370),raw_ids(f406)),
        ("P370 reserved64","P408 formal","exact raw SLICES",raw_ids(f370),raw_ids(formaljobs)),
        ("P400 held-out","P406 held-out","candidate",ids(f400),ids(f406)),
        ("P400 held-out","P406 held-out","reduced composition",comp(f400),comp(f406)),
        ("P400 held-out","P408 formal","candidate",ids(f400),ids(formaljobs)),
        ("P406 held-out","P408 formal","candidate",ids(f406),ids(formaljobs)),
        ("P400 held-out","P408 formal","target",targetids(f400),test),
        ("P406 held-out","P408 formal","target",targetids(f406),test),
    ]
    overlap=[dict(left=a,right=b,unit=u,left_n=len(l),right_n=len(r),shared=len(l&r),
                  note="Historical comparison only; no pooled estimate") for a,b,u,l,r in comparisons]
    table(phase/"P407_Data_Overlap_Audit.csv",overlap)
    versions={}
    for pkg in ("numpy","scipy","torch","pymatgen","ase","nequip","matplotlib","gfnet","monty","numba","threadpoolctl"):
        try:versions[pkg]=md.version(pkg)
        except md.PackageNotFoundError: versions[pkg]="not installed as that package name"
    info=subprocess.run(("lscpu",),capture_output=True,text=True,check=True).stdout
    (phase/"P407_Environment_Manifest.md").write_text(
        "# 执行环境\n\nPython "+sys.version.split()[0]+"。当前 GPU 未访问。历史采样资产 H20，设备记录在 P116 租约。"
        "本轮单线程 CPU，亲和性详见 resources.json。NequIP CPU TorchScript S/L SHA 由 env.sh 验证。"
        "ALIGNN 使用历史独立 CPU 环境产出的预测。源码未在 Git checkout 内的项目文件，使用 SHA 精确标识。\n\n"
        + "\n".join(f"- {pkg} {value}" for pkg,value in versions.items())
        +"\n\n```text\n"+info+"```\n")
    print(" component rows",len(rows),"overlap",[(x["unit"],x.get("shared")) for x in overlap], flush=True)

if __name__=="__main__":
    main()
