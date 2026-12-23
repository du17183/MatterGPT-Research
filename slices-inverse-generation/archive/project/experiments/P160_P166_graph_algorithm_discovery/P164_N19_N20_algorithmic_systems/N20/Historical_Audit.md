# N20 C2 状态感知前缀 DAG

B2 已有连续批处理、活跃行压缩、SlotKV 与取消。各类公开 serving 系统已支持共享前缀。N20 试图找出来自 C2 状态的独立合并机会。

[locked_entrypoint.py](@PROJECT_ROOT@/experiments/P108_b2_grouped_prefix_drift/inference/locked_entrypoint.py)、[P109_GO_STOP_Decision.md](@PROJECT_ROOT@/experiments/P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md)
