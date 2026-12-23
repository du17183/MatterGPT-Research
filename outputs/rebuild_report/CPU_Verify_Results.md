# 公开 CPU 验证

**官方 verify READY。** 执行 `bash scripts/rebuild_new_server.sh verify local_runs/run-verify`，返回 0。

| 项目 | 本机证据 |
| --- | --- |
| 发布身份 | P445 清单 527 项通过 SHA256 |
| C2 与 D4 | 3 项测试通过，覆盖动态端点、预算、EOS、质量过滤、MaxMin 和回退 |
| P115 | 624 池、4,992 个候选槽、1,248 组选择完成复算。配对区间、Holm 修正和质量门与冻结数据一致 |
| B3 预算 | 9 项账本故障和 3 个真实子进程退出通过 |
| B3 C 内核 | 4 行标量、批量和分批结果逐位一致，有限差分逐位一致 |
| P410 图 | 重建 12 张 PDF。12 份图源 CSV 按单元格比较一致 |
| P410 表 | 重建 15 张。15 份 TeX SHA256 全部一致 |
| P96 源码与 GFN-FF | 静态检查通过。SLICES 上游和 11 个源码及原生资产身份通过，GFN-FF 动态库可加载 |

CPU 使用 Python 3.10.22、Torch 2.9.0+cpu、NumPy 2.2.6、SciPy 1.15.3。实际加载 NumPy OpenBLAS 0.3.29、SciPy OpenBLAS 0.3.28 和 Torch OpenMP，每个线程池均为 1。

官方公开 B3 验证命令使用 GCC 13.3 和 `-O3 -shared -fPIC -fno-fast-math -ffp-contract=off`。该命令的实测逐位一致范围是此内核样例。完整 P96 用例见 [P96 运行结果](P96_Smoke_Results.md)。

额外在独立输出目录给原验证入口的 GCC 调用加上 `-fno-builtin-pow`，四项官方检查和 B3 逐位测试再次通过。两次验证各自保留编译资产和收据。

[官方运行日志](evidence/cpu-official-verify.log) · [机器可读结果](evidence/results.json) · [线程和运行库](evidence/cpu-library-runtime.txt)
