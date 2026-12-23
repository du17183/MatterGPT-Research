# 独立实现

源码 relax_pilots.py + neighbor_native.py，位于本轮 src。对照定义为 每步 ASE rebuild/标准 Verlet/fixed skin filter。实际独立的计时臂数为 4。受 ABI 或质量门限制时，未执行的强臂不填结果。

[逐条实验](../manifests/neighbor_native_pilots.csv) · [本地来源](../P314_p96_source_and_runtime_audit/P314_P96_Source_Audit.md)
