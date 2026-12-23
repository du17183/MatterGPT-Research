"""Map archived mechanism and verdict files without converting status mentions to claims."""
from collections import defaultdict
import csv
import json
from pathlib import Path

R=Path(__file__).resolve().parents[1]
def read(p, delimiter=","):
    with p.open(newline="") as f:return list(csv.DictReader(f,delimiter=delimiter))
def write(p, rows):
    with p.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    a=read(R/"P370_Historical_Evidence_Ledger.csv")
    values=read(R/"P370_Historical_Stop_Reassessment.csv")
    notes=read(R/"manifests/reopened.tsv","\t")
    write(R/"P370_Reopened_Directions.csv",notes)
    stage_artifacts=defaultdict(list)
    for r in a:
        stage_artifacts[r["stage"]].append(r)
    stage_status=defaultdict(list)
    for r in values:
        stage_status[r["stage"]].append(r)
    result=[]
    for key,rows in stage_artifacts.items():
        def group(rtype, labels):
            rr=[r for r in rows if r["artifact_type"]==rtype and any(label in r["artifact"].lower().split("/")[-1] for label in labels)]
            return " | ".join(z["artifact"] for z in rr[:16])
        approvals=[r for r in stage_status[key] if r["original_status"] in ("GO","CONDITIONAL_GO")]
        stops=[r for r in stage_status[key] if "STOP" in r["original_status"] or r["original_status"] in ("NO_GO","INCONCLUSIVE","BLOCKED")]
        result.append(dict(stage=key,mechanism_paths=group("report",("mechanism","algorithm","design","protocol","method","implementation")),
           source_paths=group("source",("train","pilot","core","reconstruct","worker","audit","run","bench","parser")),
           raw_result_paths=group("raw_table",("result","raw","paired","pilot","generation","independent")),
           closest_work_paths=group("report",("prior","literature","related","novelty")),
           positive_mentions=json.dumps([f"{r['source']}:{r['line']} {r['excerpt'][:170]}" for r in approvals[:8]],ensure_ascii=False),
           negative_mentions=json.dumps([f"{r['source']}:{r['line']} {r['excerpt'][:170]}" for r in stops[:8]],ensure_ascii=False),
           unresolved="Read exact mechanism and supporting receipts. Cross-cohort status mentions are not pooled.",
           next_baseline=group("report",("baseline","ablation","prereg","comparison")),
           gate="manual map A/B/C/D/E/H06–H13 when applicable; otherwise historical scope retained"))
    write(R/"P364_Incremental_Map.csv",result)
if __name__=="__main__":main()
