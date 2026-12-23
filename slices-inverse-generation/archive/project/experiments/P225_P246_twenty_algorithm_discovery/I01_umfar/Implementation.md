# 实现

共享 [CPU 首检](../src/screen.py) 与 [身份锁](../P225_shared_audit/input_locks.json)。调用冻结 v4.0.2 model.py 与原 C2 的 Masks.allowed_ids / Prefix.append。新试验见 campaign.py、reference_calibration.py 或 invariant_pilot.py。

288 个原始 CIF 的 SHA、MP ID 与源表双值逐个相符。192 拟合、96 验证、0 失败。线性、Huber、MLP、加权均未达到双轴 +10% 改善门。外部 WBM 只可核查形成能。

外部文献代码只做定位，历史复用不冒充本轮运行。
