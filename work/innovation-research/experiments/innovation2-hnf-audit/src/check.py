from audit import *
def check_all():
 pin();verify()
 for kind in ['start','collected','protocol','supplement','bridge','confirm']:check(C/(kind+'.sha256'))
 registry={r.split(maxsplit=1)[1]:r.split()[0] for r in (B/'parent/previous.sha256').read_text().splitlines()}
 for filename in ['system_context.csv','b14_trials.csv','q01_trials.csv']:
  assert sha((B/'parent'/filename).read_bytes())==registry['./results/'+filename]
 for stage in ['b14','q01']:
  t=read(B/'parent'/(stage+'_trials.csv'));v={(r['method'],r['rep']):int(r['ns'])for r in t}
  print('Prior D vs C',stage,np.median([100*(1-v['D',k]/v['C',k]) for k in ['1','2','3']]))
 z=read(B/'parent/system_context.csv')
 assert all(abs(100*float(r['d4'])/(float(r['cold'])-float(r['d4']))-float(r['optimistic_pct']))<1e-8 for r in z)
 print('Historical D4 optimistic sensitivity',len(z),max(float(r['optimistic_pct'])for r in z))
 count=flags=0
 for stage in ['b14','q01','b15','ext']:
  tr=read(R/(stage+'_truth.csv'))
  sizes={int(t['buckets']):int(t['pairs'])for t in read(D/'ext_sizes.csv')} if stage=='ext' else {len(grouped(tr)):len(tr)}
  expected={n:sha(bytes(int(t[k])for z in grouped(tr[:p]).values()for t in z for k in ['ab','ba']))for n,p in sizes.items()}
  assert len(tr)==len(load(files(stage)[0]))
  src=[R/(stage+'_trials.csv')]
  if stage!='ext':src.extend(R/(stage+'_'+a+'.csv') for a in ['bypass','bridge'])
  if stage in ['ext','b15']:src.append(R/'serial'/(stage+'_trials.csv'))
  for p in src:
   for t in read(p):
    n=int(t.get('n',len(grouped(tr))))
    assert expected[n]==t['digest'] and int(t['flags'])==2*sizes[n] and int(t['errors'])==0
    count+=1;flags+=int(t['flags'])
  ops=read(R/(stage+'_operations.csv'))
  assert set(x['sha']for x in ops)==set(load(files(stage)[1]))
  assert all(x['D_possible']==x['T_possible']>=x['S_possible']>=x['shrank'] for x in ops)
  assert all(int(x['warm_identical'])or int(x['warm_hit']) for x in ops)
 print('Verified blocks, directional checks including all repeats',count,flags)
 assert count==401 and flags==1649172
 for t in read(R/'stress.csv'):
  assert all(t[a]==t['reference']for a in ('SCL','TCL','DCL','oldD'))
 assert len(read(R/'stress.csv'))==504
 print('PASS')
if __name__=='__main__':check_all()
