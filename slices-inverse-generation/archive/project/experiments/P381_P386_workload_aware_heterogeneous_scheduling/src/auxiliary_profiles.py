"""Dataset-specific correlations where the historical exact measurements exist."""
from collections import defaultdict
from math import isfinite
from statistics import mean
from scipy.stats import spearmanr,pearsonr

from common_s01 import EX,PR,csvrows,csvwrite

p=EX/"P353_P357_gfnff_nequip_optimization/P357_independent_confirmation"
g=csvrows(p/"P357_GFNFF_Profile.csv")
ref=csvrows(p/"P357_NequIP_Profile.csv")
q=csvrows(EX/"P348_P352_structure_aware_differentiation/P352_independent_confirmation/P352_Optimization_Variable_Manifest.csv")
n=csvrows(PR/"P381_Task_Manifest.csv")


def add(rows,data,feature,target,source):
    if len(data)<3:
        return
    x,y=zip(*data)
    rows.append(dict(feature=feature,stage=target,n=len(data),spearman=spearmanr(x,y).statistic,
                     pearson=pearsonr(x,y).statistic,source=source))


def main():
    rows=[]
    actual=[r for r in g if r.get("exported_angles") and int(float(r["native_init_calls"] or 0))>0]
    for label in ("native_init_parameters_s","gfn_build_s","target_assemble_exclusive_s"):
        add(rows,[(float(r["exported_angles"]),float(r[label])) for r in actual if r[label]],
            "actual_exported_angles",label,"P357 own GFN cohort")
    per_case=defaultdict(list)
    for r in ref:
        if r["model_ns"]:
            per_case[r["case_id"]].append(float(r["model_ns"])/1e9)
    for k in ("n","m"):
        add(rows,[(float(r[k]),mean(per_case[r["case_id"]])) for r in g if r["case_id"] in per_case],
            k,"mean_sampled_model_forward_s","P357 geometry samples, collapsed by case")
    dims={r["case_id"]:float(r["d"]) for r in q}
    add(rows,[(dims[r["case_id"]],float(r["solve"])) for r in n if r["case_id"] in dims and r["cohort"]=="development" and r["solve"]],
        "actual_optimizer_d","P370 optim wall","Exact-case P352 historical dimension to P370 dev")
    csvwrite(PR/"P381_auxiliary_profile_correlations.csv",rows)
    s="\n".join(f"| {r['feature']} | {r['stage']} | {r['n']} | {r['spearman']:.3f} | {r['source']} |" for r in rows)
    p=PR/"P381_P96_Cost_Analysis.md"
    with p.open("a") as f:
        f.write(f"""

## 另有原生细粒度计时的队列

以下结果使用实际导出角键数或 P352 的实际维度字段。P357 的阶段计时和模型调用只在其自身队列关联，保持与 P370 训练/测试预测分开，未将这些字段倒灌给 S01 在线初始特征。

| 特征 | 实际响应 | n | Spearman | 来源 |
|---|---|---:|---:|---|
{s}

NequIP 被记录的首次、中间、末次观测按结构合并后求相关。晶体原子数和周期商图边数均不等于 NequIP 半径邻居数，后者在这些行未直接记录。P342 独立比较本身标记 NOT_RUN，公开结果没有相应时间列。
""")
    print(rows)


if __name__=="__main__":
    main()
