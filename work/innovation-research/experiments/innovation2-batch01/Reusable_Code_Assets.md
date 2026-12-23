# 可复用资产

|路径（相对 experiments）|用途|限制|
|---|---|---|
|innovation2-wave3/src/action_residual.py、paired_decode.py|校验 9301 模型、双路径 KV|只读|
|innovation2-wave5/src/device_graph.py、innovation2-wave8/src|C2 状态与原生解析|检查快照 SHA|
|innovation2-routing-ablation/src/pool_selection.py|s0n6g1|冻结|
|innovation2-wave7/src/shared_geometry.py、innovation2-cross-wave1/src/audit.py|B3 至 D4 和计时|每组成三次|
|innovation2-cross-wave37/src|原型对照|保留，不计入新方法|
|innovation2-graph-edit-wave41/data/train.json|Q09 的对应 CIF 重新编码|只读训练分区，不能把 2 万条都称为原始训练 Token|
|innovation2-cross-wave*/raw/live-dev-*-six|已送 B3 的生成序列和合理性标签|排除正式组，按约化组成切分|
|innovation2-q01-oracle/data|JARVIS 未用组成|先封存，验证时不输入结构后缀|
