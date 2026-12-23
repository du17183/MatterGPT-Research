# 冻结 NequIP 路径

P96 的 P95 包装采用 OAM-S 0.1 CPU 几何精修，最终 OAM-L 能量代理在该合同内禁用。S 每次 calculate 计算总能量、力、应力，三者共享同一模型图。ExpCellFilter 拉回原子与晶胞梯度，正常 BFGS 采用 fmax=0.2 eV/Å 和 100 步上限，折叠重试和 large-cell 走其他冻结分支。S 内部能量没有进入下游属性评价。实际 TorchScript 输出三类均为 float64，NequIP 0.17.1，匹配本次运行时权重 SHA。 [P95 合同](../source_snapshot/replay95.py#L201) · [评估入口](../source_snapshot/evaluate.py#L42) · [ASE 适配](../source_snapshot/nequip_0_17_1/ase.py#L102) · [权重识别](../P354_nequip_refinement_profiling/checkpoint_identity.json)

从 ASE 获取元素号、pos、晶胞和 PBC，类型映射后调用 matscipy，生成 4.5 Å 有向周期图及带符号 cell shifts。随后计算边向量、径向与角向特征、消息传递和能量梯度。输入 to(cpu) 无实际 H2D/D2H。 [邻接源码](../source_snapshot/nequip_0_17_1/_nl.py#L135) · [周期位移](../source_snapshot/nequip_0_17_1/utils.py#L69) · [能量梯度](../source_snapshot/nequip_0_17_1/grad_output.py)

90 个真实状态重复测试，三类输出同时逐位一致 90/90。状态采自完整 P96，至多记录同请求前 24 态，较长轨迹的观测窗末态不保证是最终结构。
