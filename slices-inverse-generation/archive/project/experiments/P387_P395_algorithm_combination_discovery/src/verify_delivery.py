"""Cross-check requested artifacts, data custody, counts and budget denominators."""
from collections import Counter
from itertools import product
from pathlib import Path
import re

from combo387 import EX, OUT, csvrows, read, sha

M=OUT/"manifests"


def main():
    want=set(re.findall(r"\bP395_[A-Za-z0-9_]+\.(?:md|csv)\b",(M/"user_protocol.md").read_text()))
    assert len(want)==21,want
    assert all((OUT/x).is_file() and (OUT/x).stat().st_size for x in want)
    for p in M.glob("*.sha256"):
        for line in p.read_text().splitlines():
            expected,path=line.split(maxsplit=1)
            assert sha(OUT/path)==expected,(p,path)
    src=csvrows(OUT/"P387_component_audit/P387_Source_Ledger.csv")
    assert len(src)==32 and all(x["status"]=="FOUND" and sha(EX/x["path"])==x["sha"] for x in src)
    assert all(sha(p)==h for p,h in read(M/"panel_sources.json")["checks"].items())
    y=read(OUT/"raw/generation_cpu_status.json")
    assert y==dict(n=96,matched=96,gpu_h=0)
    real=read(OUT/"raw/stocks.json")
    assert len(real)==110 and sum(r["matching"] for r in real)==109
    for r in real:
        for e in r["arm"].values():
            if e.get("cif"):
                assert sha(e["cif"])==e["cif_sha"]
    qa=read(OUT/"raw/quality_counterexample.json")
    assert len(qa)==1 and all(x[1] for x in qa[0]["replication"]) and len(qa[0]["replication"])==2
    arms=csvrows(OUT/"P395_BCD_Factorial_Results.csv")
    counts=Counter(r["mode"] for r in arms)
    assert counts=={"fixed_candidate":96,"fixed_CPU_after_generation":96,"fixed_total_CPU":96}
    for phase in counts:
        rows=[x for x in arms if x["mode"]==phase]
        assert {tuple(int(row[k]) for k in ("B","C","D4")) for row in rows}==set(product(range(2),repeat=3))
        assert len({(r["target"],r["arm"]) for r in rows})==96
        assert all(0<=int(r["selected_unique"])<=3 and int(r["gpu_s"])==0 for r in rows)
        if phase!="fixed_candidate":
            assert all(float(r["logical_cpu_s"])<=25 or r["cut_selection"]=="True" for r in rows)
    gate=csvrows(OUT/"P395_Independent_Confirmation.csv")
    assert len(gate)==6 and all(r["status"]=="NOT_RUN" for r in gate)
    print("PASS",len(want),"named deliverables;",len(src),"historical files;",len(real),"paired P96;",
          len(arms),"factorial entries;",y["matched"],"generation parity; GPU 0")


if __name__=="__main__":
    main()
