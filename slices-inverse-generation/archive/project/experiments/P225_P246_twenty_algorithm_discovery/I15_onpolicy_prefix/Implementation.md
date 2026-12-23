# 实现

共享 [CPU 首检](../src/screen.py) 与 [身份锁](../P225_shared_audit/input_locks.json)。调用冻结 v4.0.2 model.py 与原 C2 的 Masks.allowed_ids / Prefix.append。新试验见 campaign.py、reference_calibration.py 或 invariant_pilot.py。

对历史自然生成的首个完整合法边，用真实原序 Token 完全匹配且原双窗兼容作后缀见证；稀疏匹配是当前实现限制。

外部文献代码只做定位，历史复用不冒充本轮运行。
