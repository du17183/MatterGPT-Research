"""Inject only the admitted preprocessing mode into the frozen P410 worker."""
from pathlib import Path
from functools import lru_cache
import importlib.metadata as package_metadata
import json
import os
import sys


class StartupInput:
    def __init__(self,source,restore,mirror):
        self.source,self.restore,self.mirror=source,restore,mirror

    def __iter__(self):
        self.restore()
        imported=sys.modules.get("transformers")
        if imported is not None:
            assert Path(imported.__file__).is_relative_to(self.mirror)
        return iter(self.source)


def cold_start():
    mirror_path=os.getenv("P437_IMPORT_MIRROR")
    if mirror_path is None:return
    mirror=Path(mirror_path)
    assert (mirror/"transformers/__init__.py").is_file()
    assert "transformers" not in sys.modules
    sys.path.insert(0,str(mirror))
    fastpath=package_metadata.FastPath
    old=fastpath.__new__
    assert hasattr(old,"__wrapped__")
    fastpath.__new__=staticmethod(lru_cache(maxsize=1024)(old.__wrapped__))
    def restore():
        fastpath.__new__=staticmethod(old)
        print("Cold-start metadata cache restored before P96 trials",flush=True)
    sys.stdin=StartupInput(sys.stdin,restore,mirror)
    print("CPU startup mirror active, frozen dependency bytes unchanged",flush=True)


if __name__=="__main__":cold_start()

import objective_budget
from kernel import Kernel
from ordered_kernels import OrderedMetric
from p96_worker_audited import worker

RUN_FROZEN=objective_budget.run_fit


class ScalarMetric(OrderedMetric):
    def batch(self,pts,policy='ordered_c'):
        import numpy as np
        return np.concatenate([super(ScalarMetric,self).batch(pt[None,:],policy) for pt in pts])


def run_fit(fn,x,opt,decoder,arm,*args,**kwargs):
    protocol,tag=arm.split('_',1)
    if tag=='original':kernel=Kernel
    elif tag=='metric_scalar':kernel=lambda ctx:ScalarMetric(ctx,'numpy')
    elif tag in ('numpy','aot','loop','gather','compress','broadcast'):kernel=lambda ctx:OrderedMetric(ctx,tag)
    else:raise ValueError(f'Unsupported full P96 arm {tag}')
    old=objective_budget.Kernel
    objective_budget.Kernel=kernel
    try:
        return RUN_FROZEN(fn,x,opt,decoder,protocol+'_original',*args,**kwargs)
    finally:
        objective_budget.Kernel=old


if __name__=='__main__':
    objective_budget.run_fit=run_fit
    worker(Path(sys.argv[1]))
