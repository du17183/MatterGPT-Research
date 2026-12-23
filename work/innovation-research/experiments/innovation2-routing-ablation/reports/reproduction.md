# 固定共享快版及因素消融复现

在恢复工作区根目录执行。实验保持 RTX 4090 独占，所有方法使用同一个固定共享调度、独立原生校验和 P96/B3。按封存轮转顺序串行开始冷进程。合理唯一 CIF/min 的分母从进程启动一直计到最后一个 D4 交付，算入未选中的候选提议。

```bash
exp="$PWD/work/innovation-research/experiments/innovation2-routing-ablation"
python3 -B "$exp/src/run_plan.py" ablation.json ablation
python3 -B "$exp/src/run_plan.py" independent.json independent
python3 -B "$exp/src/audit.py" ablation
python3 -B "$exp/src/audit.py" independent
python3 -B "$exp/src/check_c2.py" ablation --require-full
python3 -B "$exp/src/check_c2.py" independent --arm s1n3 --require-full
python3 -B "$exp/src/check_c2.py" independent --arm s1n6g1 --require-full
python3 -B "$exp/src/check_c2.py" independent --arm latency --require-full
python3 -B "$exp/src/report.py"
```

s 指 GPU 同前缀分层。n3、n6 指候选提议预算。g 指在原生有效性和周期秩排序后使用严格周期图键消除重复。native6 只使用原生检查选择三个入 B3 的候选。latency 以既往 721 条 B3 收据训练的小型模型，在同等级别中优先挑选估计处理较快的候选，完整保留每条提议的原先随机带。

原方案与成本排序版、启用与关闭周期图去重的配对臂均验证使用完全相同的候选提议。额外的仅前缀分层方案 s1n3 在首个消融组完成、任何独立组开始前加入。两份配置和各自哈希均保留。

[消融与独立确认](routing-ablation.md) · [完整封存](../config/SEALED_SHA256SUMS)
