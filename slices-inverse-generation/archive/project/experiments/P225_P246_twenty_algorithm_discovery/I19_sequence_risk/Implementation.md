# 实现

共享 [CPU 首检](../src/screen.py) 与 [身份锁](../P225_shared_audit/input_locks.json)。调用冻结 v4.0.2 model.py 与原 C2 的 Masks.allowed_ids / Prefix.append。新试验见 campaign.py、reference_calibration.py 或 invariant_pilot.py。

重算 226 个真实混合池的终态风险；旧 P32 同机制对照未通过，本轮没有重复风险训练。

外部文献代码只做定位，历史复用不冒充本轮运行。
