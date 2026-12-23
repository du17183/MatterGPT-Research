"""Revisit old term-provenance cases only. Excluded from all selection."""
from p400_common import OUT
from study import panel
from kernel import Kernel
from micro402 import inspect_context
from itertools import islice
import numpy as np

for k,(row,state,ctx) in enumerate(islice(panel(),3)):
    where=OUT/"raw"/"historical_arithmetic_v2"/str(k)
    where.mkdir(parents=True,exist_ok=False)
    lo,hi=np.asarray(ctx.opt["bounds"]).T
    inspect_context(Kernel(ctx),np.clip(state["x0"],lo,hi),lo,hi,row["case_id"],where,k)
print("3 old arithmetic witnesses audited")
