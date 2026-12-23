# P353 真 P96 样本

60 条开发请求，各层 20 条。状态与档案一致 60/60，CIF 44 份均与档案逐字节一致。失败、结构族和无 CIF 请求保留。累计请求墙钟 302.929 s。L-BFGS-B 46.50%，GFN-FF 35.39%，NequIP 13.54%，其它 4.58%。

GFN 内原生初始化 100.323 s（占 GFN 93.59%），NBF 5.345 s，导出含转换 0.050 s，中心目标组装净 1.260 s。即使把 NBF 和 Python 目标组装全省，按此面板也只占完整 P96 2.18%。
独立 native 边界插桩 5/5 条导出一致。三项 LAPACK 边界覆盖 helper 中位 0.36%、最大 8.33%，分解之一 DSYTRF 次数范围 4–128。ABI 以下的其它时间仍未分解。 [逐样本](native_lapack_profile.csv) · [cProfile](native_median_cprofile.txt)
