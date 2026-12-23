"""Render audit table from the archived GPU metrics."""
from periodic import ROOT,read


def main():
    out=read(ROOT/"raw/w41e-evaluation.json")
    before=read(ROOT/"raw/train-start.json")
    trained=read(ROOT/"raw/train-result.json")
    title=dict(random="随机边",frequency="高频周期边",mattergpt="冻结 MatterGPT 局部重生成",editor="Graph Edit Transformer")
    def rate(num,den):
        return f"{num}/{den}（{100*num/den:.2f}%）"
    lines=[
        "# W41-E RTX 4090 小规模训练与独立测试",
        "",
        f"基础统计放行 **{out['gate']}**。单张 {before['device']}，只训练新增 {before['parameters']:,} 个参数，BF16 autocast，FP32 参数、损失与优化器。{trained['epochs']} 轮共 {trained['epochs']*before['examples_train']:,} 条训练样本访问，实测训练 {trained['train_seconds']:.2f} 秒，Torch 峰值分配 {trained['peak_gpu_allocated_bytes']/2**20:.1f} MiB，峰值保留 {trained['best']['peak_gpu_reserved_bytes']/2**20:.1f} MiB。按独立验证集 T1/T3 宏平均完整边准确率取第 {out['selected_epoch']} 轮，未使用 W41-F 封存数据调参或挑选。",
        "",
        "## 人工掩码和扰动测试",
        "",
        "| 方法 | T1 完整边 | T1 端点对 | T1 平移 | T3 完整边 | T3 端点对 | T3 平移 | C2 / 原生合法（两任务合计） |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k,r in out["results"]["synthetic"].items():
        values=[rate(r[f"{metric}_{task}"],r[f"n_{task}"]) for task in (1,3)
                for metric in ("edge","endpoints","translation")]
        values.append(f"{r['c2_1']+r['c2_3']} / {r['native_1']+r['native_3']}，共 {r['n_1']+r['n_3']} 次")
        lines.append("| "+" | ".join((title[k],*values))+" |")
    lines+=["","T1/T3 都超过随机和高频边对照，但真实结构恢复是独立问题。冻结 MatterGPT 三个动作的 C2 贪心重生成在两个任务均有约 55% 的完整边恢复。它保留从真实输入取到的序列前缀，可利用原序列局部顺序，无法看后缀，也不读 T3 污染边。编辑器看可见图和 T3 污染边，输入排除靶位的序列位置与真实边。原 MatterGPT 可能见过 D20000 中这些组成和结构，精确的全量历史预训练重合 UNKNOWN。这是强运行对照，不能把差距完全归因于架构。",
            "","## 真实冻结生成图上的一次编辑","",
            "| 方法 | C2 通过 | 原生通过 | 规范图改变 | 候选池内规范图重复 | 局部推理均值（ms/次） |",
            "|---|---:|---:|---:|---:|---:|"]
    for k,r in out["results"]["real"].items():
        values=[str(r[s]) for s in ("c2_1","native_1","changed_1","normalized_duplicate_count")]
        lines.append("| "+" | ".join((title[k],*values,f"{1000*r['proposal_inference_seconds']/r['n_1']:.3f}"))+" |")
    lines+=["","每组 850 次。真实图不设正确替换边标签，故完整边准确率为 UNKNOWN。规范图重复按原生成池统计，分母为各方法原生通过的输出。随机几乎总能得到另一图键，说明图键与合法率不足以度量三维质量。局部推理为热态收据，编辑器包含一批模型与取回输出，但该微测不包括模型冷启动、构图、冻结校验和 B3。端到端评估另行计时。",
            "","[训练曲线](../raw/train-curves.json) · [完整对照统计](../raw/w41e-evaluation.json) · [所选 checkpoint](../data/editor-best.pt) · [训练锁定配置](../config/protocol.json)"]
    (ROOT/"reports/W41E_Training_Report.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    main()
