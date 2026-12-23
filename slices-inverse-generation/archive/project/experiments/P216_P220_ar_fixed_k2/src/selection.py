"""Terminal decisions using the original query and exact reference object."""
from math import isfinite

TOLERANCE = (.35,.50)
MIN_GAIN = .02
MAX_COMPONENT_LOSS = .10


def errors(row):
    x = row.get("eform_error"), row.get("gap_error")
    return tuple(v/s for v,s in zip(x,TOLERANCE,strict=True)) if all(v is not None and isfinite(v) for v in x) else None


def quality(row):
    value = errors(row)
    return value is not None and row["valid"] and row["c2_pass"] and row["native_pass"]


def score(row):
    return sum(errors(row))/2 if quality(row) else float("inf")


def reject_reason(reference, challenger):
    if not quality(challenger):
        return "failed_geometry_or_prediction"
    if reference["valid"] and reference["relax"] and not challenger["relax"]:
        return "relaxation_guard"
    if not quality(reference):
        return None
    a,b = errors(reference), errors(challenger)
    if any(y-x>MAX_COMPONENT_LOSS for x,y in zip(a,b,strict=True)):
        return "component_guard"
    if score(reference)-score(challenger)<MIN_GAIN:
        return "no_minimum_gain"
    return None


def choose(reference, alternatives):
    audit = [(row,reject_reason(reference,row)) for row in alternatives]
    eligible = [row for row, reason in audit if reason is None]
    if not eligible:
        return reference, {"fallback":True,"successful_fallback":bool(reference["valid"]),
                           "reasons":{r["id"]:v for r,v in audit}}
    winner=min(eligible,key=lambda row:(score(row),row["id"]))
    return winner, {"fallback":False,"successful_fallback":False,
                    "reasons":{r["id"]:v or "eligible" for r,v in audit}}


def cost(row):
    return sum(row[field] for field in ("generation_share_s","endpoint_check_s","reconstruction_s","p0_s","alignn_s","metric_s"))


def funded_prefix(reference, alternatives, budget):
    # Replayed cost is based on measured finished jobs, which provides a
    # component-work estimate. A live run must reserve/charge attempted work.
    if cost(reference)>budget+1e-9:
        raise ValueError("AR budget cannot fund its own shared reference")
    chosen=[reference]
    used=cost(reference)
    for row in alternatives:
        new=used+cost(row)
        if new>budget+1e-9:
            break
        chosen.append(row)
        used=new
    return chosen,used
