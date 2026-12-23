"""Render coverage with separate enumeration, file bytes, and manual-audit denominators."""
from pathlib import Path
import json

R = Path(__file__).resolve().parents[1]
a = json.loads((R / "evidence/final_inventory.json").read_text())
b = json.loads((R / "evidence/coverage.json").read_text())
files = a["file_classes"]
live = sum(n for k, n in files.items() if k not in {"opaque_dependency_or_link", "sealed"})
opened = files.get("full", 0) + files.get("preview", 0)
out_of = a["roots_by_scope"]["project_experiment"]
sealed = files.get("sealed", 0)
errors = files.get("unreadable", 0)
mode = a["scan_mode"]
text = a["text_file_classes"]
text_total = sum(n for k,n in text.items() if k not in {"opaque_dependency_or_link", "sealed"})
counter = "、".join(f"{c} {n:,}" for c, n in sorted(b["categories"].items()))


def ratio(n, d):
    return f"{n / d * 100:.2f}%" if d else "未定义"


p = f"""# P371 覆盖分母

【已直接核查】研究根目录下实际存在的 **{out_of}/{out_of}** 个项目实验根路径完成清点。另覆盖 {a["roots_by_scope"].get("project_support", 0)} 个项目资产根、{a["roots_by_scope"].get("external_historical", 0)} 个独立历史实验根及 {a["roots_by_scope"].get("external_baseline", 0)} 个早期基线根。合计 **{a["roots"]}/{a["roots"]}**，共枚举 **{a["directories_visited"]:,}** 个实际目录。其中文件级常规扫描 {mode.get("regular", 0)} 个根，生成侧车做限量读取的目录覆盖扫描 {mode.get("bounded", 0)} 个根。新增目的目录自身不计入历史。

**枚举、读取及人工复核分别计数。**

| 指标 | 计数与覆盖率 | 口径 |
|---|---:|---|
| 范围内枚举记录 | {live:,}/{live:,}（100%） | 开放范围内的文件/链接记录及不可读记录，封存和不透明子树入口 {sealed + files.get("opaque_dependency_or_link", 0):,} 个另列，内部对象数量不推测。 |
| 内容完整读取 | {files.get("full", 0):,}/{live:,}（{ratio(files.get("full", 0),live)}） | 在枚举分母上计。完成读取并计算内容 SHA，不表示人工核对。 |
| 内容完整或预览 | {opened:,}/{live:,}（{ratio(opened,live)}） | 含有限结构抽样，累计读 {a["content_bytes_read"]:,} 字节。预览不能提供全文件摘要。 |
| 文本/源码内容完整读取 | {text.get("full", 0):,}/{text_total:,}（{ratio(text.get("full", 0),text_total)}） | 文本、源文件及结构化文本的单独分母，排除已封存对象。 |
| 明确不可读 | {errors:,}/{live:,}（{ratio(errors,live)}） | 调用遇到异常，尝试过读取或列举。仅登记路径、仅元数据和封存不计系统错误。 |
| 其他读取深度 | metadata {files.get("metadata", 0):,}，path_only {files.get("path_only", 0):,}，symlink_metadata {files.get("symlink_metadata",0):,} | path_only 表示高重复生成侧车目录枚举得到，未取载荷与 stat。Checkpoint 作为重点元数据记录并单独选择样本校验。 |
| 原始账本级专项复核 | 4/{out_of}（{ratio(4,out_of)}） | 分母为项目实验根，分子仅 P45/P86/P88/P89。另有 35 个代表性算法身份核对（含一条外部 Fixed-K2），人工文件级全查比例不可由该计数推出。 |

依据目录名明确观察到 **{a["stage_labels_observed"]}/371** 个 P 编号。区间命名、早期无编号目录和聚合阶段使它不能当作实验完成率。目录视图含 {b["directories"]:,} 个按阶段、根路径或算法标识识别出来的记录，逐行给出可定位出处、缺项和 mtime。每个编号的字面映射和全部底层路径已保留。

状态复查共 **{b["raw_verdict_rows"]:,}** 条裁决/提及（{counter}），其中账本含 **{b["untested_rows"]:,}** 条尚未运行、阻塞或预算有限的提及。一个方向有多个提及或阶段是正常现象。分类属于取证索引，只有人工带假设、强基线及证据范围的 G 才能解释为该合同充分停止。本轮核定 {len(b.get("scoped_G",[]))} 个此类合同，重复裁决引用单独登记。

[P371 实际目录表](P371_All_Experiment_Directories.csv) · [字面阶段映射](P371_Phase_Name_Coverage.csv) · [逐文件](P371_File_Audit_Manifest.csv) · [访问协议与范围](P371_Audit_Gaps.md) · [可机读分母](evidence/final_inventory.json)
"""
(R / "P371_Coverage_Report.md").write_text(p)
print(f"{out_of} experiment roots, {live} file-level scoped records, {opened} opened, {errors} unreadable")
