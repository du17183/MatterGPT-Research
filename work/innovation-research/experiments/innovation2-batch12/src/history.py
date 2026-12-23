from pathlib import Path
import re,hashlib,os,csv,collections
B=Path(__file__).resolve().parents[1];E=B.parent
roots=sorted(p for p in [*(E.parent/'archive/project/experiments').glob('P*'),*E.glob('innovation2-*')] if p.is_dir() and p!=B)
rules={'marginal':r'logsumexp|logaddexp|log_sum_exp|边缘似然|图级似然|序列边缘|marginaliz|marginal likel|graph likelihood|log.mean.exp','augment':r'等价序列|边序增强|置换增强|原子声明置换|等价表示|shuffle_bond|edge permutation|shuffle.edge|random.slices|atom permutation','balance':r'重加权|等价类均衡|概率重权|等价类加权|class.balanc|reweight','consistency':r'R.Drop|表示一致性|一致性正则|一致性损失|view.consistency'}
rules={k:re.compile(v,re.I) for k,v in rules.items()}
with (B/'data/history_hits.csv').open('w') as f,(B/'data/history_files.csv').open('w') as h:
 w=csv.writer(f);w.writerow(['path','line','topic','context']);index=csv.writer(h);index.writerow(['path','sha256'])
 for root in roots:
  for path,dirs,files in os.walk(root):
   dirs[:]=sorted(n for n in dirs if n not in ('.git','__pycache__','official_repositories','node_modules','venv','.venv','site-packages','third_party') and not n.startswith(('pool_','live-')))
   for name in sorted(files):
    file=Path(path)/name
    if file.suffix not in ['.md','.py','.tsv','.sh'] and not ('proposals.csv' in name or 'protocol.json' in name):continue
    if file.is_symlink() or not file.is_file():continue
    rel=file.relative_to(E.parent);data=file.read_bytes();index.writerow([rel,hashlib.sha256(data).hexdigest()])
    for i,line in enumerate(data.decode(errors='replace').splitlines(),1):
     for n,t in rules.items():
      m=t.search(line)
      if m:w.writerow([rel,i,n,line[max(0,m.start()-70):m.end()+100].strip()])
print(len(roots),'directories')
