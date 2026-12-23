"""Secondary sensitivity only, rerun base estimators on CPU and compare weights & actions before unmasking."""
from model import *
import model
import crossfit
def main(old):
 assert not (A/'test_labels.csv').exists()
 for s in plan['seeds']:oof(s)
 test_scores()
 for p in sorted(A.glob('*.npz')):
  if not (p.name.startswith('oof_') or p.name=='test_matrix.npz'):continue
  z=np.load(p);orig=np.load(old/'raw'/p.name)
  err=max(float(np.max(np.abs(z[k]-orig[k])))for k in z)
  assert err<1e-10,(p,err);print('Relearned base features',p.name,err)
 for split in ['test','dev','confirm']:
  fields=eval_panel(split);assert np.isfinite(fields[1]).all()
 model.main()
 from commit import commit
 for part in ['dev','confirm','test']:
  commit(part)
  oldrows=read(old/'results'/f'{part}_commitments.csv')
  curr=read(R/f'{part}_commitments.csv')
  changes=collections.Counter()
  for a,b0 in zip(oldrows,curr,strict=True):
   assert (a['method'],a['block'],a['pool'])==(b0['method'],b0['block'],b0['pool'])
   if a['request']!=b0['request']or set(a['ids'].split())!=set(b0['ids'].split()):changes[a['method']]+=1
  print('Changed choices after refit',part,dict(changes))
  assert all(changes[k]==0 for k in ['cycle','mse','full','random409','own_blend'])
if __name__=='__main__':
 with threadpool_limits(limits=1):main(Path(sys.argv[1]))
