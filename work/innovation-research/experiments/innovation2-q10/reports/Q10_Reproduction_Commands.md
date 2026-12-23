# Q10 CPU 复现命令和证据清单

从 MatterGPT 工作根目录运行。输入使用恢复工作区中的冻结 checkpoint、Q09 CIF 绑定及历史 Q01、P17、P97、P141–P145。无需联网。既有 Python 环境目录名含 `gpu`，下列任务通过空 CUDA 可见列表及模型载入配置全程使用 CPU。

```bash
q10=work/innovation-research/experiments/innovation2-q10
py=slices-inverse-generation/.venv-gpu/bin/python
export CUDA_VISIBLE_DEVICES= SLICES_DEVICE=cpu OPENBLAS_NUM_THREADS=1
(cd "$q10" && sha256sum -c config/SOURCE_SHA256SUMS)
(cd "$q10" && sha256sum -c reports/EVIDENCE_SHA256SUMS)
(cd outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 taskset -c 0,2,4,6,8,10,12,14 \
  "$py" -B "$q10/src/counterfactual.py" > "$q10/raw/counterfactual.log" 2>&1
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  "$py" -B "$q10/src/data_audit.py" > "$q10/raw/data_audit.log" 2>&1
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  "$py" -B "$q10/src/endpoint_audit.py" > "$q10/raw/endpoint_audit.log" 2>&1
```

CPU 回放逐条记录权重 SHA、确定性随机带、干预值、原目标词元复现、C2 后完成序列和图键。同一模型检查不同条件在历史前缀上的合法分布和原词元 NLL。该步骤只有词元生成，无 B3 作业。端点程序只读取历史的实际 B3/E3/D4 收据，按已冻结窗口重新计数。当源记录只有归档汇总时，脚本明确保留该证据等级。数据程序保留每个样本 CIF 绑定、同组成覆盖、可能泄漏和所有独立支持划分。

| 文件 | 内容 |
| --- | --- |
| [模型配置与 checkpoint 标识](../config/model_identity.json) | P115 本机实测权重和历史属性模型身份 |
| [实验协议](../config/CPU_Audit_Protocol.md) | 同组成干预、度量和数据划分 |
| [CPU 反事实原始记录](../raw/counterfactual.json) | 210 条续写及逐条件诊断 |
| [端点与历史属性效果](../raw/condition_audit.json) | Q01 的 340 份历史端点复核、P17/P97/P141 历史记录、区间与分层结果 |
| [D20000 数据与可达性](../raw/property_data.json) | 20,000 行标签、分布、泄漏和支持窗 |
| [来源校验](../config/SOURCE_SHA256SUMS) · [本轮证据校验](EVIDENCE_SHA256SUMS) | 文件 SHA256 |

## UNKNOWN 项目

- D20000 的 18,153 条外部原训练 Token 和未认证图等价类标签。当前重编码行有明确标识。
- P17 单带隙和 P141 双条件的本机权重字节、P141 的 12 个历史试验目标的逐组成原名单、逐请求输出和各相应 CIF 原件。已读与这些对象关联的历史汇总、系数、身份与锁定回执。
- 本轮条件干预后新序列的实际合理率、E3 唯一性和物性；档案代理的输出在这些新终点上也未重测。
- Q01 新颖性的完全三维等价排查、超出历史目标区域的真实生成能力、同组成成对独立 DFT 与更高可信度的双物性校准。
- M1–M3 各自的生成终点增量、成本与质量护栏。本轮未训练算法。
