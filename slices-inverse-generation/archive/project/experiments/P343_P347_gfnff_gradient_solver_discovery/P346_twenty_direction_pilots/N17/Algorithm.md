# N17 方向先验的延迟全梯度

evaluate only directional derivative for line-search trials; compute full g after acceptance。φ′(α) from bounded directional FD, reconstruct strong Wolfe test。每次复杂度 O(2 C_F) per deferred FG versus O(d C_F)。 [冻结定义](../../P345_twenty_algorithm_directions/P345_20_Algorithm_Definitions.md)
