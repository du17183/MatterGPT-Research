"""Index every numbered display, its data, origin text, and manuscript page."""
import csv
import re
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/"evidence"
DOC=ROOT/"manuscript"
DATA=E/"data"

def hash_(p): return sha256(p.read_bytes()).hexdigest()

def write(p,data):
    with p.open("w",newline="") as stream:
        r=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator="\n")
        r.writeheader()
        r.writerows(data)

def path(p): return str(p.relative_to(ROOT))

def rows(p):
    with p.open(newline="") as stream:
        return list(csv.DictReader(stream))

fmap = {
 "fig:c2-flow":("c2_flow","method_diagrams.csv","C01","推理机制流程；列出执行步骤与状态反馈"),
 "fig:c2-effect":("c2_effect","c2_external.csv","C03,C04","全部128目标、A/B各64；配对95%区间"),
 "fig:b3-flow":("b3_flow","method_diagrams.csv","B01,B05","保序计算与完整FG预算事务"),
 "fig:b3-effect":("b3_effect","b3_comparison.csv","B03","同58组成的两种协议；总时长比及配对区间"),
 "fig:system-flow":("system_flow","method_diagrams.csv","S01,P01","生成、重建、性质评估与选择的接口"),
 "fig:system-replay":("system_replay","system_replay.csv","S05","四臂×三预算档；条件于固定资源重放"),
}
tmap = {
 "tab:related-decoding":("inline","related_decoding.csv","C01","通用语法约束与晶体内容状态；出处见对应章节与引文"),
 "tab:related-numeric":("inline","related_numeric.csv","B01,B02","冻结数值合同与可复现归约的比较"),
 "tab:b3-parameters":("inline","b3_geometry_parameters.csv","B01","P96 冻结变量与坐标参数来源"),
 "tab:b3-objective-parameters":("inline","b3_objective_parameters.csv","B01","P96 冻结目标系数、长度参数及索引来源"),
 "tab:c2-legal":("inline","c2_legal.csv","C01","从冻结掩码阈值归纳"),
 "tab:c2-ablation":("c2_ablation","c2_ablation.csv","C02","六臂的五个预设配对对照"),
 "tab:c2-external":("c2_external","c2_external.csv","C03,C04","全体和两层分组"),
 "tab:b3-account":("inline","b3_account.csv","B01,B05","原生/严格两个计数合同的账项定义"),
 "tab:b3-budget":("b3_budget","b3_budget.csv","B05","当前表限同一15,000点见证；另有低预算与maxiter"),
 "tab:b3-consistency":("b3_comparison","b3_comparison.csv","B03,B04","在 51 个可比较端点上统计一致性"),
 "tab:b3-results":("b3_timing","b3_comparison.csv","B03,B04","原串行、普通NumPy、反序、B3；其余选配在数据源"),
 "tab:environment":("system_environment","system_environment.csv","R01,S01","原冻结运行环境；缺项明确标注"),
 "tab:system-result":("system_four","system_four_arms.csv","S01,S02,S03,S04","每臂768请求和288槽，列出结构与代理质量"),
 "tab:system-efficiency":("system_efficiency","system_four_arms.csv;system_paired_effects.csv","S02,S05","候选固定的时间变化与固定资源重放吞吐"),
 "tab:system-budget":("system_budget","system_replay.csv;system_paired_effects.csv","S05","四臂成对预算与A3−A0主差值"),
 "tab:limitations":("explorations","explorations.csv","S07,S08,S09","只展示与主研究叙事有关的历史阶段"),
}
metadata={
 "tab:b3-parameters":[
     "repositories/SLICES-v4.0.2/src/slices/core.py",
     "experiments/P401_P406_ordered_fp64_algorithm_refinement/src/kernel.py",
 ],
 "tab:environment":[
     "experiments/P407_P410_final_system_integration_and_thesis_freeze/P407_evidence_audit_and_protocol/P407_Environment_Manifest.md",
     "experiments/P407_P410_final_system_integration_and_thesis_freeze/manifests/resources.json",
     "experiments/P443_P445_final_repository_audit/P444_Environment_Manifest.md",
 ],
 "tab:limitations":[
     "experiments/P376_P380_m01_two_step_marginal_supervision/P380_GO_STOP_Decision.md",
     "experiments/P381_P386_workload_aware_heterogeneous_scheduling/P386_GO_STOP_Decision.md",
     "experiments/P411_P415_B3_adaptive_D4_joint_optimization/P415_final_contribution_decision/P415_GO_STOP_Decision.md",
     "experiments/P438_P442_b3_execution_optimization/P442_GO_STOP_Decision.md",
 ],
}
claims={r["claim_id"]:r for r in rows(E/"Thesis_Claim_Evidence_Matrix.csv")}

def quote_claim(ids):
    return " | ".join(claims[c]["source_csv_or_evidence"] for c in ids.split(","))

def definitions(body,name):
    cells=[]
    for line in body.splitlines():
        if " & " not in line or not line.rstrip().endswith(r"\\"):
            continue
        cells.append(line.rstrip()[:-2].strip().split(" & "))
    assert len(cells)>1
    header = cells[0]
    write(DATA/name,[dict(zip(header,line,strict=True)) for line in cells[1:]])

def make():
    nums={}
    for m in re.finditer(r"\\newlabel\{([^}]+)\}\{\{([^}]+)\}\{([^}]+)\}",(ROOT/"validation/typeset.aux").read_text().replace("{}","")):
        nums[m[1]]=(m[2],m[3])
    f_index,t_index=[],[]
    for chapter in sorted((DOC/"chapters").glob("*.tex")):
        s=chapter.read_text()
        for r in re.finditer(r"\\begin\{(table|figure)\}[\s\S]*?\\bicaption\{([^{}]+)\}\{([^{}]+)\}[\s\S]*?\\label\{([^{}]+)\}([\s\S]*?)\\end\{\1\}",s):
            kind,cn,en,label,body=r.groups()
            num,page=nums[label]
            if kind=="table":
                name,data,ids,notes=tmap[label]
                p=chapter if name=="inline" else DOC/"tables"/(name+".tex")
                if name=="inline" or label in metadata:
                    definitions(body if name=="inline" else p.read_text(), data)
                files=[DATA/part for part in data.split(";")]
                sargs = metadata.get(label,[])
                t_index.append(dict(number=num,page=page,table=label,title_zh=cn,title_en=en,tex=path(p),
                    data_paths="; ".join(map(path,files)),data_hashes="; ".join(map(hash_,files)),claims=ids,
                    originals="; ".join(sargs) if sargs else quote_claim(ids),
                    display_generator="tools/render_tables.py" if name!="inline" else path(chapter),
                    note=notes))
            else:
                name,data,ids,notes=fmap[label]
                f=DOC/"figures"/(name+".pdf")
                fp=DATA/data
                f_index.append(dict(number=num,page=page,figure=label,title_zh=cn,title_en=en,pdf=path(f),pdf_sha256=hash_(f),
                    data_path=path(fp),data_sha256=hash_(fp),script="tools/render_figures.py",claims=ids,
                    originals=quote_claim(ids),note=notes))
    assert (len(f_index),len(t_index))==(6,16),(len(f_index),len(t_index))
    write(E/"R2_Figure_Index.csv",f_index)
    write(E/"R2_Table_Index.csv",t_index)
    print("Displays audited", len(f_index),len(t_index))

if __name__=="__main__":
    make()
