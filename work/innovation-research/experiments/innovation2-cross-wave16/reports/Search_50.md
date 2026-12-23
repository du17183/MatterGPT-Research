# 第十六轮50项　周期商图的胞元代表变换

对 639 条历史开发中已进入 B3 且符合拓扑优先条件的提议，执行十种边权函数和五种确定扫描次序。对节点施加整数胞元平移，记录边平移向量的 L1 总量、非零边数和跨多轴边数变化。每种输出的元素、边端点、重数和顺序保留，平移向量仍在原 SLICES 词表范围。

| 编号 | 权重／扫描顺序 | 修改图数 | L1 减少 | 非零边减少 | 多轴边减少 |
| --- | --- | ---: | ---: | ---: | ---: |
| H01 | `plain／forward` | 196 | 518 | 237 | 214 |
| H02 | `plain／reverse` | 196 | 524 | 232 | 228 |
| H03 | `plain／sparse_first` | 196 | 520 | 237 | 218 |
| H04 | `plain／dense_first` | 196 | 518 | 230 | 224 |
| H05 | `plain／element_interleaved` | 196 | 520 | 228 | 229 |
| H06 | `low_degree／forward` | 240 | 466 | 225 | 178 |
| H07 | `low_degree／reverse` | 240 | 481 | 225 | 191 |
| H08 | `low_degree／sparse_first` | 240 | 488 | 231 | 192 |
| H09 | `low_degree／dense_first` | 240 | 463 | 222 | 181 |
| H10 | `low_degree／element_interleaved` | 240 | 463 | 222 | 180 |
| H11 | `high_degree／forward` | 266 | 573 | 257 | 218 |
| H12 | `high_degree／reverse` | 266 | 580 | 247 | 237 |
| H13 | `high_degree／sparse_first` | 266 | 573 | 246 | 229 |
| H14 | `high_degree／dense_first` | 266 | 579 | 254 | 230 |
| H15 | `high_degree／element_interleaved` | 266 | 581 | 252 | 235 |
| H16 | `multiedge／forward` | 248 | 528 | 202 | 230 |
| H17 | `multiedge／reverse` | 248 | 532 | 197 | 237 |
| H18 | `multiedge／sparse_first` | 248 | 529 | 193 | 238 |
| H19 | `multiedge／dense_first` | 248 | 527 | 201 | 232 |
| H20 | `multiedge／element_interleaved` | 248 | 530 | 196 | 242 |
| H21 | `rare_endpoints／forward` | 269 | 562 | 210 | 238 |
| H22 | `rare_endpoints／reverse` | 269 | 557 | 204 | 244 |
| H23 | `rare_endpoints／sparse_first` | 269 | 559 | 208 | 238 |
| H24 | `rare_endpoints／dense_first` | 269 | 559 | 203 | 246 |
| H25 | `rare_endpoints／element_interleaved` | 269 | 556 | 200 | 246 |
| H26 | `same_species／forward` | 242 | 456 | 201 | 181 |
| H27 | `same_species／reverse` | 242 | 464 | 191 | 196 |
| H28 | `same_species／sparse_first` | 242 | 461 | 198 | 190 |
| H29 | `same_species／dense_first` | 242 | 458 | 194 | 188 |
| H30 | `same_species／element_interleaved` | 242 | 460 | 192 | 193 |
| H31 | `distinct_species／forward` | 261 | 473 | 186 | 211 |
| H32 | `distinct_species／reverse` | 261 | 482 | 183 | 217 |
| H33 | `distinct_species／sparse_first` | 261 | 475 | 183 | 217 |
| H34 | `distinct_species／dense_first` | 261 | 478 | 185 | 212 |
| H35 | `distinct_species／element_interleaved` | 261 | 474 | 179 | 215 |
| H36 | `early_edges／forward` | 447 | 305 | 195 | 32 |
| H37 | `early_edges／reverse` | 447 | 302 | 181 | 44 |
| H38 | `early_edges／sparse_first` | 447 | 314 | 176 | 55 |
| H39 | `early_edges／dense_first` | 447 | 297 | 187 | 24 |
| H40 | `early_edges／element_interleaved` | 447 | 305 | 193 | 36 |
| H41 | `late_edges／forward` | 360 | 314 | 283 | 36 |
| H42 | `late_edges／reverse` | 360 | 283 | 219 | 55 |
| H43 | `late_edges／sparse_first` | 360 | 277 | 247 | 36 |
| H44 | `late_edges／dense_first` | 360 | 330 | 280 | 53 |
| H45 | `late_edges／element_interleaved` | 360 | 287 | 249 | 43 |
| H46 | `heterogeneous_degree／forward` | 267 | 440 | 190 | 155 |
| H47 | `heterogeneous_degree／reverse` | 267 | 471 | 198 | 177 |
| H48 | `heterogeneous_degree／sparse_first` | 267 | 468 | 197 | 174 |
| H49 | `heterogeneous_degree／dense_first` | 267 | 441 | 188 | 160 |
| H50 | `heterogeneous_degree／element_interleaved` | 267 | 453 | 193 | 168 |

周期闭合环路上的节点平移相消。该检查使用已冻结的 `Net` 环路与度量代码，独立读取实际改写前后。96 对的环路电压精确相等，95 对的周期晶格度量和边坐标亦精确相等。其余一对的晶格度量和边坐标标记 UNKNOWN。第十六轮未运行新 B3 终点，无 GPU 吞吐结论。 [配对数组和原始改写](../raw/screen.json) · [周期商图记号](https://journals.iucr.org/a/issues/2025/06/00/zi5007/index.html)
