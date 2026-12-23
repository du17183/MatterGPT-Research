# 实现

共享 [CPU 首检](../src/screen.py) 与 [身份锁](../P225_shared_audit/input_locks.json)。调用冻结 v4.0.2 model.py 与原 C2 的 Masks.allowed_ids / Prefix.append。新试验见 campaign.py、reference_calibration.py 或 invariant_pilot.py。

参考晶体上 Huber 的两轴区间跨零，加权校准两轴更差。生成域跨折可靠性及用于生成训练的权重未建立。

外部文献代码只做定位，历史复用不冒充本轮运行。
