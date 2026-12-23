"""Check mandatory local deliveries, old seals, coverage, and the new evidence seal."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

R=Path(__file__).resolve().parents[1]
REQUIRED={
'438':'Full_P96_Profile B3_Internal_Profile Memory_Profile CPU_Resource_Profile Amdahl_Analysis Optimization_Priority GO_STOP_Decision',
'439':'Preallocation_Results Workspace_Reuse_Results Memory_Layout_Comparison Python_Overhead RSS_Analysis Gradient_Consistency Runtime_Results GO_STOP_Decision',
'440':'Threading_Profile Synchronous_Parallel_Results Async_Ordered_Commit Worker_Scaling CPU_Oversubscription Thread_Safety_Audit Trajectory_Consistency Single_Reconstruction_Latency Multi_Reconstruction_Throughput GO_STOP_Decision',
'441':'JIT_AOT_Results Compile_Cold_Warm B16_Source_Audit B16_Reuse_Results Memory_Copy_Analysis Stage2_Results Full_P96_Results Consistency_Results GO_STOP_Decision',
'442':'Independent_Test_Manifest Frozen_Optimization_Config Strong_Baseline_Results Algorithm_Consistency Physical_Evaluation_Results Full_P96_Runtime CPU_Core_Seconds Throughput_Results Memory_Results Paired_Effects GO_STOP_Decision',
}
FINAL='README B3_Execution_Optimization_Registry Full_P96_Profile B3_Internal_Profile Preallocation_Results Workspace_Reuse_Results Parallel_Execution_Results JIT_AOT_Results B16_Reuse_Analysis Objective_Consistency Gradient_Consistency Solver_Trajectory_Results Physical_Evaluation_Count Runtime_Results CPU_Core_Seconds Memory_Results Independent_Confirmation Paired_Effects Compute_Cost_Summary Algorithm_Changes Thesis_Recommendation GO_STOP_Decision'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_csv(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))


def assert_names(root,phase,words):
    for word in words.split():
        files=list(root.glob(f'P{phase}_{word}.*'))
        assert len(files)==1 and files[0].stat().st_size>0,word


def coverage():
    assert_names(R,'442',FINAL)
    for phase,names in REQUIRED.items():
        assert_names(next(R.glob(f'P{phase}_*')),phase,names)
    main=read_csv(R/'P442_Independent_Confirmation.csv')
    cfg=json.loads((R/'P442_independent_confirmation/P442_Frozen_Optimization_Config.json').read_text())
    registered=read_csv(R/'P442_B3_Execution_Optimization_Registry.csv')
    assert {x['arm'] for x in registered}=={x['arm'] for x in cfg['inputs']}
    if not any(r['prereg_admission'] for r in cfg['inputs']):
        assert all(x['status']=='NOT_RUN_PREREG_GATE' and x['n_started']=='0' for x in main)
    counts={phase:len(read_csv(R/'raw'/phase/'receipts.csv')) for phase in ('P438','P439','P440','P441')}
    assert counts==dict(P438=24,P439=64,P440=72,P441=80),counts
    failure=R/'runtime/workers_blas4_failure/fatal.json'
    assert '(0, -11)' in failure.read_text()
    assert len(list((R/'raw/P440_failed_blas4').rglob('receipt.json')))==2
    assert (R/'runtime/workers/released.json').is_file()
    checked=0
    for row in read_csv(R/'manifests/source_identity.csv'):
        assert sha(R.parent.parent/row['file'])==row['sha256'],row['file']
        checked+=1
    assert checked==len(read_csv(R/'manifests/source_identity.csv')) and checked>=16,checked
    figs=R/'figures/qa'
    assert json.loads((figs/'collision.json').read_text())['verdict']=='PASS'
    assert json.loads((figs/'pdf_text.json').read_text())['below_minimum_count']==0
    assert '[FAIL]' not in (figs/'source_validation.txt').read_text()
    print('Required phase files, 22 final artifacts, stage counts, failures, source identities and figure verified.')


def seal():
    paths=[p for p in R.rglob('*') if p.is_file() and not p.is_symlink()]
    selected=[]
    for p in paths:
        rel=p.relative_to(R)
        if p.name in ('SHA256SUMS','PUBLICATION_SHA256SUMS') or '__pycache__' in rel.parts:
            continue
        if rel.parts[0]=='runtime':
            wanted=p.name in ('startup.json','ready.json','released.json','fatal.json','worker.log','peripheral.so')
            if not wanted or 'scratch' in rel.parts:
                continue
        if rel.parts[0]=='logs' and (p.name.startswith('github_') or p.name=='publication_index.csv'):
            continue
        selected.append(rel)
    with (R/'SHA256SUMS').open('x') as f:
        for rel in sorted(selected):
            f.write(f'{sha(R/rel)}  {rel.as_posix()}\n')
    print(f'Sealed {len(selected)} local evidence files.')


if __name__=='__main__':
    coverage()
    if sys.argv[1:]==['seal']:
        seal()
    subprocess.run(['sha256sum','-c','--quiet','SHA256SUMS'],cwd=R,check=True)
