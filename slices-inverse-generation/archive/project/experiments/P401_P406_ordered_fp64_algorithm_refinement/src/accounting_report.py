"""Generate audited copies of per-run counter columns. Raw logs are immutable."""
import csv
from p400_common import OUT,table

def main():
    scopes=(
        (403,"Native_Stop_Semantics"),(403,"Strict_Budget_Results"),
        (405,"Budget_Results"),(406,"Budget_Control_Results")
    )
    for stage,name in scopes:
        root=next(OUT.glob(f"P{stage}_*"))
        path=root/f"P{stage}_{name}.csv"
        with path.open() as stream:
            rows=list(csv.DictReader(stream))
        for r in rows:
            old=r.get("cache_hits_raw",r.get("cache_hits"))
            r["cache_hits_raw"]=old or ""
            if old is not None and old!="":
                r["cache_hits"]=int(old)-int(r.get("rejected_complete_fg") or 0)
                assert r["cache_hits"]>=0
        table(path,rows)

if __name__=="__main__":
    main()
