"""Reservations for complete FG, with conservative replay after process loss.

Budget counts objective rows dispatched to the numerical evaluator. A dispatcher
returns a per-row finite mask or raises. A journal observer can fsync each event.
An unclosed dispatched block is charged at its upper bound during recovery.
"""
from collections import Counter
import json
import os


class BudgetStop(Exception):
    pass


class BudgetController:
    def __init__(self, capacity=None, journal=None, prior=0):
        if (capacity is not None and capacity < prior) or prior < 0:
            raise ValueError("invalid recovered budget")
        self.capacity=capacity
        self.used=prior
        self.reserved=0
        self.dispatch=0
        self.events=[]
        self.journal=journal

    def emit(self, event, n=0, **fields):
        row=dict(event=event,n=n,**fields)
        self.events.append(row)
        if self.journal is not None:
            self.journal.write(json.dumps(row,allow_nan=False)+"\n")
            self.journal.flush()
            os.fsync(self.journal.fileno())

    def reserve(self,n):
        if n < 1 or self.reserved:
            raise ValueError("requires one positive, complete, non-overlapping group")
        if self.capacity is not None and self.used+n > self.capacity:
            self.emit("denied",n)
            raise BudgetStop
        self.emit("reserved",n)
        self.reserved=n

    def start(self,n, *, batch=False, perturbation=False, line=False, retry=False):
        if self.dispatch or n < 1 or n > self.reserved:
            raise ValueError("invalid dispatch")
        self.emit("dispatch",n,batch=batch,perturbation=perturbation,line=line,retry=retry)
        self.dispatch=n
        self.used+=n
        self.reserved-=n

    def complete(self,failed=0,*,uncertain=False):
        if not self.dispatch or not 0<=failed<=self.dispatch:
            raise ValueError("invalid dispatch completion")
        self.emit("completed",self.dispatch,failed=failed,uncertain=uncertain)
        self.dispatch=0

    def end(self,complete=False):
        if self.dispatch or (complete and self.reserved):
            raise ValueError("cannot commit incomplete work")
        self.emit("commit" if complete else "released",self.reserved)
        self.reserved=0

    @staticmethod
    def recover(events):
        """Fold exact rows for successful blocks and bound uncertainty separately."""
        counts=Counter()
        pending=None
        reserved=0
        for r in events:
            event,n=r["event"],r["n"]
            if event=="reserved":
                if reserved or pending or n<1:raise ValueError("bad reservation log")
                reserved=n
            elif event=="dispatch":
                if pending or not 0<n<=reserved:raise ValueError("bad dispatch log")
                reserved-=n
                pending=r
                counts["physical_scalar_evaluations"]+=n
                counts["batch_invocations"]+=int(r["batch"])
                counts["perturbation_evaluations"]+=n*int(r["perturbation"])
                counts["line_search_evaluations"]+=n*int(r["line"])
                counts["retry_evaluations"]+=n*int(r["retry"])
            elif event=="completed":
                if pending is None or n!=pending["n"] or not 0<=r["failed"]<=n:
                    raise ValueError("bad completion log")
                counts["failed_evaluations"]+=r["failed"]
                counts["uncertain_executed_rows"]+=n*int(r["uncertain"])
                pending=None
            elif event in ("released","commit"):
                if pending or n!=reserved or (event=="commit" and n):
                    raise ValueError("bad group close log")
                reserved=0
            elif event=="denied":
                if reserved or pending:raise ValueError("bad denial log")
                counts["rejected_complete_fg"]+=1
            elif event=="fg":
                counts["logical_fun_requests"]+=1
                counts["gradient_requests"]+=1
                counts["cache_hits"]+=int(r["cache"])
            elif event=="solver":
                counts["optimizer_nfev"]=r["nfev"]
                counts["optimizer_njev"]=r["njev"]
            else:
                raise ValueError("unknown journal event "+event)
        if pending is not None:
            counts["uncertain_executed_rows"]+=pending["n"]
        counts["physical_lower_bound"]=counts["physical_scalar_evaluations"]-counts["uncertain_executed_rows"]
        counts["unused_reservation_to_release"]=reserved
        return dict(counts)
