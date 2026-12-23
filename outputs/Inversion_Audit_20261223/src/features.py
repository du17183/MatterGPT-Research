import sys,time,json,os
from graph import *
import pandas as pd
import spglib
from pathlib import Path
mode=sys.argv[1];kind=sys.argv[2]
sources=['dev'] if mode=='dev' else ['B','F','W']
if kind=='base':
 sys.path.insert(0,os.environ['UP']+'/src')
 from slices.utils_wyckoff import get_space_group_num_from_letter_enc
 def prefix(q):
  try:return get_space_group_num_from_letter_enc(''.join(q.split()))
  except Exception:return -1
 flags={}
 for i in range(1,531):
  r=spglib.get_symmetry_from_database(i)['rotations']
  flags[int(spglib.get_spacegroup_type(i).number)]=int(not (r==-np.eye(3)).all(axis=(1,2)).any())
allrows=[]
for s in sources:
 data=pd.read_csv('data/'+s+'.csv',keep_default_na=False);rows=[];dur=0
 for row in data.itertuples():
  t=time.perf_counter();a,e=parse(row.body);o,state=base(a,e)
  if kind=='base':
   dur+=time.perf_counter()-t
   o['inv']=int(o['inv'])
   sg=prefix(row.header);o['prompt']=flags.get(sg,-1);o['sg']=sg
  else:
   t=time.perf_counter();o=projected(state);dur+=time.perf_counter()-t
  rows.append(dict(uid=row.uid,**o))
 print(s,kind,len(rows),dur,flush=True)
 allrows.extend(rows)
q=pd.DataFrame(allrows).set_index('uid');assert q.index.is_unique and (not q.isna().any().any())
q.round(9).to_csv('data/'+mode+'_'+kind+'.csv')

