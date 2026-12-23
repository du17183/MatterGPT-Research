# NequIP 精修调用图

SLICES.relax → overlap guard → ASE adaptor → ExpCellFilter → ASE BFGS → ASE Calculator 缓存判断 → from_ase → 化学类型映射 → NeighborListTransform(matscipy ijS) → TorchScript edge features / equivariant messages / energy / force & stress → 保存 ASE 结果 → 冻结 CIF 和几何守卫。力梯度在同一计算图，属于势模型正常推理。 [模型档案](checkpoint_identity.json) · [算子表](torch_ops.csv)
