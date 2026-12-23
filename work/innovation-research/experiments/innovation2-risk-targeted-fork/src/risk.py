"""Audit a fixed prefix-stage risk rule against the archived three-delivery ceiling."""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "innovation2-early-graph-assignment/src"))
from assignment import class_key
from upper import observation_records, q01, q07, read, save

RISK_EDGE = 4
MAX_CLASSES = 3


def cut_of(sequence):
    return next(i for i,w in enumerate(sequence) if w.isdecimal())


def panel_words(panel):
    words = [row["slices"].split() for row in panel.rows]
    cut = cut_of(words[0])
    assert all(cut_of(seq) == cut and seq[:cut] == words[0][:cut] for seq in words)
    return words,cut


def marks(words, cut, edge):
    edge_prefixes = [tuple(s[:cut+3*min(edge, (len(s)-cut)//3)]) for s in words]
    classes = {class_key(seq,cut) for seq in edge_prefixes}
    return dict(classes=len(classes), prefixes=len(set(edge_prefixes)),
                already_finished=sum(len(s)<cut+3*edge for s in words))


def risk_row(panel):
    rows,cut = panel_words(panel)
    visible={step:marks(rows,cut,step) for step in (2,RISK_EDGE,8)}
    actual,pairs,subsets,_ = observation_records(panel)
    oracle=max(subsets.values())
    n_ok=sum(actual.values())
    low=visible[RISK_EDGE]["classes"]<=MAX_CLASSES
    return dict(target=panel.target["structure_group"],composition=panel.target["composition"],
                g2=visible[2]["classes"],g4=visible[4]["classes"],g8=visible[8]["classes"],
                t4=visible[4]["prefixes"],signal=low,underfilled=oracle<3,oracle=oracle,
                ideal_shortage=max(0,3-n_ok), structural_repeat_deficit=min(3,n_ok)-oracle,
                actual_reasonable=n_ok, completed_at_checkpoint=visible[4]["already_finished"])


def summarize(rows):
    d=Counter((row["signal"],row["underfilled"]) for row in rows)
    pairs=list(product([r["g4"] for r in rows if r["underfilled"]],
                       [r["g4"] for r in rows if not r["underfilled"]]))
    return dict(count=len(rows), true_pos=d[True,True],false_pos=d[True,False],
                false_neg=d[False,True],true_neg=d[False,False],
                g4_ordinal_auc=mean((a<b)+.5*(a==b) for a,b in pairs) if pairs else None)


if __name__=="__main__":
    collected=defaultdict(list)
    for panel in list(q01())+list(q07("pilot"))+list(q07("holdout")):
        collected[panel.name].append(risk_row(panel))
    result={k:dict(summary=summarize(v),targets=v) for k,v in collected.items()}
    assert sum(x["underfilled"] for x in result["Q01"]["targets"])==17
    save(ROOT/"raw/risk-audit.json",result)
    print(json.dumps({k:v["summary"] for k,v in result.items()},ensure_ascii=False,indent=2))
