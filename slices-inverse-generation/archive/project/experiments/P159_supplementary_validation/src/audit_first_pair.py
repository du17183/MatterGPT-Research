"""Verify pairing and interval implementation on the completed early control/event pair."""
from stats import stage_evidence, reproducible_intervals, METRICS, TARGETS
import numpy as np

scope="screen159501"
a,ap,_,_=stage_evidence(scope+"_E1C","E1C")
b,bp,_,_=stage_evidence(scope+"_E2","E2")
assert ap==bp
groups=sorted(k for k,m in a if m=="RAW")
labels=[(TARGETS[k]["size_stratum"],TARGETS[k]["property_stratum"]) for k in groups]
strata=[np.flatnonzero([label==z for label in labels]) for z in sorted(set(labels))]
for mode,m in METRICS:
    r=reproducible_intervals([float(a[k,mode][m]) for k in groups],[float(b[k,mode][m]) for k in groups],14,
                            -.05 if m=="geometry" else -.02,"relative" if m=="geometry" else "absolute",strata)
    print(mode,m,r["groups"],r["absolute_event_minus_base"],r["simultaneous_low"],r["simultaneous_high"],
          r["relative_event_minus_base"],r["relative_simultaneous_low"],r["relative_simultaneous_high"],
          r["noninferiority"],r["established_inferior"],flush=True)
