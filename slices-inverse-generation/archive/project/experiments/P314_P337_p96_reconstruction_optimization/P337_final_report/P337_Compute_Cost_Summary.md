# 计算资源台账

GPU 总计 **0 GPU·h**。单线程 CPU 势、线性代数和同 worker 三臂；部分模块并行，因此各阶段 wall 不可以顺序加总。profile 首轮启动失败、GFN 首次元素转换和 NequIP 非连续张量均计入。RSS 是进程高水位，包含本地导入和模型，非候选独占。

| 阶段 | wall | CPU user s | CPU sys s | 峰值 KiB | GPU·h | 退出 | 收据 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| exact_cache | 1:32.78 | 80.36 | 1.28 | 440228 | 0 | 0 | ../logs/exact_cache.resources.txt |
| gfn_periodic | 0:32.95 | 5.02 | 0.75 | 257828 | 0 | 0 | ../logs/gfn_periodic.resources.txt |
| gfn_standard | 1:13.63 | 69.62 | 0.64 | 257524 | 0 | 0 | ../logs/gfn_standard.resources.txt |
| gfn_standard_retry | 4:22.90 | 231.30 | 2.61 | 291388 | 0 | 0 | ../logs/gfn_standard_retry.resources.txt |
| native_neighbor | 0:56.58 | 15.07 | 2.15 | 1239936 | 0 | 1 | ../logs/native_neighbor.resources.txt |
| native_neighbor_retry | 0:36.28 | 21.81 | 1.90 | 1239004 | 0 | 0 | ../logs/native_neighbor_retry.resources.txt |
| objective_guard | 0:26.47 | 19.43 | 0.83 | 252840 | 0 | 0 | ../logs/objective_guard.resources.txt |
| p314_profile | 4:24.10 | 477.68 | 12.92 | 1225820 | 0 | 0 | ../logs/p314_profile.resources.txt |
| p314_profile_startup_first | 2:00.34 | 31.52 | 8.19 | 660596 | 0 | 1 | ../logs/p314_profile_startup_first.resources.txt |
| p315_intervene | 3:11.61 | 90.07 | 2.38 | 1247412 | 0 | 0 | ../logs/p315_intervene.resources.txt |
| p337_confirmation | 5:38.99 | 723.92 | 27.37 | 1104652 | 0 | 0 | ../logs/p337_confirmation.resources.txt |
| relax_pilots | 1:49.83 | 38.22 | 3.05 | 1237668 | 0 | 0 | ../logs/relax_pilots.resources.txt |
| stage2_build | 0:00.41 | 0.03 | 0.02 | 26800 | 0 | 0 | ../logs/stage2_build.resources.txt |
| stage2_cpu | 1:10.84 | 23.59 | 0.82 | 266996 | 0 | 0 | ../logs/stage2_cpu.resources.txt |

P314 计入启动的 6 worker 批次 264.1s，84 次重建单请求耗时之和 429.43s。P337 独立确认 108 次重建；同场三臂。初始进程启动 120s 超时，修复仅把单独启动门改为 420s，每次结构的 90s 超时合同全程保留。
