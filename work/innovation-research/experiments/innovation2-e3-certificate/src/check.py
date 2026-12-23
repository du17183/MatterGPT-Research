from paths import *
def one(stage):
 tasks,pts=data(stage);ids,pairs=unique(tasks)
 m=freeze();c=collections.Counter()
 st={method:{k:Record(x,method,m,c)for k,x in pts.items()}for method in 'DF'}
 def label(arm,a,b):
  y=st[arm];u,v=y[a],y[b]
  if u.n!=v.n:return 'size'
  return 'fallback' if u.z is None or v.z is None or kernel.lattice(u.z.ctypes.data,v.z.ctypes.data) else 'reject'
 extra=[];native=read(R/(stage+'_upper.csv'))
 for row in native:
  a=row['a'];b=row['b'];d,f=[label(code,a,b)for code in 'DF']
  assert not(int(row['ok']) and (f!='fallback' or d!='fallback'))
  if d=='reject' and f=='fallback':
   assert row['state']=='lattice'
   extra.append(dict(target=row['target'],src=a,dst=b,elapsed_upper_ns=row['elapsed_ns']))
 timed=read(R/(stage+'_per_target.csv'));trials=read(R/(stage+'_trials.csv'))
 e=np.array([sum(int(z['elapsed_upper_ns']) for z in extra)])/1e6
 summary=[]
 for code in 'ABCDEF':
  t=[z for z in trials if z['method']==code]
  def vals(key):return np.array([int(x[key]) for x in t])
  def comps(key):return [sum(int(x[key])for x in timed if x['method']==code and x['rep']==r['rep'])/1e6 for r in t]
  summary.append(dict(stage=stage,method=code,ms=float(np.median(vals('ns'))/1e6),prep_ms=float(np.median(comps('prep_ns'))),match_ms=float(np.median(comps('search_ns'))),directed_full=(2*len(pairs)if code=='A'else int(vals('native')[0])),**{k:int(vals(k)[0])for k in ['delayed','recovered','size_skip','lattice_skip']}))
 emit(R/(stage+'_breakdown.csv'),summary)
 if extra:emit(R/(stage+'_extra.csv'),extra)
 allrows=read(R/(stage+'_consistency.csv'))
 assert len(set(r['digest'] for r in allrows))==1 and all(int(r['errors'])==0 for r in allrows)
 assert len(allrows)==19 and len(trials)==18
 assert len(extra)==summary[-1]['directed_full']-summary[3]['directed_full']
 z=summary[-1];base=summary[3]['ms'];ans=dict(stage=stage,count=len(extra),time_proxy=float(e[0]),needed_ms_to_10=z['ms']-.9*base,remaining_proxy_ms=z['ms']-e[0],potential_reduction=100*(1-(z['ms']-e[0])/base))
 save(R/(stage+'_recheck.json'),ans);print(ans)
if __name__=='__main__':
 pin()
 for name in ['base','plan','metric','locked']:check(C/(name+'.sha256'))
 for a in ('b14','q01'):one(a)
 print('PASS')
