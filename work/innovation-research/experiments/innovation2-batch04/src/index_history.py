from pathlib import Path
import json
B=Path(__file__).resolve().parents[1]
def write(n,s):(B/(n+'.md')).write_text(s+'\n')
rows=json.loads((B/'history/waves.json').read_text())
write('Historical_Innovation_Index','''# 历史机制与原始证据

复核目录从 W01 到 W39，另索引 W40–47 的源程序和结果。逐文件散列见 [清单](history/files.csv)，代码中的定义及调用见 [AST 表](history/code.csv)，历史打分输入见 [原始结果索引](history/raw.json)、[运行表](history/runs.csv) 和 [报告证据](history/decisions.json)。运行列统计带 pool_count 的 B3 runtime 文件，含对照与局部复跑。零表示未见该类运行回执，不能据此排除其他 GPU 使用。未对所有历史试验重新生成。

|轮次|问题|代码|运行|历史记录|
|---|---|---|---:|---|
'''+''.join(f"|[{r['wave']}](../{r['path']}/reports/{r['report']})|{r['topic']}|{r['sources']}|{r['live_runs']}|{r['evidence']}|\n" for r in rows)+'''
[W37 原始配对](../innovation2-cross-wave37/raw/audit-dev.json) 的六候选对照为 55 份，片段交叉为 57 份。A 组有收益，B 组降速。W01、W17 仅 3/6 正式组超过线。W40 的 334→363 未通过吞吐和合理性护栏。W41–42 编辑、W46 独立确认和 W47 消融均保留原结论。''')
write('Rejected_Directions','''# 排除与保留

* [逐项来源](history/proposals.csv) 收录可机器提取的表格行，另以逐轮源码核对。未训练的历史设想不能算已验证失败。
* Q01 固定池 161→165，不能当成新生成算法的上界。排除六选三重排、Q07 的边调权、早期定向分叉、EOS 回退、原子置换和 W01–39 的片段交换、跨路随机带、单步掩码与检查点切换。W37 原型封存。
* Q08–09 模式条件、Q10 双物性辅助训练未放行。不把图标签或预测属性作为已验证的三维增益。W40–42 所有局部编辑路线关闭。
* 不变更 B3 算法、并发控制和重构开销。W46 原生与严格协议降时分别约 6.16% 和 4.44%，未通过独立确认。W47 局部速度不能取代全程。
* 新模块仅在不同的输入、归纳偏置或优化目标下重开。既有注意力、推理、检索类工作需逐项对比。''')
write('Reusable_Code_Assets','''# 可复用资产

|路径（相对 experiments）|用途|限制|
|---|---|---|
|innovation2-wave3/src/action_residual.py、paired_decode.py|校验 9301 模型、双路径 KV|只读|
|innovation2-wave5/src/device_graph.py、innovation2-wave8/src|C2 状态与原生解析|检查快照 SHA|
|innovation2-routing-ablation/src/pool_selection.py|s0n6g1|冻结|
|innovation2-wave7/src/shared_geometry.py、innovation2-cross-wave1/src/audit.py|B3 至 D4 和计时|每组成三次|
|innovation2-cross-wave37/src|原型对照|保留，不计入新方法|
|innovation2-graph-edit-wave41/data/train.json|Q09 的对应 CIF 重新编码|只读训练分区，不能把 2 万条都称为原始训练 Token|
|innovation2-cross-wave*/raw/live-dev-*-six|已送 B3 的生成序列和合理性标签|排除正式组，按约化组成切分|
|innovation2-q01-oracle/data|JARVIS 未用组成|先封存，验证时不输入结构后缀|''')
write('Existing_Baselines','''# 对照

固定共享快版为历史三提议、三槽，原六候选为关闭分层 s0n6g1。网络实验另有同起点相同样本和步数的读出层 MLE。开发以六候选为同预算参照，正式加速逐组对固定共享快版严格超过 10%。原始骨干与原始全量继续训练须分别标记。本次短程只更新读出参数。''')
