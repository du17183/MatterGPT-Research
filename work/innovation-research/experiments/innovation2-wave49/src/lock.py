from metrics import *
from switches import *
import itertools,collections
assert not (B/'config/protocol.json').exists()
assert (B/'config/policy.json').read_bytes()==(E/'innovation2-i11-rescue/config/policy.json').read_bytes()==(E/'innovation2-wave48/config/policy.json').read_bytes()
q=read(A/'independence.json')
assert q['n']==q['tapes']==144 and not q['composition_overlap'] and not q['tape_overlap']
for k,d in rosters().items():
 assert d['sha256']==hashlib.sha256((B/f'config/roster-{k}.json').read_bytes()).hexdigest()
 assert d['seeds'][0]==d['seeds'][1] and d['checkpoint']==9301 and d['workers']==6
 assert len(read(B/f'config/roster-{k}.json'))==d['count']
rng=random.Random(4917730)
rows=[(0,2,3,1),(0,1,3,2),(0,1,2,3),(1,3,0,2),(1,2,0,3),(2,1,0,3)]
order={}
for n in [8,16]:
 set1=[k for k,v in rosters().items() if v['count']==n]
 assert len(set1)==6
 rng.shuffle(set1);arms=list(CELLS);rng.shuffle(arms)
 masked=[]
 for key,row in zip(set1,rows):
  arr=[arms[i] for i in row]
  if rng.randrange(2):arr.reverse()
  order[key]=arr;masked.extend([arr,arr[::-1]])
 for i in range(4):assert set(collections.Counter(v[i] for v in masked).values())=={3}
 assert set(collections.Counter((a,b) for v in masked for a,b in zip(v,v[1:])).values())=={3}
 # Choose between each sequence and its mirror to balance P and C within each period.
 options=[]
 for flags in itertools.product([False,True],repeat=6):
  arr=[order[x][::-1] if bit else order[x] for x,bit in zip(set1,flags)]
  if sum(v.index('S3')<v.index('S0') for v in arr)!=3:continue
  balance=sum((sum(v.index(a)<v.index(b) for v in arr)-3)**2 for a,b in itertools.combinations(arms,2))
  options.append((balance,arr))
 best=min(options,key=lambda v:v[0])[1]
 order.update(zip(set1,best))
seq=list(rosters());rng.shuffle(seq)
runs=[dict(block=k,k=h,order=order[k] if not h else order[k][::-1]) for h in [0,1] for k in seq]
assert len(runs)==24 and sum(rosters()[v['block']]['count']*4 for v in runs)==1152
save(B/'config/protocol.json',dict(arms=list(CELLS),factors=CELLS,order=runs,cores={'6':[0,2,4,6,8,10,12,14,16]},deadline_seconds=180,
 seed=4917730,sampling='12 disjoint panels of 8 or 16. Each has its own sampling tape. Same tape in reversed pass. Same weights 9301.',
 slots=3,candidates=6,totals=dict(panels=12,distinct=144,trials=96,proposals=6912,slots=3456),
 scope='W49-A component attribution only. No optimizer, training, new acceptance standard, or selected repeats.',
 timing='runtime.start through max valid D4 pool.delivered, including loading. Unflushed OS caches. No post hoc timing exclusions.',
 specification='src/preregister.md'))
print('sealed',len(runs),runs[0])
