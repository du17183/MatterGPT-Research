"""Observable continuation cost and bounded worker progress correction."""
from math import sqrt


def estimate(task,stage,observed,*,stages=True,update=True,uncertain=True):
    values=[task["init"], task["solve"], task["refine"]]
    if not stages:
        values=[task["pred"]/len(values)]*len(values)
    ratio=1.
    if stage and update:
        allocated=sum(values[:stage])
        performed=sum(observed[:stage])
        if allocated>1e-8:
            ratio=sqrt(min(2.,max(.5,performed/allocated)))
    downstream=(task["refinement_upper"] if uncertain else task["refine"])*ratio
    if not stages:
        downstream=task["pred"]/3*ratio
    return sum(values[stage:])*ratio, downstream
