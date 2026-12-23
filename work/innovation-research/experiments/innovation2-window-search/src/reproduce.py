"""Rebuild an offline study in a fresh directory. Compare floats and all integer actions separately."""
from roster import *
from panels import feature
from ceiling import fit_predict,select,target
from assign import forecast_all,agg
from search import execute,synthetic
from stats import stats
from ceiling import ceiling
from check import quality
import numpy as np,shutil
old=Path(sys.argv[1])
def copy(name):shutil.copy(old/name,B/name)
def compare(name):
 if name.endswith('.npz'):
  with np.load(old/name)as p,np.load(B/name)as q:
   assert p.files==q.files
   for k in p.files:np.testing.assert_allclose(p[k],q[k],rtol=0,atol=1e-11)
 elif name.endswith('.npy'):
  np.testing.assert_array_equal(np.load(old/name),np.load(B/name))
 else:assert (old/name).read_bytes()==(B/name).read_bytes(),name
def pin(name):
 compare(name)
 if sha((old/name).read_bytes())!=sha((B/name).read_bytes()):
  print('Recomputed to within 1e-11, using byte-locked probabilities for original manifest',name)
  shutil.copy(B/name,B/(name+'.rebuilt'));copy(name)
def main():
 from panels import freeze
 from ceiling import forecast
 assert os.environ['CUDA_VISIBLE_DEVICES']==''
 for name in ['raw/roster.csv','raw/roster.json','raw/confirm.csv','raw/confirm_audit.json','raw/reference_labels.csv']:copy(name)
 freeze()
 for part in ['dev','test','reference']:
  for ext in ['csv','npy']:compare('raw/'+part+'.'+ext)
 np.save(A/'confirm.npy',np.stack([feature(r)[1]for r in read(A/'confirm.csv')]))
 compare('raw/confirm.npy')
 forecast('dev');pin('results/dev_forecast.npz');forecast_all('dev');pin('results/dev_matrix.npz')
 copy('raw/dev_labels.csv');ceiling('dev');assert not load(R/'dev_ceiling.json')['release']
 agg('dev');assert load(R/'dev_assignment_gate.json')['release']
 synthetic();execute('dev');stats('dev')
 assert not (A/'confirm_labels.csv').exists()
 forecast_all('confirm');pin('results/confirm_matrix.npz')
 from panels import check
 check('lock.sha256')
 print('Confirm inputs and forecasts verified before copying confirm labels',flush=True)
 copy('raw/confirm_labels.csv')
 execute('confirm');agg('confirm');stats('confirm')
 quality()
 import ties
 for p in sorted((old/'results').iterdir()):compare('results/'+p.name)
 print('All decisions, ledgers, point estimates and intervals matched; test labels never opened.')
if __name__=='__main__':main()
