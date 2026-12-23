"""Check uniqueness through P96 CIF elemental formulas after strict byte matching."""
import csv
import re
from collections import Counter
from math import gcd
from functools import reduce
from pathlib import Path

from common_s01 import MAN,OUT,read,csvwrite

P=OUT/"P383_real_async_benchmark"
roster={x["case_id"]:x for x in read(MAN/"benchmark_roster.json")}
checks=[]
for row in read(P/"correctness/batch.json")["actual_results"]:
    if row["status"]!="UNIQUE_CIF":
        continue
    path=Path(row["cif"])
    content=path.read_text()
    formula=re.search(r"^_chemical_formula_sum\s+(.*)$",content,re.M).group(1)
    values=Counter()
    for elem,n in re.findall(r"([A-Z][a-z]?)\s*([\d.]+)",formula):
        v=float(n)
        assert v.is_integer()
        values[elem]+=int(v)
    factor=reduce(gcd,values.values())
    reduced=",".join(f"{k}:{v//factor}" for k,v in sorted(values.items()))
    expected=roster[row["case"]]["composition"]
    checks.append(dict(case=row["case"],cif=reduced,expected=expected,exact=reduced==expected,file=str(path)))
assert all(x["exact"] for x in checks) and len({x["cif"] for x in checks})==len(checks)
csvwrite(P/"preserved_composition_uniqueness.csv",checks)
print(len(checks),"frozen reasonable CIFs have distinct elemental compositions")
