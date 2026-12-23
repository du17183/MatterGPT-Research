# N09 切点分支定向修正

apply native FD only to axes whose trial crosses a branch。g_i=g_i^P6 on observed stable branch, fallback native FD on changed branches。每次复杂度 O(d·r) bound check plus selected probes。 [冻结定义](../../P345_twenty_algorithm_directions/P345_20_Algorithm_Definitions.md)
