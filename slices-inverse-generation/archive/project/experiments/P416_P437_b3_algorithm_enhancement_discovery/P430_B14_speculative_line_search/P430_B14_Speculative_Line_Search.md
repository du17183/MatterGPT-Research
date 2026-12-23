# P430_B14 · Speculative ordered line-search precomputation

Replay complete prior FG request traces with fixed half/double hypotheses; speculative calls logged even on a miss.

只测试投影割线候选点的逐位缓存命中。不会以提前计算未经 SciPy 请求的点作为原线路的接受条件。

冻结接口为 Exact trial-point cache key and whole-FG reserve。风险为 Candidate Wolfe acceptance may not be changed; blind speculation wastes rows。历史对照 `P343_P347_gfnff_gradient_solver_discovery/P346_twenty_direction_pilots/N15;P343_P347_gfnff_gradient_solver_discovery/P346_twenty_direction_pilots/N17;P396_P400_final_second_contribution_validation/P400_Maxfun_Semantics.md`。文献 `MT,BLNZ` 解析见 P416 统一文献表。
