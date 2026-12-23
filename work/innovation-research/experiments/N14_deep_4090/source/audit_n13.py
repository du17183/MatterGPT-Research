"""Check the existing N13 mismatch without using it as new training evidence."""
from pathlib import Path
import csv
import json
import sys
import numpy as np
from pymatgen.core import Structure
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

e,prior=map(Path,sys.argv[1:])
target="ext-mc3d-4894fc23-f636-4cb1-91c3-386f48d06726"
root=e/"audit/n13_rerun"
scope={}
input_case=json.loads((e/"audit/N13_diagnostic_case.local.json").read_text())[0]
proxy={r["arm"]:r for r in csv.DictReader((prior/"confirmation/External_Proxy_Pairs.csv").open())
       if r["case"]==target}
matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
loose=StructureMatcher(ltol=.3,stol=.45,angle_tol=8,primitive_cell=True,scale=True,attempt_supercell=False)
def values(s):
    mat=s.distance_matrix
    return dict(lattice_abc=list(s.lattice.abc),lattice_angles=list(s.lattice.angles),volume=s.volume,
                min_dist=float(mat[np.triu_indices(len(s),1)].min()),
                sg=SpacegroupAnalyzer(s,symprec=.08).get_space_group_symbol())
base_x=None
for arm in ("b3","trf_jac","guarded"):
    run=root/f"c000-{arm}"
    r=json.loads((run/"receipt.json").read_text())
    raw=r["result"]
    t=r["stages"][0]
    d=np.load(run/"optimizer_parameters_0.npz")
    before=Structure.from_dict(json.loads((run/"before_relax.json").read_text()))
    after=Structure.from_file(raw["cif"])
    if arm=="b3":
        base_x=d["x0"]
        B=before
        A=after
    assert np.array_equal(base_x,d["x0"])
    scope[arm]=dict(initial_identical_to_B3=True,initial_f=t["initial_objective"],optimizer_f=t["f_end"],
                    x_difference_norm=None if arm=="b3" else float(np.linalg.norm(d["x"]-end_point)),
                    native_topology_certificate=raw["graph_cert_sha256"],relax_converged=raw["diagnostics"].get("relax_converged"),
                    b3_match_before=bool(matcher.fit(B,before) and matcher.fit(before,B)),
                    b3_match_after=bool(matcher.fit(A,after) and matcher.fit(after,A)),
                    loose_match_after=bool(loose.fit(A,after) and loose.fit(after,A)),
                    pre=values(before),post=values(after),proxy=proxy.get(arm,{}))
    if arm=="b3":
        end_point=d["x"]
(e/"audit/N13_Mismatch_Diagnostics.json").write_text(json.dumps(scope,indent=2)+"\n")
rows=[]
for arm,z in scope.items():
    rows.append(f"| {arm} | {z['optimizer_f']:.8f} | {z['b3_match_before']} | {z['b3_match_after']} | {z['loose_match_after']} | {z['post']['volume']:.4f} | {z['post']['min_dist']:.4f} | {z['post']['sg']} | {z['relax_converged']} |")
p=scope["trf_jac"]["proxy"]
s=scope["guarded"]["proxy"]
report=f"""# N13 晶体端点差异专项

对象为 {target}，约分组成为 {input_case['composition']}。本轮单独重演这个历史异常以定位来源。三臂的输入、初值、GFN-FF 和拓扑证书相同，证书为 {scope['b3']['native_topology_certificate']}。运行使用旧版精修及双向 StructureMatcher，标准参数 ltol=.2、stol=.3、angle_tol=5。放宽测试采用 .3、.45、8，仅用于诊断。

| 方案 | 原目标 | 精修前与 B3 匹配 | 精修后匹配 | 放宽匹配 | 精修后体积 Å³ | 最短异原子对距离 Å | 空间群 | 精修收敛 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
"""+ "\n".join(rows)+f"""

冻结代理中，直接 TRF 的 ALIGNN 形成能差为 {float(p['diff_ALIGNN_eform_eV_per_atom']):+.4f} eV/原子，带隙差为 {float(p['diff_ALIGNN_gap_eV']):+.4f} eV。分支版对应 {float(s['diff_ALIGNN_eform_eV_per_atom']):+.4f} 和 {float(s['diff_ALIGNN_gap_eV']):+.4f} eV。该案例三臂得到可接受几何，原目标极接近。仅凭原标量目标无法证明精修后结构等价。保留原匹配护栏。坐标、初始和终点参数及精修前后晶胞均有记录。历史案例仅作已知失败机制审计，未进入本轮训练或最终外部队列。

[精修参数与结构指标](audit/N13_Mismatch_Diagnostics.json) · [作业证据](audit/n13_rerun)
"""
(e/"N13_Structure_Mismatch_Analysis.md").write_text(report)
