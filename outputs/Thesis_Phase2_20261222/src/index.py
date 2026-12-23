from pathlib import Path
import os,hashlib
def base(k):return Path(os.environ[k])
R=base('R');T=base('T');B=base('B');E=base('E');A=base('A');W46=base('W46');W47=base('W47');X=base('X')
files=[T/'Thesis_SHA256SUMS',B/'B3_SHA256SUMS',T/'config/lock.json',T/'results/old_endpoints.csv',T/'results/new_endpoints.csv',T/'raw/test/generated.json',T/'raw/P116/data/test/generated.json',T/'raw/P116/manifests/test_targets.json',W46/'raw/serial/summary.json',W47/'config/locked-inputs.json',W47/'env/strict/build/batch_reduce.so',base('UP')/'src/slices/core.py',base('UP')/'MatterGPT/1_train_generate/model.py',B/'config/roster.json']
for path,patterns in [(A,['P100*/manifests/vocabulary.json','P107*/src/benchmark.py','P107*/src/request_state_manager.py','P53*/src/graph53.py','P96*/src/matrix_solver.py','P401*/src/*.py','P401*/P403*/*.py','P348*/src/*.py','P348*/P351*/*.csv','P348*/P352*/P352_GO_STOP_Decision.md']),(A.parent,['p15*/src/infer.py']),(X,['recovery_assets/restored/experiments/P93_*/runs/*/training/MLE/step_2000.pt']),(W47,['src/*.py','src/*.c']),(R,['outputs/thesis-r2/*']),(T,['raw/frozen/*.py','raw/P116/data/test/*.npz','raw/test/930*.npz','raw/W4*_raw.csv','raw/fixed_raw.csv','raw/budget.csv','results/P406/*','results/summary.csv','Thesis_02_C2_Ablation.csv','raw/r2/manuscript/chapters/*.tex','raw/r2/manuscript/frontmatter/abstracts.tex','raw/r2/manuscript/tables/b3*.tex']),(B,['raw/trial/*.pkl','raw/serial/*/native.npz','raw/serial/*/*.json','raw/trial/*/receipt.json','results/new_raw.csv','results/historical_exact_summary.csv']),(E,['N14_deep_4090/confirmation/*.csv','N14_deep_4090/Independent_Confirmation_Protocol.md','N14_deep_4090/source/worker.py','N14_deep_4090/source/aggregate.py'])]:
    for p in patterns:files.extend(a for a in path.glob(p) if a.is_file())
import json
for z in json.load(open(W47/'config/locked-inputs.json')):
    files.extend([W46/'raw/admission'/z['id']/'input.pkl',W46/'raw/serial'/z['id']/'native.npz'])
with open('config/input.sha256','w') as h:
    for file in sorted(set(files)):
        with file.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
        h.write(sha+'  '+str(file.relative_to(R))+'\n')
print('source file count',len(set(files)))
