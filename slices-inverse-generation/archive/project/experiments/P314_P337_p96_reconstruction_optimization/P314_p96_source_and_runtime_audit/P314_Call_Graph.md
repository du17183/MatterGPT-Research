# P96 实际调用图

```mermaid
flowchart TD
  Q["历史 SLICES + RNG seed + EOS"] --> D["CPU 进程 90 s 保护"]
  D --> P["P96 解析、归一和 native 检查"]
  P --> S["分组件森、环、秩证书和 dense 求解"]
  S -->|断连| M["观测和参数族"]
  S -->|连通| E["P95 包装的冻结 evaluate"]
  E --> R["SLICES to_structures"]
  R --> N["格基、余环与 NBF 27 块超胞"]
  N --> G["ctypes GFN-FF → 键角目标 → 晶胞初值"]
  G --> L["SciPy L-BFGS-B 数值差分目标"]
  L --> A["ASE ExpCellFilter + BFGS + CPU NequIP-S"]
  A --> F["冻结周期几何 → CIF 写出、读回、SHA"]
  P -->|非法| X["留存失败"]
  A -->|异常或超时| X
```

原始阶段之后的 ALIGNN、D4 单独定位。断连图不强制产生唯一结构。计时对嵌套调用同时记 inclusive 与 exclusive。
