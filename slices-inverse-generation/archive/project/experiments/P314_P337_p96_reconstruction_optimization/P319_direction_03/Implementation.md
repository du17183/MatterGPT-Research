# 独立实现

源码 stage2_pilots.py + objective_guard.py，位于本轮 src。对照定义为 原 dense forward /缓存分块matmul/P6 affine。实际独立的计时臂数为 4。受 ABI 或质量门限制时，未执行的强臂不填结果。

[逐条实验](../manifests/stage2_pilots.csv) · [本地来源](../P314_p96_source_and_runtime_audit/P314_P96_Source_Audit.md)
