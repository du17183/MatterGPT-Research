"""Post hoc cost accounting for the *unchanged* external All rankings. No target geometry required."""
from common import *
import predict
def ordered(f):
 # All primary sort keys are observable from reduced stoichiometry; need structure for ties within a donor and signatures.
 a=sorted(f); n=sum(f.values());rows=set()
 for idx,form in buckets[key(f)]:
  for p in permutations(a):
   if not all(form[x]==f[y] for x,y in zip(form,p)):continue
   cost=[predict.cost[x,y] for x,y in zip(form,p)]
   rows.add((sum(x*y for x,y in zip(form.values(),cost))/n/1e6,max(cost)/1e6,idx))
 return sorted(rows)
def check_prefix(q):
 f=q['formula'];queries=q['id']
 reads=set();found=set();sequence=[];track={};seen={}
 for mean,mx,j in ordered(f):
  if j not in seen:
   reads.add(j)
   seen[j]=sorted(predict.direct(predict.byid[j],sorted(f),f))
  bucket=[o for o in seen[j] if o[:2]==(mean,mx)]
  assert bucket
  for entry in bucket:
   if len(found)==6:break
   sequence.append(entry);found.add(entry[4])
   if len(found) in [1,3,6] and len(found) not in track:
    track[len(found)]=(sorted(reads),len(sequence))
  if len(found)==6:break
 plan=json.loads(json.dumps([predict.serialize(o) for o in predict.select(sequence)]))
 assert plan==baseline[queries]
 return [dict(target=queries,K=k,ids=track.get(k,(sorted(reads),len(sequence)))[0],scanned=track.get(k,(None,len(sequence)))[1],
              emitted=sorted({o['donor'] for o in plan[:k]})) for k in [1,3,6]]
if __name__=='__main__':
 matrix=get(D/'chemical_cost.json');predict.cost={(x,y):d for x in matrix for y,d in zip(matrix,matrix[x],strict=True)}
 predict.byid={x['id']:predict.source_info(x) for x in get(D/'templates.json')}
 buckets=defaultdict(list)
 for x in get(D/'catalog.json'):buckets[key(x['formula'])].append((x['id'],x['formula']))
 baseline={x['id']:x['arms']['All'] for x in get(R/'external_shortlist.json')}
 records=[s for x in get(D/'external_queries.json') for s in check_prefix(x)]
 assert len(records)==512*3
 save(R/'exact_reads.json',records)
 agg=[]
 for k in [1,3,6]:
  z=[r for r in records if r['K']==k]
  used={i for r in z for i in r['emitted']};inspected={i for r in z for i in r['ids']}
  assert used<=inspected
  agg.append(dict(top=k,targets=len(z),winner_ids=len(used),inspected_ids=len(inspected),catalog=4000,reads_without_cache=sum(len(r['ids']) for r in z),max_reads=max(len(r['ids']) for r in z)))
 print(agg)
 emit(R/'exact_reads.csv',agg)
