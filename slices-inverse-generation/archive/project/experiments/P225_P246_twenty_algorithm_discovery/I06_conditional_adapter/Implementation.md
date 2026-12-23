# 实现

共享 [CPU 首检](../src/screen.py) 与 [身份锁](../P225_shared_audit/input_locks.json)。调用冻结 v4.0.2 model.py 与原 C2 的 Masks.allowed_ids / Prefix.append。新试验见 campaign.py、reference_calibration.py 或 invariant_pilot.py。

额外从 16 个真实前缀读出冻结隐藏状态，验证真实低秩权重调制。固定隐藏状态切换条件会改变残差，零读出逐位等价。

外部文献代码只做定位，历史复用不冒充本轮运行。
