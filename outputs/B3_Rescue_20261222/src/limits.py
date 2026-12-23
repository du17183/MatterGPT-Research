from solver import *
# Independent strict driver at small complete-group boundaries.
# No edit to the original. Only guard optional nfev serialization after premature denial.
code=inspect.getsource(generic)
assert code.count(',nfev=inner[0].nfev,fg=')==1
local={}
exec(code.replace(',nfev=inner[0].nfev,fg=',',nfev=inner[0].nfev if inner else 0,fg='),map_exact.__globals__,local)
safe=local['generic']
dec=core.SLICES(relax_model='none')
with open('raw/cap.csv','w') as f:
 for case in cases():
  x,opt,meta=get(case);b=len(x)+1
  for label,cap in zip(['zero','short','first','second_short','second','plus'],[0,b-1,b,2*b-1,2*b,3*b+1]):
   _,h=direct('Replay','hard',dec,x,opt,limit=cap)
   args=x,opt,None,cap,dec,D0/'build/work','A2'
   issue=0
   try:z,y,info,w=map_exact(*args)
   except IndexError as exc:
    import traceback
    assert cap<b and 'nfev=inner[0].nfev' in traceback.format_exc()
    z,y,info,w=safe(*args);issue=1
   q=dict(physical=w['rows'],fg=w['fg'],denied=w['denied'],states=w['trace'],objective_sha=w['values'],x_end=digest(z),final_grad=digest(info['grad']),f_sha=digest(y) if y is not None else None,task=str(info['task']),warn=int(info['warnflag']),nit=int(info['nit']))
   errors=[k for k in keys if q[k]!=h[k]]
   record(f,meta|dict(label=label,cap=cap,report_guard=issue,exact=int(not errors),differ='|'.join(errors))|{k:h[k] for k in keys})
   assert h['physical']<=cap and h['physical']==b*h['fg']
