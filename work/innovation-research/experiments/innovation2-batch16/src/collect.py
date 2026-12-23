"""Acquire only project numerical records. No training, inference or reconstruction."""
import sys,hashlib,csv,shutil
from pathlib import Path
B=Path(__file__).resolve().parents[1]
repo=Path(sys.argv[1]).resolve()
U=repo/'recovery_assets/restored/experiments'
P=repo/'archive/project/experiments'
M=[]
def get(src,out):
 dest=B/out
 dest.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(src,dest)
 assert dest.read_bytes()==src.read_bytes()
 M.append([str(src.relative_to(repo)),out,hashlib.sha256(dest.read_bytes()).hexdigest()])
for n in [111,115,116]:
 a=next(U.glob(f'P{n}_*'))
 names=['pools.json','selections.json'] if n==111 else ['selection_ledger.csv','selected_by_target_seed.csv','global_unique_ledger.csv','effects.csv']
 if n==116:names+=['pools.json']
 for fn in names:get(a/'data/test'/fn,f'raw/P{n}/'+fn)
 if n==111:get(a/'manifests/validation_lock.json','raw/P111/validation_lock.json')
 if n==116:get(a/'manifests/test_targets.json','raw/P116/targets.json')
for f in ['pools.json.gz','INPUT_PROVENANCE.json']:
 get(repo/'artifacts/final_results/P115/replay'/f,'raw/P115/'+f)
for n,f in [(111,'src/io111.py'),(111,'src/select111.py'),(111,'src/metrics111.py'),(118,'src/replay118.py'),(118,'data/ablation_effects.csv'),(117,'data/paired_effects.csv'),(117,'P117_GO_STOP_Decision.md'),(116,'src/analyze116_aligned.py'),(115,'src/analyze115.py'),(38,'src/geometry38.py')]:
 get(next(P.glob(f'P{n}_*'))/f,('raw/frozen/' if f.startswith('src/') else f'raw/P{n}/')+Path(f).name)
for pattern in ['P135*/D404*/physical_same_composition_pairs.csv','P135*/D403*/heldout_risk_scores.csv','P117*/manifests/decision.json','P117*/manifests/dft_decision.json','P135*/src/static.py','P135*/P140_D4_Oracle_Gap_Analysis.md','P135*/P140_All_10_Directions_Results.md','P135*/P136_Risk_Calibration.md','P160*/P163*/N17_Per_Pool_Results.csv','P160*/P163*/N17_Equal_Pool_Comparisons.csv','P160*/src/search_repair166.py','P160*/src/core166.py','P111*/reports/P111_GO_STOP_Decision.md','P111*/reports/P111_Metric_Protocol.md','P112*/reports/P112_D4_Combination_Results.md','P113*/reports/P113_D4_Selection_Results.md','P115*/reports/P115_D4_Effect_Analysis.md','P116*/reports/P116_Historical_Target_Audit.md','P117*/P117_Physical_Quality_Analysis.md','P31_dpp*/reports/P31_decision.md','P31_dpp*/src/select31.py','P69*/src/rank69.py','P69*/reports/P69_diversity_analysis.md','P411*/P415*/P415_GO_STOP_Decision.md']:
 src,=P.glob(pattern)
 get(src,'raw/references/'+src.name)
with (B/'raw/provenance.csv').open('w') as out:
 w=csv.writer(out);w.writerow(['source_in_repository','copy','sha256']);w.writerows(M)
print(len(M),'verified files')
