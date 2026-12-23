"""Verify the target-lock scope against historical manifests without evaluating endpoints."""
from collections import Counter
from pathlib import Path
import re
from p141core import DATA, EXP, MAN, ROOT, SUB, composition, gzip_rows, read, save, sha, table

if __name__=="__main__":
    f=SUB[145]/"final_holdout_sealed.json"
    lk=read(MAN/"holdout_lock.json")
    assert sha(f)==lk["sha256"]
    final=read(f)
    ids={r["target_id"] for r in final}
    comp={r["composition"] for r in final}
    assert len(ids)==len(comp)==lk["n"]
    for k,path in (("A","dataset_A_snapshot.jsonl.gz"),("B","dataset_B_events.jsonl.gz"),("C","dataset_C_preferences_v2.jsonl.gz")):
        cmp={composition(r.get("composition",r.get("comp"))) for r in gzip_rows(DATA/path)}
        assert not cmp&comp,(k,len(cmp&comp))
    for field in ("validation_targets","discovery_targets"):
        s=read(MAN/(field+".json"))
        assert not ids&{r["target_id"] for r in s} and not comp&{r["composition"] for r in s}
    matches=[]; seen=[]
    for q in EXP.iterdir():
        m=re.match(r"^P(\d+)",q.name)
        if not m or not 117<=int(m[1])<=140:continue
        for d in (q, q/"manifests",q/"reports"):
            if not d.is_dir():continue
            for p in d.iterdir():
                if not p.is_file() or p.suffix not in (".md",".json",".csv",".tsv") or p.stat().st_size>30_000_000:
                    continue
                v=p.read_text(errors="replace")
                agm=set(re.findall(r"\bagm\d{9}\b",v))
                got=agm&ids
                seen.append(dict(path=str(p),sha256=sha(p),known_alex_ids=len(agm),overlap=len(got)))
                matches.extend((str(p),x) for x in got)
    table(MAN/"late_historical_target_sources.csv",seen)
    omitted={ "non-indexed experiment assets": "Not claimed",
             "input training membership of published evaluators": "UNKNOWN",
             "negative evidence limited to audited receipts and composition groups": True}
    save(MAN/"disjointness_proof.json",dict(status="PASS" if not matches else "AUDIT_CONFLICT",final_groups=len(final),
         final_vs_training_ABC=0,final_vs_earlier_target_rosters=0,additional_records_read=len(seen),hits=matches,scope=omitted))
    assert not matches
