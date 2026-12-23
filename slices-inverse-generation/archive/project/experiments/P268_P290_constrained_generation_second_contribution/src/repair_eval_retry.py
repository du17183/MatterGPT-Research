from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
R=next(ROOT.glob("P272_*"))/"endpoint_repair_retry"
import evaluation
evaluation.D=R
stage=sys.argv[1]
if stage=="geometry":evaluation.run_geometry("discovery",4)
elif stage in ("p0","alignn"):evaluation.proxy("discovery",stage)
elif stage=="metrics":
    import metrics111
    metrics111.D=R
    metrics111.prepare("discovery")
else:raise ValueError(stage)
