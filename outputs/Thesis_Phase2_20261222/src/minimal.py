"""Only the squared residual changes relative to W47 numpy."""
import bench as b,inspect
b.fbatch=b.factory(b.Kernel.batch,1,0)
b.fnp=b.factory(b.reduce_np,1,0)
src=inspect.getsource(b.timed).replace("('N','K','F','FY','KY')","('Q','K','QY','KY')").replace("runmethod(a)","runmethod(a.replace('Q','F'))").replace("221247","221248").replace("raw/solver.csv","raw/minimal.csv")
exec(src,b.__dict__)
print(b.os.sched_getaffinity(0),b.threadpool_info(),flush=True)
b.timed(b.cases(),b.core.SLICES(relax_model='none'))
