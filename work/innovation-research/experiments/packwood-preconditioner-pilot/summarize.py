"""Report a paired P96 paper reproduction without excluding unsuccessful runs."""
import csv
import json
from pathlib import Path
import sys

root=Path(sys.argv[1])
lines=[]
exp_results={}
for folder,maxstep in (("paired","0.04 Å"),("matched-step","0.20 Å")):
    folder_path=root/folder
    with (folder_path/"results.csv").open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==36
    panel=json.loads((folder_path/"panel.json").read_bytes())
    assert len(panel["cases"])==12
    assert len({(r["case"],r["method"]) for r in rows})==36
    assert {r["case"] for r in rows}=={r["name"] for r in panel["cases"]}
    reference={r["case"]:r for r in rows if r["method"]=="frozen_BFGS"}
    for algorithm,label in (("frozen_BFGS","冻结 BFGS"),
                            ("plain_LBFGS_Armijo","普通 L-BFGS + Armijo"),
                            ("Packwood_Exp_LBFGS","Packwood Exp + L-BFGS")):
        sample=[r for r in rows if r["method"]==algorithm]
        assert len(sample)==12
        seconds=sum(float(r["seconds"]) for r in sample)
        evaluated=sum(int(r["force_calls"]) for r in sample)
        converged=sum(r["converged"]=="True" for r in sample)
        matches=sum(r["match_frozen_BFGS"]=="True" for r in sample)
        passed=sum(r["match_frozen_BFGS"]=="True" and r["converged"]=="True" for r in sample)
        fallback=sum(r["fallback"]=="True" for r in sample)
        failed=sum(bool(r.get("error")) for r in sample)
        lower=sum(bool(r.get("energy_eV_atom")) and bool(reference[r["case"]].get("energy_eV_atom"))
                  and float(r["energy_eV_atom"])<float(reference[r["case"]]["energy_eV_atom"])-.05
                  for r in sample)
        lines.append(f"|{maxstep}|{label}|{seconds:.2f}|{evaluated}|{converged}/12|{matches}/12|{passed}/12|{fallback}|{failed}|{lower}|")
        exp_results[(folder,algorithm)]=(seconds,evaluated,converged,matches,passed,fallback)
    print(folder,{name:exp_results[folder,name] for name in panel["methods"]})
first=json.loads((root/"paired/panel.json").read_bytes())
second=json.loads((root/"matched-step/panel.json").read_bytes())
assert first["cases"]==second["cases"]
numbers=[r["atoms"] for r in first["cases"]]
text=f"""# Packwood 指数预条件 L-BFGS 的 P96 对照

用论文作者提供的 ASE Exp 预条件器和 PreconLBFGS 实现，对 12 份实际 P96 精修入口做小规模配对复现。原论文可变晶胞的一个颇具代表性的示例是 106 个原子的 γ-Al₂O₃。此处样本为 {min(numbers)}–{max(numbers)} 个原子，来自同一开发队列的四个组成目标。[论文](https://doi.org/10.1063/1.4947024) · [ASE 源码](https://gitlab.com/ase/ase/-/blob/master/ase/optimize/precon/lbfgs.py)

使用相同的 OAM-S 权重、已经冻结预处理的起点、ExpCellFilter、0.2 的联合广义力阈值、100 步上限和相同塌缩保护。原本 BFGS 的默认步长上限为 0.20 Å。先比较 ASE L-BFGS 默认的 0.04 Å，再将两条 L-BFGS 臂的步长上限统一为 0.20 Å。方法执行顺序在三臂间轮换。墙钟从优化器初始化计至精修末态，包含真实势能调用、线搜索、预条件矩阵维护和可能发生的 FIRE 回退。力场调用次数按计算器重新求值计数。

|L-BFGS 步长上限|方法|精修总墙钟秒|势能调用|收敛|与冻结 BFGS 末态双向匹配|匹配且收敛|回退|错误|OAM-S 末态能量低超 0.05 eV/原子|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
"""+"\n".join(lines)+"""

匹配基准为冻结 BFGS 返回的末态。它自己的未收敛样本分开计数。能量列仅来自同一 OAM-S 势能，不能代替 D4 的性质及多样性验收。该面板只支持开发判断。记录未包含完整 P96 或 C2→D4 端到端性能。

[默认步长逐例结果](paired/results.csv) · [统一步长逐例结果](matched-step/results.csv) · [样本、权重与参数](matched-step/panel.json) · [运行代码](run.py)
"""
(root/"Paper_Reproduction_Readout.md").write_text(text)
