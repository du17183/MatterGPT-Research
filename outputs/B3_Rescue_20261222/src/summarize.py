from stats import *
if sys.argv[1]=='pack':
 d=pd.read_csv('raw/pack_time.csv')
 assert len(d)==2880 and not d.duplicated(['id','protocol','arm','rep']).any()
 rows=[]
 for (p,pr,a),g in d.groupby(['panel','protocol','arm']):
  rows.append(dict(panel=p,protocol=pr,arm=a,n=g.id.nunique(),exact=g.groupby('id').exact.min().sum(),seconds=g.groupby('id').wall_s.median().sum(),cpu=g.groupby('id').core_s.median().sum()))
 v=pd.DataFrame(rows);v.to_csv('results/pack_summary.csv',index=False)
 print(v.round(5).to_string(index=False))
else:
 d=pd.read_csv('raw/new.csv')
 assert len(d)==702 and not d.duplicated(['id','protocol','arm','rep']).any()
 v=d.groupby(['protocol','id','band','arm'])[['wall_s','core_s','solve_s','solve_core_s']].median().reset_index()
 a=v.groupby(['protocol','arm'])[['wall_s','core_s','solve_s','solve_core_s']].sum().reset_index()
 a['share']=a.solve_s/a.wall_s
 a['replay_s']=a.protocol.map(a[a.arm=='Replay'].set_index('protocol').solve_s)
 a['stage_budget']=(a.solve_s-a.replay_s)/a.wall_s
 print(a.round(5).to_string(index=False));a.to_csv('results/new_decompose.csv',index=False)
 print(v[v.arm=='Q'].sort_values('solve_s',ascending=False).head().round(5))
 print('TRF',d.query("arm=='TRF' and rep==0")[['id','same_x','match','fallback','objective_diff']].to_string(index=False))
 print(d.query("arm=='Replay' and rep==0").groupby('protocol').agg({'physical':'sum','denied':'sum','fg':'sum'}))
 vv=pd.read_csv('results/new_effects.csv')
 print(vv.query("test=='Replay' and band=='all' and metric in ['solve_s','core_s']")[['protocol','metric','ref','gain','low','high']].round(5).to_string(index=False))
 d.groupby(["protocol","id","arm"]).agg(cif_versions=("cif","nunique"),distinct_states=("states","nunique"),status_count=("status","nunique"),exact=("exact","sum"),n=("idx","size")).to_csv("results/repeats.csv")
 print('variability',pd.read_csv('results/repeats.csv').max(numeric_only=True))
