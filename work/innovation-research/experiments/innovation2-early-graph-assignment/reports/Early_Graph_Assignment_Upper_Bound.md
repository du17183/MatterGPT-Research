# 提前按部分周期图等价类分叉的 CPU 上界

**STOP。** Q01 的原六候选池 Oracle 为 **165** 份，端点和位移匹配的乐观上界为 **169** 份。**四份纯生成增量等于 2.42%**，低于 5% 的放行条件。旧 A3 的 161 份到原 Oracle 的 165 份没有计入本方法收益。Q07 持出按同一口径为 **123→127，+3.25%**。4090 实测未放行。

## 算法

同一个组成的六个生成槽沿用冻结模型、随机带和 C2 合法集合。在前四条边内，将拥有相同已完成部分周期图键的槽归组。在原 Top-p 支持内，把每个槽连接到其可达的后继等价类，做最大二分匹配。先尽量让更多槽进入不同的后继类，再尽量保留原采样动作，最后比较原动作概率。完成边的版本只在位移词元尝试；扩展版也在端点未闭合时启用，用待闭合端点标记区分后继类。第一次有效分配后恢复原 IID，EOS 保持原逻辑。

图键在固定站点标号下归并边序、反向、胞代表平移及带符号轴变换。该实现用槽—类分配，历史 Q07 G3 用边权重调整，历史步内反相关方法用成对 CDF 耦合与动作效果摘要。固定六候选、三个 B3 槽。 [Q07 协议](../../innovation2-q07/config/protocol.md) · [历史成对耦合](../../innovation2-wave4/reports/pairwise_optimality.md) · [二分图最大匹配](https://doi.org/10.1137/0202019)

## 只计生成的三槽产出

| 面板 | 组成 | 原池 Oracle | 只匹配位移 | 端点与位移，首次有效匹配 | 允许事后择步，匹配规则相同 |
|---|---:|---:|---:|---:|---:|
| Q01 | 64 | 165 | 165（+0.00%） | 169（+2.42%） | 169（+2.42%） |
| Q07 开发 | 24 | 64 | 64（+0.00%） | 65（+1.56%） | 65（+1.56%） |
| Q07 持出 | 48 | 123 | 123（+0.00%） | 127（+3.25%） | 129（+4.88%） |

上界假定被改变的槽可生成全新、通过冻结评估且彼此不同的结构。其它槽继续使用真实冻结 E3/D4 结果，最多交付三个结构。“事后择步”只允许从前四条边已测到的时间点里挑一个，仍采用同一个确定性匹配解。这一列比实际在线触发更宽松。没有把模型概率或匹配的局部成功当成 B3 成功率或吞吐收益。

## 为何有分叉、没有足够交付空间

端点扩展 CPU 重放了 **8,976** 个归档动作，全部复现原采样动作。**3,862** 个位置确有多种原 Top-p 支持的合法动作。Q01 的位移版在 17 个组成触发，17 个原池 Oracle 全都已满三个结构。端点扩展在 **45/64** 个组成触发，其中 **41** 个原池已满；只有 **3** 个组成能在乐观条件下提高交付，共四份。

Q07 持出组成 JVASP-11660 有一条同槽、同 B3 种子的真实档案见证。相同前缀后的分叉动作与匹配一致，冻结 E3 双向核对中，该终点和原六条的有效端点均不匹配。该见证来自已实跑的 G1 采样配置，确认新终点存在，但未验证本匹配规则实际续写会到达它。该组成原池又已能交付三个不同结构，所以这条见证的净槽增量为零。

因此本轮确认了部分图分叉可操作，也确认了所验证的前四边、一次触发匹配方案在当前三槽目标下的产出余量不足。**未使用新 GPU 时段、未训练、未启动在线控制器、R3 暂缓。**

## 复现

在恢复工作区运行。三个步骤均关闭 CUDA，依赖已有 Q01 与 Q07 的原始收据和冻结 checkpoint。

```bash
exp="$PWD/work/innovation-research/experiments/innovation2-early-graph-assignment"
(cd "$exp" && sha256sum -c config/CPU_SHA256SUMS)
env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=8 slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/upper_cpu.py"
(cd "$exp" && sha256sum -c config/ENDPOINT_SHA256SUMS)
env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=8 slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/endpoint_scan.py"
(cd "$exp" && sha256sum -c config/POSITION_SHA256SUMS)
env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/position_sensitivity.py"
```

[位移匹配上界](../raw/cpu-bound.json) · [逐端点决策与上界](../raw/endpoint-bound.json) · [事后择步与档案见证](../raw/position-sensitivity.json) · [封存协议](../config/protocol.md) · [证据校验](EVIDENCE_SHA256SUMS)
