"""Replay all arithmetic from unmodified endpoint receipts. No model, no fitting."""
from metrics import *
import collections, itertools
P=read(B/'config/protocol.json');names=P['arms']
def write(file,arr):
 if arr:
  keys=list(dict.fromkeys(k for r in arr for k in r))
  with (A/file).open('w') as f:
   z=csv.DictWriter(f,fieldnames=keys);z.writeheader();z.writerows(arr)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def details(bl,k,n):
 p=root(bl,k,n);g=p.with_name(p.name+'-generate');start=read(p/'runtime.json')['start']
 rg=p/'resident_workers/shared';geo=read(rg/'deferred.json')
 costs=dict(geom_s=geo['elapsed'],geo_plt=geo['plt'],ready=read(rg/'ready.json')['ready']-start)
 if n not in ('fixed','six'):
  for l in ['p0','alignn']:
   j=read(p/f'{l}-resident/worker-1/deferred.json')
   costs.update({l+'_s':j['elapsed'],l+'_plt':j['plt'],l+'_sk':j['sklearn']})
 axes=['p0','alignn','d4'];evaluations=[read(t) for t in sorted(p.glob('pool_*/evaluation_runtime.json'))]
 for l in axes:
  events=[v[l] for v in evaluations if l in v and v[l] and 'end' in v[l]]
  if events:costs.update({l+'_first':min(z['end'] for z in events)-start,l+'_last':max(z['end'] for z in events)-start})
 assert not read(p/'startup_schedule.json')['errors']
 slots=[];sigs=[];matches=[]
 for i in range(8):
  pool=p/f'pool_{i:03d}';v=read(pool/'queue.json')
  b=root(bl,k,'six')/pool.name
  old=read(b/'queue.json')
  if n!='fixed':
   assert ref.compact_trace(v)==ref.compact_trace(old)
   t=read(g/f'proposal-ledger/{i:03d}.json');q=read(b.parent.with_name(b.parent.name+'-generate')/f'proposal-ledger/{i:03d}.json')
   assert t['selected']==q['selected'] and ref.compact_trace(t['proposals'])==ref.compact_trace(q['proposals'])
  else:
   q=read(b.parent.with_name(b.parent.name+'-generate')/f'proposal-ledger/{i:03d}.json')
   assert ref.compact_trace(v)==ref.compact_trace(q['proposals'][:3])
  records=read(pool/'evaluation/work/endpoint_records.json')
  pr=read(pool/'pools.json')[0] if (pool/'pools.json').exists() else {}
  for j,h in enumerate(v):
   folder=pool/f'draw-{j:03d}'
   rr=read(pool/f'draw-{j:03d}.runtime.json')
   reached=(folder/'receipt.json').exists()
   if reached:
    rec=read(folder/'receipt.json')
    assert rec['arm']=='b3'
   else:
    assert rr['outcome']=='GENERATION_FILTER' and not rr['log'],(folder,rr)
    rec=dict(status=rr['outcome'])
   obj=rec.get('result',{});geometry=records[j]['geometry'];stages=rec.get('stages',[])
   sig=[{w:d.get(w) for w in ('trace_sha','point_trace_sha','grad_trace_sha','objectives_sha','x_end_sha','final_parameters_sha256','physical_scalar_evaluations','physical_budget')} for d in stages]
   row=dict(block=bl,k=k,arm=n,pool=i,slot=j,reached_b3=reached,case=h['target_id'],proposal=h.get('proposal_request_id',''),valid=geometry['valid'],end_state=obj.get('status',rec.get('status')),outcome=rr['outcome'],seconds=rr['end']-rr['start'],end=rr['end']-start,worker_rss_kib=rr.get('worker_max_rss_kib'),stages=len(sig),recorded_traces=sum(bool(z['trace_sha']) for z in sig),physical=sum(z['physical_scalar_evaluations'] or 0 for z in sig),solver_digest=digest(sig),cif=obj.get('cif_sha256'),endpoint_cif=geometry.get('cif_sha256'),endpoint_structure=geometry.get('structure_sha256'),graph=obj.get('graph_cert_sha256'),input=rec.get('input_sha256'),panel_sha=digest(canonical(pool)))
   if (folder/'p96/structures/0000.cif').exists():
    row['file_sha']=hashlib.sha256((folder/'p96/structures/0000.cif').read_bytes()).hexdigest()
   slots.append(row)
   sig_fields=('input','graph','solver_digest','valid','end_state','outcome','cif','file_sha','endpoint_cif','endpoint_structure','panel_sha')
   sig_row={k:row.get(k) for k in sig_fields}
   sigs.append(sig_row)
  matches.append([i,digest(canonical(pool)),digest(pr.get('distance'))])
 assert len(slots)==24
 heaviest=max(slots,key=lambda v:v['end'])
 costs.update(last_b3=heaviest['end'],last_job=heaviest['case'],longest_b3=max(v['seconds'] for v in slots),rss_max_mib=max((v['worker_rss_kib'] or 0) for v in slots)/1024,guard_count=sum(len(t.read_text().splitlines()) for t in rg.glob('guard-*.jsonl')),signature=digest(sigs))
 m=read(g/'results.json')['measurements']
 costs['first_gpu_ready']=min(a['end'] for a in m)-start
 costs['last_gpu_ready']=max(a['end'] for a in m)-start
 return costs,slots,sigs
def combine(values):
 out={k:sum(t[k] for t in values) for k in ('unique','valid','seconds','joint','eform','gap','full','proposals','tok','gen','b3','guard_count')}
 out.update(rate=60*out['unique']/out['seconds'],count=len(values),rss=max(t['rss_max_mib'] for t in values))
 return out
def frac(x,y):return 100*(x/y-1)
def qtl(data,v):
 a=sorted(data);x=(len(a)-1)*v;i=int(x);return a[i]+(x-i)*(a[min(i+1,len(a)-1)]-a[i])
def estimate(pairs):
 # Preserve both arms of a full eight-composition cold run. Exact multinomial distribution.
 def rate(z,pos):
  return sum(pairs[j][pos]['unique'] for j in z)/sum(pairs[j][pos]['seconds'] for j in z)
 gains=[frac(a['rate'],b['rate']) for a,b in pairs]
 delta=[b['seconds']-a['seconds'] for a,b in pairs]
 res=[frac(rate(z,0),rate(z,1)) for z in itertools.product(range(len(pairs)),repeat=len(pairs))]
 return dict(gains=gains,sec_saved=delta,mean_sec=st.mean(delta),med_gain=st.median(gains),wins=sum(q>0 for q in gains),lo=qtl(res,.025),hi=qtl(res,.975),B=len(res))
def conclusion(rows):
 out={}
 for phase in ('dev','formal'):
  groups=[z for z in rows if z.startswith(phase)]
  if len(groups)!=(4 if phase=='dev' else 6):continue
  sums={n:combine([rows[z][n] for z in groups]) for n in names}
  effects={}
  for n in names:
   if n=='auto':continue
   effects[n]=dict(pooled=frac(sums['auto']['rate'],sums[n]['rate']))
   if phase=='formal':effects[n].update(estimate([(rows[z]['auto'],rows[z][n]) for z in groups]))
  flags={}
  for z in groups:
   t=rows[z];u=t['auto'];f=t['fixed']
   flags[z]=dict(speed=u['rate']>1.1*f['rate'],same_budget=u['rate']>1.1*t['six']['rate'],quality=all(u[k]>=f[k] for k in ['valid','eform','gap','joint']),unique=u['unique']>=f['unique'],deficits={k:u[k]-f[k] for k in ['valid','eform','gap','joint','unique'] if u[k]<f[k]},pool_time_limit=u['unique']*f['seconds']/(1.1*f['unique']),delta_to_limit=u['unique']*f['seconds']/(1.1*f['unique'])-u['seconds'],gain_fixed=frac(u['rate'],f['rate']),gain_six=frac(u['rate'],t['six']['rate']))
  u=sums['auto'];gates=dict(speed5=u['rate']>=1.05*max(sums[n]['rate'] for n in ['six','fixed']),prior=u['rate']>sums['prior']['rate'],quality=all(u[k]>=sums['six'][k] for k in ('valid','unique','joint','gap','eform')),parity=all(rows[z][n]['signature']==rows[z]['six']['signature'] for n in names if n!='fixed' for z in groups))
  if phase=='formal':gates.update(each=all(d['speed'] for d in flags.values()),guards=all(d['quality'] for d in flags.values()))
  out[phase]=dict(sums=sums,effects=effects,gates=gates,per_block=flags,pass_all=all(gates.values()))
 return out
def main():
 table={};items=[];slots=[];flat=[];bad=[]
 for v in P['order']:
  bl,k=v['block'],v['k'];key=bl+':'+str(k)
  if not (A/f'checked-{bl}-{k}.json').exists():continue
  table[key]={};refsig=None
  for n in ['six','fixed','prior','ordinary','manual','auto']:
   data,total=arm(bl,k,n)
   assert total==read(A/f'checked-{bl}-{k}.json')['table'][n]
   info,slot,sig=details(bl,k,n)
   if n=='six':refsig=sig
   if n!='fixed' and sig!=refsig:
    for j,(r,l) in enumerate(zip(sig,refsig)):
     if r!=l:bad.append([key,n,j,[c for c in r if r[c]!=l[c]]])
   total.update(**info,after_b3=total['seconds']-info['last_b3'])
   table[key][n]=total;flat.append(dict(block=bl,k=k,arm=n,**total))
   slots.extend(slot);items.extend(data)
 save(A/'differences.json',bad)
 write('slots.csv',slots);write('per_target.csv',items);write('timing.csv',flat)
 save(A/'blocks.json',table);results=conclusion(table);save(A/'summary.json',results)
 print('verified blocks',len(table),'differences',len(bad),bad[:2])
 for stage,m in results.items():print(stage,m['gates'],{n:round(e['pooled'],3) for n,e in m['effects'].items()})
if __name__=='__main__':main()
