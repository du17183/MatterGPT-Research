from import_cost import *
sys.path.insert(0,str(B/'I11'))
from algorithm import defer,choose
from time import perf_counter
if __name__=='__main__':
 from importlib import import_module
 t=perf_counter()
 if sys.argv[1]=='lazy':
  p=choose();trace,old=defer()
 measure('b3')
 t=perf_counter()-t
 best={'wall':t,'loaded':'matplotlib.pyplot' in sys.modules}
 if 'trace' in globals():
  builtins=import_module('builtins');builtins.__import__=old
  assert len(trace)>=2
  best.update(plan=p,events=trace.copy())
  from slices import core
  assert core.plt.figure is import_module('matplotlib.pyplot').figure
  import inspect
  assert callable(core.get_dimensionality_larsen)
  best.update(fallback_plt=True)
 print(json.dumps(best))

