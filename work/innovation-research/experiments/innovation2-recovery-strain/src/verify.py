from common import *
import platform,inspect,importlib.metadata as meta
def inventory():
 info=dict(python=platform.python_version(),versions={k:meta.version(k) for k in ['numpy','scipy','pymatgen']},source={k.__name__:sha(Path(inspect.getfile(k)).read_bytes())for k in [Structure,StructureMatcher,Lattice,DLSVolumePredictor]})
 if (C/'environment.json').exists():assert info==load(C/'environment.json')
 else:save(C/'environment.json',info)
def detail():
 tab=read(R/'w46_scores.csv')
 lookup={(r['id'],r['arm']):r for r in tab}
 truth={r['id']:r for r in read(R/'w46_post.csv')}
 report=[]
 for q in read(R/'w46_union.csv'):
  i=q['id'];a,h,m=(lookup[i,r]for r in ['B3','H','M_full'])
  assert h['match']==m['match']
  report.append(dict(id=i,band=q['band'],b3=int(a['match']),final=int(m['match']),strict_change=int(q['h']),p65_change=int(m['p65'])-int(a['p65']),raw_logerr=a['logerr'],final_logerr=m['logerr'],volume_worse=int(float(m['logerr'])>float(a['logerr'])),protected_step=m['alpha'],guard_active=int(float(m['alpha'])<1-1e-7),H_violations=h['margin_fail'],final_violations=m['margin_fail'],basis_possible=truth.get(i,{}).get('shape_basis',''),site_possible=truth.get(i,{}).get('shape_site',''),witness=truth.get(i,{}).get('exact_lattice_witness','')))
 emit(R/'case_audit.csv',report)
 lost=[r for r in report if r['strict_change']<0];cert=read(R/'certificates.csv')
 print('W46 reference witness subset',[(t['id'],t['final'])for t in report if t['witness']=='1'])
 print('lost cases',len(lost),'worse volume',sum(t['volume_worse']for t in lost),'guard activated',sum(t['guard_active']for t in lost))
 print('min margin ratio',min(float(t['min_ratio'])for t in cert if t['min_ratio']!='none'))
 print('H margin violations',sum(int(t['H_violations'])for t in report))
 assert all(not int(t['final_violations'])for t in report)
if __name__=='__main__':
 inventory()
 if 'audit'in sys.argv:detail()
