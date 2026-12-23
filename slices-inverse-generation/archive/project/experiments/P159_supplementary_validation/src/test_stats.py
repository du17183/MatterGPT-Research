"""Sanity tests for the paired inference and frozen metrics ingestion."""
from core159 import P159
from stats import stage_evidence, reproducible_intervals
import numpy as np

a,b,c,d = stage_evidence("quality_cpu_B1","B1",P159/"data")
assert len(a)==512 and sum(c.values())==sum(d.values())==len(b)==2048
assert np.isclose(sum(float(r["valid"]) for r in a.values() if r["selection"]=="RAW")/256,0.8916015625)
for sequence, pass_ni in (([1,1,1,1],True),([0,0,0,0],False)):
    diff = reproducible_intervals([1,1,1,1],sequence,14,-.02,"absolute",[[0,1],[2,3]])
    assert diff["noninferiority"] == pass_ni and diff["established_inferior"] != pass_ni
print("PASS: 256 frozen groups, 2,048 requests, raw/D4 keying, positive and negative paired bounds")
