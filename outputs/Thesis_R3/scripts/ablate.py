from c2_replay import *
import inference.scheduler_interface as si
O=Path(os.environ['O']); home=O/'raw/test';home.mkdir(parents=True,exist_ok=True)
class StateX(Prefix):
 def append(self,w):
  if self.phase in ('edge','second') and w in self.g.indices and int(w)>=self.n:
   self.words.append(w)
   if self.phase=='edge':self.u=int(w);self.phase='second'
   else:self.v=int(w);self.phase='image'
  else:
   super().append(w)
   self.coverage_bits&=(1<<self.n)-1
   self.covered={x for x in self.covered if x<self.n}
class Gate(Masks):
 def __init__(self,g,arm):
  super().__init__(g);self.arm=arm;self.idx=int(arm[1]);self.cov=int(arm[2])
 def allowed_ids(self,p,r):
  if p.phase not in ('edge','second','image'):return super().allowed_ids(p,r)
  if not hasattr(p,'counts'):p.counts=Counter()
  c=p.counts
  b=p.coverage_bits;n=p.n;missing=n-b.bit_count()
  def room(k):return 3*((max(k,0)+1)//2) if self.cov else 0
  def new(x):return x<n and not (b>>x)&1
  u=p.u;v=p.v
  out=[]
  if p.phase=='image':
   if r>=1+room(missing-new(u)-(u!=v and new(v))):out+=self.edge_ids
   else:c['budget_drop']+=len(self.edge_ids);c['budget_events']+=1
  else:
   if self.idx and n<len(self.index_ids):c['id_events']+=1;c['id_drop']+=len(self.index_ids)-n
   for i,t in enumerate(self.index_ids[:n] if self.idx else self.index_ids):
    cut=(3+room(missing-new(i)-1) if p.phase=='edge' else 2+room(missing-new(u)-(u!=i and new(i))))
    if r>=cut:out.append(t)
    else:c['budget_drop']+=1
   if len(out)<(n if self.idx else len(self.index_ids)):c['budget_events']+=1
   if p.phase=='edge':
    if not self.cov or not missing:out.append(self.eos)
    else:c['eos_drop']+=1
  if self.arm=='A11':assert set(out)==set(super().allowed_ids(p,r))
  c['blocked']+=183-len(out);c['steps']+=1
  return out
def run():
 seed=int(sys.argv[1]);arm=sys.argv[2]
 si.Prefix=StateX
 rows=[r for r in jobs if r['training_seed']==seed]
 for r in rows:assert hashlib.sha256(stream(r).astype('<f8').tobytes()).hexdigest()==r['tape_sha256']
 z,con=load(next(e for e in lk['models'] if e['training_seed']==seed),'cpu')
 s=ScopedScheduler(z,g,con,'cpu');s.masks=Gate(g,arm)
 start=time.monotonic()
 with torch.inference_mode():
  for q in rows:s.submit_request(q)
  while s.waiting or s.active:s.schedule_iteration()
 elapsed=time.monotonic()-start
 rr=s.records()
 for r in rr:
  assert r['token_ids'][:len(r['prompt'])]==r['prompt'] and r['terminal'] not in ('FAILED','TIMEOUT','CANCELLED')
  r.update(record_id=arm+':'+r['request_id'],policy=arm,rng_stream_id=r['request_id'],audit=dict(s.jobs[r['request_id']].prefix.counts))
  if r['terminal']!='EOS_FINISHED' or r['readout_status']!='OK':r['slices']=''
 print(seed,arm,elapsed,Counter(r['terminal'] for r in rr))
 save(home/f'{seed}_{arm}.json',dict(elapsed=elapsed,arm=arm,seed=seed,records=rr))
if __name__=='__main__':
 if sys.argv[1]=='join':
  x=[read(f) for f in sorted(home.glob('93??_A??.json'))];rr=sum([r.pop('records') for r in x],[])
  assert len(rr)==len(set(r['record_id'] for r in rr))==1152
  save(home/'generated.json',rr);save(home/'timings.json',x)
 else:run()
