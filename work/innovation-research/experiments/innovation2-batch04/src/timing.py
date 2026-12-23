from assess import *
def main():
 rows=[]
 for p in sorted(A.glob('live-dev-*/runtime.json')):
  d=read(p);root=p.parent;start=d['start']
  gen=root.with_name(root.name+'-generate')
  metric=read(gen/'results.json')['measurements']
  def one(pattern):return read(next(root.glob(pattern)))
  end=max(read(p)['pools'][0]['delivered'] for p in root.glob('pool_*/pipeline_result.json'))
  last=max(read(p)['end'] for p in root.glob('pool_*/draw-*.runtime.json'))
  w=next(root.glob('selector_resident/*/warm.json'),next(root.glob('resident_workers/shared/shared-d4.json'),None))
  duration=read(w)['end']-start if w else None
  wait=[read(p)['d4'] for p in root.glob('pool_*/evaluation_runtime.json') if 'd4' in read(p)]
  rows.append(dict(run=root.name,model=read(gen/'model_ready.json')['ready']-start,first_native=metric[0]['native_check_finished']-start,shared=one('resident_workers/shared/ready.json')['ready']-start,selector=duration,last_B3=last-start,tail=end-last,wall=end-start,selector_wait=max(0,duration+start-min(x['start'] for x in wait)) if w else None))
 with (A/'timing.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 vals={k:round(st.median([t[k] for t in rows if t[k]!=None]),4) for k in rows[0] if k!='run' and all(t[k]!=None for t in rows)}
 save(A/'timing_summary.json',vals);print(vals)
if __name__=='__main__':main()
