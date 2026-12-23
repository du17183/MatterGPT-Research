"""Diagnostic temporal bound. No scheduling experiment or extrapolation."""
from history import *
def main():
 data=read(A/'blocks.json')
 orig=list(csv.DictReader((A/'paths.csv').open()))
 pathidx={(r['block'],r['arm']):r for r in orig}
 single=[];loads=[]
 rows=list(csv.DictReader((A/'pairs.csv').open()))
 for r in rows:
  k=r['block'];g=data[k+':0'];u=g['auto'];s=g['six'];f=g['fixed']
  def get(n,q):return float(pathidx[k,n][q])
  time_cap=u['unique']*f['seconds']/(1.1*f['unique'])
  b=get('auto','b');tail=u['seconds']-b
  # Only delivered pools constrain the measured finish time.
  diff=s['seconds']-u['seconds'];lead=get('six','b')-b
  change=get('six','tail_after_b')-tail
  assert tail>=0 and abs(diff-lead-change)<1e-7
  z=dict(block=k,profile=r['profile'],U_fixed=f['unique'],U_auto=u['unique'],B_auto=b,T_auto=u['seconds'],T_max=time_cap,margin=time_cap-u['seconds'],
         tail=tail,margin_if_zero_tail=time_cap-b,needs_earlier_b3=(b>=time_cap),even_zero_tail_pct=100*(u['unique']*f['seconds']/f['unique']/b-1),
         B_six=get('six','b'),tail_six=get('six','tail_after_b'),wait_fixed=get('fixed','d4_wait'),wait_six=get('six','d4_wait'),wait_auto=get('auto','d4_wait'),
         from_six=diff,b3_end_advance=lead,tail_reduction=change,
         fixed_count_ratio=u['unique']/f['unique'],time_ratio=f['seconds']/u['seconds'],
         fixed_gain=100*(u['rate']/f['rate']-1),guard=r['guard']=='True')
  single.append(z)
 for load in ['ref','small','large','cpu3','ck2','ck3']:
  x=[v for v in single if v['profile']==load]
  if not x:continue
  loads.append(dict(profile=load,n=len(x),need_earlier=sum(v['needs_earlier_b3'] for v in x),
   **{q:st.mean(v[q] for v in x) for q in ('T_auto','B_auto','tail','wait_fixed','wait_six','wait_auto','from_six','b3_end_advance','tail_reduction')}))
 write('conditional_limits.csv',single);write('limits_by_load.csv',loads)
 print('Conditional bottlenecks',[(u['block'],round(u['margin'],3),round(u['margin_if_zero_tail'],3)) for u in single if u['margin']<=0])
if __name__=='__main__':main()
