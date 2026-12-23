"""Cross-check documents, sealed identities, objective accounting and real experiment sizes."""
from collections import Counter
import gzip
import json
import re
from p400_common import OUT, csvrows, key, read, sha

A=OUT/"P396_objective_budget_semantics"
B=OUT/"P397_ordered_batch_fair_comparison"
C=OUT/"P398_counterexample_recovery_confirmation"
M=OUT/"manifests"


def main():
    files=set(re.findall(r"\bP400_[A-Za-z0-9_]+\.(?:md|csv)\b",(M/"user_protocol.md").read_text()))
    assert len(files)==23 and all((OUT/x).is_file() and (OUT/x).stat().st_size for x in files), files
    for p in M.glob("*.sha256"):
        for row in p.read_text().splitlines():
            h,f=row.split(maxsplit=1)
            assert sha(OUT/f)==h,(p,f)
    for x in csvrows(A/"P396_Historical_Source_Lock.csv")+csvrows(A/"P396_Historical_P370_Receipts.csv"):
        assert sha(x.get("path") or x["source"])==x["sha256"]
    fg=csvrows(A/"P396_Function_Evaluation_Accounting.csv")
    for r in fg:
        with gzip.open(r["trace_files"],"rt") as f:
            v=[json.loads(l) for l in f]
        assert len(v)==int(r["physical_scalar_evaluations"]),r["arm"]
        assert [x["sequence"] for x in v]==list(range(1,len(v)+1))
        assert all(x["actual"] and not x["cache_hit"] and len(x["x_hash"])==64 for x in v)
        assert sum(x["direction"] is not None for x in v)==int(r["perturbation_evaluations"])
        assert sum(x["direction"] is None for x in v)==int(r["base_evaluations"])
        if r["arm"].startswith(("hard","cap")):
            assert len(v)<=int(r["physical_budget"])
    counts={}
    for f in sorted((OUT/"raw").glob("*/batch.json")):
        x=read(f)
        assert x["gpu_h"]==0
        counts[f.parent.name]=x["n"]
    assert counts=={"p396":8,"p397":120,"p397_historical64":320,"p397_holdout":210,"p397_lean":90,"p398":212},counts
    for p in (OUT/"raw").glob("p39*/*/*/receipt.json"):
        x=read(p)
        if x.get("cif"):
            assert sha(x["cif"])==x["cif_sha"],p
    g=read(B/"gate_inputs.json")
    for scope,arm in (("p397_holdout","native_ordered"),("p397_holdout","hard_ordered"),("p397_lean","native_ordered")):
        assert g[scope][arm]==dict(n=30,exact=30)
    assert len(csvrows(B/"P397_Local_Layout_Threads.csv"))==72
    assert len(csvrows(B/"P397_Local_Gradient_Relative_Error.csv"))==9
    cf=csvrows(C/"P398_Natural_Failure_Manifest.csv")
    assert len(cf)==487 and len({r["id"] for r in cf})==len(cf)
    r=read(C/"P398_Execution_Receipt.json")
    assert r["matching_tapes"]==r["available_tapes"]==93
    assert len(csvrows(C/"P398_D4_Results.csv"))==372
    print("PASS",len(files),"named reports",sum(counts.values()),"P96 requests",
          sum(int(r["physical_scalar_evaluations"]) for r in fg),"detailed scalar probes",
          len(cf),"natural failure rows",r["matching_tapes"],"replayed redraw trajectories")

if __name__=="__main__":main()
