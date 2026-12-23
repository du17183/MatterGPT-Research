# 固定六候选下的等价周期图解码上界

**STOP。** 等价图的 EOS 重分配在 133 个已归档碰撞中没有一次保留可用动作。末边局部回退的乐观上界在 Q01 只多一份，在 Q07 开发和持出均无增量。未达到 Q01 至少 9 份纯生成增量的放行条件。

## 定义与历史范围

本轮候选算法在生成槽内处理等价图。按候选到达 EOS 的词元步排序，以槽号打破并列；保留首先完成的合格拓扑。另一个槽若在原采样带上选中 EOS，且规范化周期图已被占用，只在原截断概率支持内把 EOS 重分配给合法非 EOS。单槽最多介入一次。补充版本改为只允许在最后一条边内回退到最近的有原分布支持的词元，再从其他支持元素续写。沿用冻结 C2、原步数上限、六个生成槽、三个 B3 槽和 A3。两个机制均完成了上界筛选。

项目 203–219 记录使用完整序列路径排除及整条补采。Q07 的 G3 在第二端点采样时按部分周期边重合度改变权重。上述两个历史入口均与本轮的等价图准终止判定不同。序列无放回采样是已有算法，本轮评估范围是固定槽内的规范周期图占用和介入时机。 [历史别名排除](../../innovation2-wave5/reports/decoder.md) · [Q07 机制](../../innovation2-q07/config/protocol.md) · [增量无放回采样](https://proceedings.mlr.press/v119/shi20a.html)

## 逐池实测档案上界

| 面板 | 组成 | 原 A3 交付 | 原六候选 Oracle | EOS 拓扑宽上界 | EOS 原支持上界 | 末边原支持上界 |
|---|---:|---:|---:|---:|---:|---:|
| Q01 | 64 | 161 | 165 | 187 | 165 | 166 |
| Q07 开发 | 24 | 57 | 64 | 71 | 64 | 64 |
| Q07 持出 | 48 | 117 | 123 | 136 | 123 | 123 |

拓扑宽上界假定所有符合 C2 续写条件的碰撞槽都可以替换为理想的全新合理结构。它高估可获得的结构收益，适合判断是否有必要读取模型概率。末边多出的 1 份同样是理想输出，只相当于原六候选 Oracle 上增加 0.61%；连带原本 A3 到池 Oracle 的差额也只有 5/161。子集内的已存在候选来自真实 E3/D4 组合收据。由于没有生成或重构新增候选，本报告不推出吞吐增益。

## 模型支持和见证

CPU 用冻结 Transformer 检查共 133 次等价拓扑终止。原 EOS 采样全部逐点复现，C2 全部允许至少一个非 EOS。温度 0.9、Top-k 50 下，EOS 在 Top-p 之前的最低概率是 95.11%；应用原 Top-p 0.90 后，133 次都只保留 EOS。没有位于约定数值容差内的待定事件。CPU 前向复现了原采样动作，跨设备位级一致性不属于这项核对。

逐碰撞回看最后一条边的三个词元，共 399 次决定，全部复现历史动作。只有 Q01 的 JVASP-35775 第 4 槽找到原支持中的另一个选择，最多贡献一个理论新结构；Q07 的 70 个碰撞没有这样的槽。两种检查都没有找到相同前缀、同槽和同 B3 种子的已重构替代见证。末边条件式绕开原动作的后续物理结果因此仍为未知。

## 决策

本轮以 165 作为隔离路由后计算生成增量的分母，5% 对应至少 9 份新增。最大可归因的乐观空间只有 1 份，CPU 审计充分支持停止本轮准终止干预。4090 实测未放行，未启动训练或在线控制器，R3 继续暂缓。

## 复现

从恢复工作区运行。前两条 CPU 命令只读取已有 B3/E3/D4 结果，并用冻结 checkpoint 重放判定位点。因此需要原 Q01 与 Q07 档案保持原相对路径。

```bash
exp="$PWD/work/innovation-research/experiments/innovation2-eos-equivalence"
(cd "$exp" && sha256sum -c config/SEALED_SHA256SUMS)
env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=8 taskset -c 0,2,4,6,8,10,12,14 slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/upper.py"
(cd "$exp" && sha256sum -c config/LAST_EDGE_SHA256SUMS)
env CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=8 taskset -c 0,2,4,6,8,10,12,14 slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/last_edge.py"
```

[直接终止逐事件数据](../raw/upper-bound.json) · [末边逐动作数据](../raw/last-edge-bound.json) · [EOS 封存](../config/protocol.md) · [末边封存](../config/last-edge.md) · [校验清单](EVIDENCE_SHA256SUMS)
