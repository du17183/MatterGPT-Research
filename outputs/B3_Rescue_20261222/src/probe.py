from bench import *
mul=ct.CDLL('./build/p.so').mul
mul.argtypes=[ct.c_int]*3+[ct.c_void_p]*3
def delta(a,b):
 t=a@b;u=np.empty_like(t,order='C')
 aa,bb=map(np.ascontiguousarray,(a,b))
 mul(*aa.shape,b.shape[1],aa.ctypes.data,bb.ctypes.data,u.ctypes.data)
 return np.sum(t!=u),np.sum(diff(t,u))
for l,case in enumerate(cases()):
 x,opt,meta=get(case);c=Context(opt['args'],opt);M,p=materialize(c,x[None],'Y');a=c.U@p[0];h=a@M[0];z=c.tree.lift(a)
 if not l:print({k:(getattr(v,'shape',None),str(v)[:35]) for k,v in vars(c).items()});print(c.tree.plans)
 print(len(c.U),c.U.strides,*[int(y) for i,j in ((c.U,p[0]),(a,M[0]),(h,a.T),(z,c.L)) for y in delta(i,j)])
