# N06 分支裕量约束自适应步长

choose forward h by truncation/noise estimate then bound check。h≈sqrt(2u·|F|/|F″|), clipped by shared admissible box and branch。每次复杂度 O(d) ideal, curvature input separately charged。 [冻结定义](../../P345_twenty_algorithm_directions/P345_20_Algorithm_Definitions.md)
