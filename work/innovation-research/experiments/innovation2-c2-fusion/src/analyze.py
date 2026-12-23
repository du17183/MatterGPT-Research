"""Check paired D4 endpoints and summarize the two GPU inference prototypes."""
from argparse import ArgumentParser
import importlib.util
import json
from pathlib import Path

WAVE=Path(__file__).resolve().parents[1]
RAW=WAVE/"raw"
P236=WAVE.parent/"innovation2-236-fixed"
spec=importlib.util.spec_from_file_location("cold_comparison",P236/"src/audit.py")
fixed_audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixed_audit)


def read(path):
    return json.loads(path.read_bytes())


def decode_time(run):
    gen=run.with_name(run.name+"-generate")
    info=read(gen/"results.json")
    entries=info["measurements"]
    return dict(device_s=sum(x["wall_s"] for x in entries),
                cuda_capture_s=sum(x["capture_s"] for x in entries),
                forwards=sum(x["launches"] for x in entries))


def main():
    config=read(WAVE/"config/pilot.json")
    mask=read(RAW/"mask-check.json")
    blocks={}
    for group,case in config["cohorts"].items():
        paths={arm:RAW/f"fusion-{group}-{arm}" for arm in case["order"]}
        if not all((p/"startup_schedule.json").is_file() and (p/"runtime.json").is_file() for p in paths.values()):
            continue
        labels=read(WAVE/"config"/f"roster-{group}.json")
        for arm,p in paths.items():
            for i,r in enumerate(labels):
                entries=read(p/f"pool_{i:03d}"/"queue.json")
                assert len(entries)==3 and all(x["seed"]==case["weights"] and x["sampling_seed"]==case["seed"]+i
                    and x["target_id"]==r["structure_group"] for x in entries),(arm,group,i)
        pair=fixed_audit.compare_block(paths,"fused",config["targets_per_block"],3,10)
        pair["gpu"]={arm:decode_time(path) for arm,path in paths.items()}
        pair["stages"]={arm:fixed_audit.timeline(path) for arm,path in paths.items()}
        blocks[group]=pair
    complete=len(blocks)==len(config["cohorts"])
    out=dict(complete=complete,passes=complete and all(b["passes"] for b in blocks.values()), blocks=blocks)
    if blocks:
        totals={}
        for arm in ("fixed","fused"):
            totals[arm]=dict(end_s=sum(b["arms"][arm]["total_s"] for b in blocks.values()),
                    reasonable_unique=sum(b["arms"][arm]["reasonable_unique"] for b in blocks.values()),
                    resident_decode_s=sum(b["gpu"][arm]["device_s"] for b in blocks.values()))
        out["totals"]=totals
    (RAW/"fusion-audit.json").write_text(json.dumps(out,indent=2)+"\n")
    lines=["# C2 掩码融合和 Transformer 注意力筛查", "",
        "本轮在第 236 项固定调度独立复验后启动。C2 保持同一语法、浮点采样与随机带，在线链路继续用冻结 B3。"
        "CUDA 图中的词元掩码由多个张量算子改为单个 Triton 内核。该内核按每个候选的边阶段、覆盖及剩余预算直接写出原词表掩码。"
        "只比较相同共享调度和独立原生校验下的稠密 PyTorch 参考。相关研究提供了算子融合与短查询注意力的比较背景。"
        " [XGrammar](https://arxiv.org/abs/2411.15100) · [FlashInfer](https://arxiv.org/abs/2501.01005)", "",
        "## 掩码与完整交付", "",
        f"{mask['checks']} 个固定规则状态的布尔掩码完全一致。在 RTX 4090 的三行 CUDA Graph 微基准中，"
        f"掩码单次调用由 {mask['baseline_gpu_us']:.2f} 微秒缩短到 {mask['fused_gpu_us']:.2f} 微秒。"
        f"首次编译与首次调用合计观测为 {mask['first_use_s']:.2f} 秒。整链对照使用已编译内核的驱动缓存，"
        "每臂的模型、解析进程、CUDA Graph 和 B3 仍冷启动。", "",
        "| 区组 | 原掩码 GPU 生成 s | 融合 GPU 生成 s | 原掩码至 D4 s | 融合至 D4 s | 融合相对吞吐 | 输出一致 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    for group,d in blocks.items():
        a,b=(d["arms"][x] for x in ("fixed","fused"))
        x,y=(d["gpu"][x]["device_s"] for x in ("fixed","fused"))
        change=d["changes_pct"]["fixed"]
        gain=f"{change:+.2f}%" if change is not None else "不可计算"
        lines.append(f"| {group.upper()} | {x:.3f} | {y:.3f} | {a['total_s']:.2f} | {b['total_s']:.2f} | {gain} | "
                     f"{'是' if d['parity_ok'] else '否'} |")
    if complete:
        a,b=(out["totals"][x] for x in ("fixed","fused"))
        saving=100*(1-b["resident_decode_s"]/a["resident_decode_s"])
        throughput=100*(b["reasonable_unique"]/b["end_s"]/(a["reasonable_unique"]/a["end_s"])-1)
        outcome="通过本轮 pilot 门槛" if out["passes"] else "未通过本轮 pilot 门槛"
        lines.extend(["",f"24 个新组成、三份权重共进行每臂 72 条配对请求。纯 GPU 生成累计用时变化 "
                       f"{-saving:+.2f}%，合并端到端吞吐变化 {throughput:+.2f}%。{outcome}。"])
    attention=RAW/"attention-probe.json"
    if attention.is_file():
        a=read(attention)
        lines.extend(["","## 短上下文 Transformer 注意力","",
                      "比较原 FP32 SDPA 和融合单查询算子。输入采用冻结模型的 2 个分支、3 条候选、8 个头、每头 64 维，"
                      "缓存上限为 112、222 与 416。合成张量上的数值误差仅验证算子精度。",
                      " [Flash-Decoding](https://pytorch.org/blog/flash-decoding/)","",
                      "| 上限 | 原算子 μs | 原型 μs | 最大绝对误差 |","| ---: | ---: | ---: | ---: |"])
        for x in a["blocks"]:
            lines.append(f"| {x['capacity']} | {x['reference_us']:.2f} | {x['prototype_us']:.2f} | {x['max_abs_error']:.2e} |")
        lines.extend(["","原型当前仅做算子筛查。"])
    lines.extend(["","[整链配对收据](../raw/fusion-audit.json) · [掩码逐状态核验](../raw/mask-check.json) · [组成封存](../config/external-seal.json)",""])
    (WAVE/"reports/decoder-prototypes.md").write_text("\n".join(lines))
    for g,b in blocks.items():
        print(g,b["parity_ok"],b["passes"],b["changes_pct"],b["gpu"])


if __name__=="__main__":
    p=ArgumentParser()
    p.parse_args()
    main()
