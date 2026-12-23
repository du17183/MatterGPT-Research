"""W45-only, process-local pair for frozen original Kernel. No global SLICES/GC changes."""
from runtime44 import *
from types import FunctionType
from contextlib import contextmanager
import threading,gc
def bind(fn, **names):
    # Share the exact function code, overriding only the named dependencies in a private namespace.
    replacement=FunctionType(fn.__code__,fn.__globals__|names,fn.__name__,fn.__defaults__,fn.__closure__)
    replacement.__kwdefaults__=fn.__kwdefaults__
    return replacement
class Resident:
    def __init__(self):
        t=clock();u=time.process_time()
        self.pid=os.getpid()
        self.tid=threading.get_ident()
        self.busy=False
        self.runs=0;self.bound=0;self._fits={}
        self.pair=(core.SLICES(relax_model='none'),core.SLICES(relax_model='none'))
        self.saved=[vars(item).copy() for item in self.pair]
        assert all(not isinstance(v,(list,dict,np.ndarray,set)) for d in self.saved for v in d.values())
        assert all(item.relaxer is None for item in self.pair)
        self.init=bind(Kernel.__init__,SLICES=self.borrow)
        class Rebound(Kernel):
            pass
        Rebound.__init__=self.init
        self.kernel=Rebound
        self.startup=clock()-t;self.core=time.process_time()-u
    def borrow(self,*,relax_model):
        assert self.busy and relax_model=='none' and self.bound<2
        self.bound+=1
        return self.pair[self.bound-1]
    def clean(self):
        return all(vars(o).keys()==d.keys() and all(vars(o)[k] is v for k,v in d.items()) for o,d in zip(self.pair,self.saved))
    @contextmanager
    def lease(self):
        if self.busy or self.pid!=os.getpid() or self.tid!=threading.get_ident():
            raise RuntimeError('one owner, one solver at a time')
        assert self.clean() and gc.isenabled()
        self.busy=True;self.bound=0
        try:
            yield
            assert self.bound==2
        finally:
            # Detach per-request get_coordinates closure even on denial, non-finite error or exception.
            for obj,baseline in zip(self.pair,self.saved):
                vars(obj).clear();vars(obj).update(baseline)
            self.busy=False;self.runs+=1
            assert self.clean()
    def driver(self,original=run_fit):
        if original not in self._fits:
            assert original.__globals__['Kernel'] is Kernel
            self._fits[original]=bind(original,Kernel=self.kernel)
        return self._fits[original]
    def fit(self,*args,original=run_fit,**kw):
        with self.lease():return self.driver(original)(*args,**kw)
