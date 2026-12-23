"""Review source and study index, retain evidence locations and counts."""
from base import *
import re
root=E.parent
index=E/'innovation2-batch16/raw/source_index.csv'
rx={
 'match':r'StructureMatcher|structure_matcher|结构匹配加速|三维匹配加速',
 'calls':r'find_all_mappings\(|get_niggli_reduced_lattice\(|_strict_match\(|\.find_mapping\(',
 'early':r'defer(?:red)?.{0,22}(?:lattice|niggli|primitive|basis recovery)|延迟.{0,10}(?:晶格基|原胞|晶胞约化)|先判.{0,10}晶格|晶格剪枝|原胞预筛|原胞预检',
 'hnf':r'\bhnf\b|hermite normal|hermite标准|hermite 标准|厄米标准|埃尔米特',
 'mat':r'get_primitive_structure\(|get_reduced_structure\('}
crit={k:re.compile(v,re.I)for k,v in rx.items()}
def main():
 files={v['path'] for v in read(index)}
 for p in [E/'innovation2-batch16',E/'innovation2-generalization-audit',E/'innovation2-transfer-risk']:
  files.update(str(f.relative_to(root))for f in p.rglob('*') if f.suffix in ['.py','.md','.cpp','.sh'])
 counts=collections.Counter();evidence=[];scanned=0
 for path in sorted(files):
  f=root/path
  if not f.is_file() or f.suffix not in ('.md','.py','.pyx','.cpp','.rs','.c','.h','.sh','.ts','.js','.cu','.ipynb'):continue
  if set(f.parts)&{'env','site-packages','official_repositories','third_party'}:continue
  raw=f.read_bytes();doc=raw.decode(errors='replace');scanned+=1
  flags={}
  for k,v in crit.items():
   m=v.search(doc)
   if m:flags[k]=doc[:m.start()].count('\n')+1;counts[k]+=1
  if flags:evidence.append(dict(path=path,sha=sha(raw),**{k:flags.get(k,0) for k in rx}))
 emit(D/'history_hits.csv',evidence);save(D/'history_index.json',dict(listed=len(files),inspected=scanned,index_sha=sha(index.read_bytes()),counts=dict(counts),terms=rx))
 print(scanned,counts)
 refs=[P/'P65_evaluation_reliability_audit/src/reference65.py',P/'P65_evaluation_reliability_audit/src/p65.py',P/'P120_periodic_geometry_feasibility/src/sensitivity120.py',P/'P111_diversity_preserving_generation/src/metrics111.py',
  E/'innovation2-b3-ablation-wave47/reports/W47_Decision.md',E/'innovation2-wave49/report/W49A_Decision.md',E/'innovation2-batch11/Research_Decision.md',E/'innovation2-transfer-risk/Decision.md',E/'innovation2-generalization-audit/Decision.md',
  E/'innovation2-batch16/Batch16_GO_STOP_Decision.md',E/'innovation2-batch13/Batch13_GO_STOP_Decision.md',q/'src/matches.py',q/'src/score15.py',q/'results/blocks.csv',E/'innovation2-historical-audit-wave43/reports/W43_Innovation2_Candidate_Ranking.md']
 assert all(f.is_file()for f in refs),[str(f)for f in refs if not f.is_file()]
 emit(D/'context.csv',[dict(path=str(f.relative_to(root)),sha=sha(f.read_bytes()))for f in refs])
if __name__=='__main__':main()
