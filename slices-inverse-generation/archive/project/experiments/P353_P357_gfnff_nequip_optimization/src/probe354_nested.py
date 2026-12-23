"""Measure disjoint intervals inside the actual calculator using the same frozen states."""
from collections import Counter
from functools import wraps
from statistics import median
from time import perf_counter_ns
import numpy as np
from common353 import B,csvout,read,put
from probe354 import atoms_from

def measure(calc,panel):
    import nequip.integrations.ase as ase_module
    from nequip.data import AtomicDataDict
    components=Counter()
    def meter(which,fn):
        @wraps(fn)
        def inner(*args,**kwargs):
            start=perf_counter_ns()
            try:return fn(*args,**kwargs)
            finally:components[which]+=perf_counter_ns()-start
        return inner
    original_from_ase=ase_module.from_ase
    original_to=AtomicDataDict.to_
    original_call=calc.call_model
    original_transforms=calc.transforms
    outputs=[]
    for case in panel:
        c=case["case"]
        for position in ("first","last"):
            a=atoms_from(case[position])
            calc.calculate(a,properties=["forces","stress"])
            truth={k:v.copy() for k,v in calc.results.items() if k in ("forces","stress","energy")}
            details=[]
            ase_module.from_ase=meter("input_ns",original_from_ase)
            AtomicDataDict.to_=meter("to_cpu_ns",original_to)
            calc.call_model=meter("model_ns",original_call)
            calc.transforms=[meter("neighbor_ns" if "Neighbor" in type(t).__name__ else "mapper_ns",t) for t in original_transforms]
            try:
                for _ in range(3):
                    components.clear()
                    t=perf_counter_ns()
                    calc.calculate(a,properties=["forces","stress"])
                    all_=perf_counter_ns()-t
                    yes=all(calc.results[k].tobytes()==v.tobytes() for k,v in truth.items())
                    details.append(dict(total_ns=all_,remainder_ns=all_-sum(components.values()),bitwise=yes,**components))
            finally:
                ase_module.from_ase=original_from_ase
                AtomicDataDict.to_=original_to
                calc.call_model=original_call
                calc.transforms=original_transforms
            q=sorted(details,key=lambda item:item["total_ns"])[1]
            assert q["remainder_ns"]>=0
            outputs.append(dict(case_id=c["case_id"],stratum=c["stratum"],state=position,**q))
    return outputs

def main():
    from slices.relax_backends import get_calculator
    from statistics import median
    import json
    calc,_=get_calculator("S","cpu")
    out=measure(calc,read(B/"paired_states.json"))
    assert len(out)==90 and all(z["bitwise"] for z in out)
    csvout(B/"P354_Exact_ASE_Timing.csv",out)
    total=sum(x["total_ns"] for x in out)
    terms=("input_ns","neighbor_ns","to_cpu_ns","mapper_ns","model_ns","remainder_ns")
    aggregate=dict(n=len(out),phase_fractions={k:sum(x.get(k,0) for x in out)/total for k in terms},
                   median_ms={k:median(x.get(k,0) for x in out)*1e-6 for k in terms+("total_ns",)})
    put(B/"exact_ase_timing_summary.json",json.dumps(aggregate,indent=2))
    print(aggregate)
if __name__=="__main__":main()
