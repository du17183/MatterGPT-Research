import os
import sys
import subprocess
import json
from p400_common import OUT,table
from P403_Budget_Controller import BudgetController as Controller,BudgetStop

D=OUT/"P403_physical_evaluation_budget"

def exercise(name):
    if name in ("exact","one_short","empty"):
        c=Controller({"exact":4,"one_short":3,"empty":0}[name])
        try:c.reserve(4)
        except BudgetStop:
            assert name!="exact" and c.used==0
            return c
        assert name=="exact"
        c.start(1);c.complete()
        c.start(3,batch=True,perturbation=True);c.complete()
        c.end(True)
        try:c.reserve(1)
        except BudgetStop:pass
        else:raise AssertionError
        assert c.used==4
        return c
    if name=="partial_retry":
        c=Controller(8)
        c.reserve(5)
        c.start(1);c.complete()
        c.start(2,batch=True,perturbation=True);c.complete(1,uncertain=False)
        c.end()
        c.reserve(5)
        c.start(1,retry=True);c.complete()
        c.start(4,batch=True,perturbation=True,retry=True);c.complete()
        c.end(True)
        r=c.recover(c.events)
        assert r["physical_scalar_evaluations"]==8 and r["failed_evaluations"]==1 and r["retry_evaluations"]==5
        return c
    if name=="nonfinite":
        c=Controller(7)
        c.reserve(5)
        c.start(1);c.complete()
        c.start(4,batch=True,perturbation=True,line=True);c.complete(2)
        c.end()
        assert c.used==5
        return c
    if name=="exception_uncertain":
        c=Controller(8)
        c.reserve(6)
        c.start(1);c.complete()
        c.start(3,batch=True,perturbation=True);c.complete(3,uncertain=True)
        c.end()
        r=c.recover(c.events)
        assert r["physical_lower_bound"]==1 and r["physical_scalar_evaluations"]==4
        return c
    if name=="cache_repeat":
        c=Controller(8)
        c.emit("fg",cache=False)
        c.reserve(4);c.start(4,batch=True,line=True);c.complete();c.end(True)
        c.emit("fg",cache=True)
        c.emit("solver",nfev=1,njev=1)
        r=c.recover(c.events)
        assert r["logical_fun_requests"]==2 and r["physical_scalar_evaluations"]==4 and r["cache_hits"]==1
        assert r["line_search_evaluations"]==4 and r["optimizer_njev"]==1
        return c
    if name=="duplicate_receipt":
        c=Controller(2)
        c.reserve(1);c.start(1);c.complete();c.end(True)
        try:c.recover(c.events+[dict(event="completed",n=1,failed=0)])
        except ValueError:return c
        raise AssertionError
    if name=="forbidden_partial_gradient":
        c=Controller(8)
        c.reserve(4);c.start(1);c.complete()
        try:c.end(True)
        except ValueError:
            c.end()
            return c
        raise AssertionError
    raise ValueError(name)

def crash(path,point):
    with open(path,"x") as journal:
        c=Controller(10,journal)
        c.reserve(6)
        if point=="mid_block":
            c.start(1);c.complete()
            c.start(3,batch=True,perturbation=True)
        elif point=="after_block":
            c.start(2,batch=True);c.complete()
        os._exit(41)

def recover():
    rows=[]
    for point,upper,lower in (("after_reserve",0,0),("mid_block",4,1),("after_block",2,2)):
        path=OUT/"raw"/f"fault_{point}.jsonl"
        p=subprocess.run([sys.executable,__file__,"crash",str(path),point])
        assert p.returncode==41
        events=[json.loads(s) for s in path.read_text().splitlines()]
        r=Controller.recover(events)
        assert (r.get("physical_scalar_evaluations",0),r["physical_lower_bound"])==(upper,lower)
        resumed=Controller(10,prior=upper)
        resumed.reserve(10-upper);resumed.start(10-upper);resumed.complete();resumed.end(True)
        assert resumed.used==10
        rows.append(dict(exit_code=p.returncode,case=point,result="PASS",**r,resumed_accounted=resumed.used,journal=str(path)))
    return rows

def main():
    results=[]
    for name in ("exact","one_short","empty","partial_retry","nonfinite","exception_uncertain","cache_repeat",
                 "duplicate_receipt","forbidden_partial_gradient"):
        c=exercise(name)
        path=OUT/"raw"/f"budget_{name}.json"
        path.write_text(json.dumps(c.events,indent=2)+"\n")
        results.append(dict(case=name,result="PASS",**c.recover(c.events),log=str(path)))
    table(D/"P403_Budget_Boundary_Tests.csv",results)
    table(D/"P403_Failure_Accounting.csv",[r for r in results if r["case"] in ("partial_retry","nonfinite","exception_uncertain")])
    table(D/"P403_Recovery_Accounting.csv",recover())
    print("Budget fault fixtures: 9 ledger cases and 3 genuine subprocess exits PASS")

if __name__=="__main__":
    if sys.argv[1:]==[]:main()
    else:crash(*sys.argv[2:])
