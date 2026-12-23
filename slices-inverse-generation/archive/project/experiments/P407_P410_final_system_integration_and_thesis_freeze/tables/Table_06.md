## B3 与普通向量化机制

| algorithm | fp64_order | gradient | budget |
| --- | --- | --- | --- |
| D01 | Frozen scalar | Serial per perturbation | Native or strict |
| NumPy vectorized | Vectorized term arithmetic | Batched perturbations | Separate variants |
| B3 | Preserve target arithmetic and reductions | Batched, indexed scatter | Native or atomic FG |
