"""Lend otherwise reserved cores to the P96 queue with bounded stage pressure."""
from pathlib import Path
import sys

from adaptive_runtime import PROXY_NAMES
from staged_bootstrap import main as pipeline
from warm_tree import WarmTree


class PressureTree(WarmTree):
    geometry_slots=9

    def __init__(self,*args):
        super().__init__(*args)
        self.d4_in_flight=False

    def selector_command(self,*args,**kwargs):
        self.d4_in_flight=True
        try:
            return super().selector_command(*args,**kwargs)
        finally:
            self.d4_in_flight=False

    def eligible_loan(self,slot,core,ready,pending,running):
        if not (ready and self.device_done and pending):
            return False
        if self.policy=="static":
            return True
        if core==16:
            d4_warm=(self.context.parent/"selector_resident/tree/warm.json").exists()
            return not self.d4_in_flight and (d4_warm or pending>=3)
        lane=self.proxy.lanes[PROXY_NAMES[core]]
        if lane.is_ready():
            # One target pool can queue behind the proxy without starving geometry.
            return lane.backlog()<=3+min(3,pending//2)
        other=7 if slot==6 else 6
        return pending>=4 and other not in running


def main():
    policy=sys.argv.pop(1)
    if policy not in ("pressure","static"):
        raise ValueError(policy)
    generation=Path(sys.argv[4]).resolve()
    instance=None

    def factory(source,ref,out,mode):
        nonlocal instance
        instance=PressureTree(source,ref,out,mode,generation,policy)
        return instance

    def dispatch(*args):
        instance.dispatch(*args)

    return pipeline(dispatch=dispatch,bootstrap_class=factory)


if __name__=="__main__":
    main()
