"""Compare the transplanted short-attention operator through the real D4 endpoint."""
import importlib.util
import json
from pathlib import Path

WAVE=Path(__file__).resolve().parents[1]
RAW=WAVE/"raw"
P236=WAVE.parent/"innovation2-236-fixed"
spec=importlib.util.spec_from_file_location("fixed_audit",P236/"src/audit.py")
fixed=importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixed)


def read(path):
    return json.loads(path.read_bytes())


def main():
    cfg=read(WAVE/"config/pilot.json")
    result={}
    for group,case in cfg["cohorts"].items():
        paths={arm:RAW/f"attention-{group}-{arm}" for arm in case["order"]}
        if not all((p/"runtime.json").is_file() and (p/"startup_schedule.json").is_file() for p in paths.values()):
            continue
        roster=read(WAVE/"config"/f"roster-{group}.json")
        for path in paths.values():
            for i,v in enumerate(roster):
                queue=read(path/f"pool_{i:03d}"/"queue.json")
                assert len(queue)==3 and all(r["target_id"]==v["structure_group"] and
                r["sampling_seed"]==case["seed"]+i and r["seed"]==case["weights"] for r in queue)
        record=fixed.compare_block(paths,"fused",cfg["targets_per_block"],3,10)
        record["gpu_seconds"]={}
        record["component_clocks"]={}
        for arm,path in paths.items():
            generation=read(path.with_name(path.name+"-generate")/"results.json")["measurements"]
            record["gpu_seconds"][arm]=sum(p["wall_s"] for p in generation)
            record["component_clocks"][arm]=fixed.timeline(path)
        result[group]=record
    done=len(result)==len(cfg["cohorts"])
    status=dict(complete=done,passes=done and all(r["passes"] for r in result.values()),blocks=result)
    totals={}
    for arm in ("fixed","fused"):
        totals[arm]=dict(geometry_through_d4_s=sum(v["arms"][arm]["total_s"] for v in result.values()),
                         gpu_decode_s=sum(v["gpu_seconds"][arm] for v in result.values()),
                         reasonable_unique=sum(v["arms"][arm]["reasonable_unique"] for v in result.values()))
    status["totals"]=totals
    (RAW/"attention-audit.json").write_text(json.dumps(status,indent=2)+"\n")
    lines=["# 短上下文 FP32 注意力的 MatterGPT 在线验证","",
           "保留 C2 语法、Top-K/Top-P、FP64 抽样随机带、原生校验、固定共享派工和 B3。"
           "替换 Transformer 单步的 SDPA，Triton 内核直接读取冻结 KV 张量的跨步间隔。"
           "位置掩码涵盖 CUDA Graph 使用的缓存上限 112、222、416，保留 IEEE FP32。"
           "内核更换会改变浮点归约顺序，因此必须检查实际词元、原生解析和 D4。"
           "整链使用算子预热所得编译缓存，模型、KV 缓存、CUDA Graph、工作进程仍从冷启动开始。", "",
           "[短上下文掩码与跨步检查](../raw/attention-preflight.json) · [来源思路](https://pytorch.org/blog/flash-decoding/)","",
           "| 区组 | 标准 GPU 生成 s | 原型 GPU 生成 s | 标准至 D4 s | 原型至 D4 s | 相对吞吐 | 逐请求一致 |",
           "| --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    for group,b in result.items():
        a,c=[b["arms"][x]["total_s"] for x in ("fixed","fused")]
        x,y=[b["gpu_seconds"][x] for x in ("fixed","fused")]
        gain=b["changes_pct"]["fixed"]
        change=f"{gain:+.2f}%" if gain is not None else "不可计算"
        state="是" if b["parity_ok"] else "否"
        lines.append(f"| {group.upper()} | {x:.3f} | {y:.3f} | {a:.2f} | {c:.2f} | {change} | {state} |")
        print(group,"parity",b["parity_ok"],"passes",b["passes"],"GPU",(x,y),"D4",(a,c),"gain",change)
    if done:
        a,b=[totals[x] for x in ("fixed","fused")]
        d=100*(b["gpu_decode_s"]/a["gpu_decode_s"]-1)
        gain=100*(b["reasonable_unique"]/b["geometry_through_d4_s"]/
                  (a["reasonable_unique"]/a["geometry_through_d4_s"])-1)
        verdict="通过本轮门槛" if status["passes"] else "未通过本轮门槛"
        lines.extend(["",f"24 个独立新组成、三份权重，每臂 72 个请求。GPU 生成累计耗时变化 {d:+.2f}%，"
            f"合并端到端吞吐变化 {gain:+.2f}%，{verdict}。"])
    lines.extend(["","[独立组成封存](../config/external-seal.json) · [完整配对审计](../raw/attention-audit.json)",""])
    (WAVE/"reports/attention-online.md").write_text("\n".join(lines))


if __name__=="__main__":
    main()
