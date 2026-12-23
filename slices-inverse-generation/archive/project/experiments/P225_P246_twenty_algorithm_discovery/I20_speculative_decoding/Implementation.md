# 实现

共享 [CPU 首检](../src/screen.py) 与 [身份锁](../P225_shared_audit/input_locks.json)。调用冻结 v4.0.2 model.py 与原 C2 的 Masks.allowed_ids / Prefix.append。新试验见 campaign.py、reference_calibration.py 或 invariant_pilot.py。

P33 端到端合理唯一/min 为同引擎基线 0.860 倍，Token/s 为 1.258 倍。精确分布复核不改变部署裁决。

外部文献代码只做定位，历史复用不冒充本轮运行。
