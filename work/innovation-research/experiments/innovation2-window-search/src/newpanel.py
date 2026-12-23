from panels import *
def eligible():
 check('allocation.sha256');check('screen.sha256')
 assert load(R/'dev_assignment_gate.json')['release']
 for name,h in load(A/'roster.json')['prior_files'].items():assert sha((E/('innovation2-'+name)).read_bytes())==h
 def loc(name):return E/('innovation2-'+name)
 a=load(loc('batch15/data/excluded.json'));ban=set(a['jid']);bf=set(tuple(map(tuple,v)) for v in a['formula'])
 ban.update(r['target'] for r in read(loc('batch15/data/panel.csv')))
 ban.update(r['id']for r in load(loc('generalization-audit/raw/external_queries.json')))
 ban.update(r['jid']for r in read(loc('hnf-audit/raw/ext_sources.csv')))
 ban.update(r['id']for r in read(loc('recovery-strain/raw/exclusion.csv')))
 ban.update(r['id']for r in read(loc('recovery-strain/raw/reference.csv')))
 bf.update(key(r['atom_symbols']) for r in load(loc('batch16/raw/P116/targets.json')))
 for v in source():
  if v['jid'] in ban:bf.add(key(v['atoms']['elements']))
 prev=[r for t in ('reference','dev','test','unused')for r in read(A/(t+'.csv'))]
 systems={r['system']for r in prev}
 pool={}
 for v in sorted(read(A/'roster.csv'),key=lambda r:H('wa-rep/'+r['id'])):
  if v['system']in systems or v['id']in ban or ast.literal_eval(v['formula']) in bf or int(v['libformula']):continue
  pool.setdefault(v['system'],v)
 ranked=sorted(pool.values(),key=lambda r:H('wa-system/'+r['system']))
 assert len(ranked)>=1296,len(ranked)
 panel=[]
 for k,f in enumerate(group(ranked[:1296])):
  for ii,r in enumerate(f):panel.append(dict(pool=k,slot=ii,target=load(C/'plan.json')['centers_eV'][k%6],**r))
 assert all(len({r[t]for r in panel})==1296 for t in ['id','formula','system'])
 audit=dict(eligible=len(ranked),members=len(panel),prior_ids=len(ban),prior_formula=len(bf),controls=len(systems),system_intersection=len(systems&{r['system']for r in panel}),history_same_system_other_formula=sum(int(r['old'])for r in panel),formerly_library_system=sum(int(r['lib'])for r in panel))
 emit(A/'confirm.csv',panel);save(A/'confirm_audit.json',audit);np.save(A/'confirm.npy',np.stack([feature(r)[1] for r in panel]))
 print(audit)
def labels_only():
 check('lock.sha256')
 assert load(R/'dev_assignment_gate.json')['release']
 assert not (A/'test_labels.csv').exists()
 idx={v['id']for v in read(A/'confirm.csv')}
 y=[dict(id=v['jid'],mbj=v['mbj_bandgap']) for v in source() if v['jid'] in idx]
 assert len(y)==1296
 emit(A/'confirm_labels.csv',y)
if __name__=='__main__':
 {'panel':eligible,'score':labels_only}[sys.argv[1]]()
