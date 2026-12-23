"""Publish the P438–P442 incremental, aggregate-only evidence at a pinned base."""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import csv
import io
import re
import subprocess
import sys

R=Path(__file__).resolve().parents[1]
ARCHIVE=Path('archive/project/experiments')/R.name
BASE='880fd8574b86a9cd0e5d9e6b15cb5247a61faae0'
REMOTE='https://github.com/du17183/slices-inverse-generation.git'
OUTPUTS={
    'P442_README.md','P442_B3_Execution_Optimization_Registry.csv','P442_Preallocation_Results.csv',
    'P442_Workspace_Reuse_Results.csv','P442_Parallel_Execution_Results.csv','P442_JIT_AOT_Results.csv',
    'P442_B16_Reuse_Analysis.md','P442_Runtime_Results.csv','P442_CPU_Core_Seconds.csv',
    'P442_Independent_Confirmation.csv','P442_Paired_Effects.csv','P442_Compute_Cost_Summary.md',
    'P442_Algorithm_Changes.md','P442_Thesis_Recommendation.md','P442_GO_STOP_Decision.md',
}
SAFE_SUB={
    'P438_Amdahl_Analysis.md','P438_Optimization_Priority.csv','P439_Runtime_Results.csv',
    'P440_Multi_Reconstruction_Throughput.csv','P440_Thread_Safety_Audit.md','P440_GO_STOP_Decision.md',
    'P441_B16_Source_Audit.md','P441_Compile_Cold_Warm.csv','P441_Full_P96_Results.csv',
    'P442_Frozen_Optimization_Config.json',
}
SECRETS=re.compile(r'-----BEGIN (?:\w+ )?PRIVATE KEY-----|(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{25,}|(?:AKIA|ASIA)[A-Z0-9]{16}|hf_[a-zA-Z0-9]{30,}|https?://[^/\s@]+:[^/\s@]+@|(?:password|api[_-]?key|access[_-]?token)\s*[:=]\s*["\'][A-Za-z0-9_-]{15,}["\']',re.I)
PRIVATE_PATH=re.compile(r'/mnt/datasets-livsyn/[\w/.-]+|/root/\.codex/[^\s]+|P116-test-[0-9]+-|(?:case|record)[_]id["\']?\s*[:=]\s*["\']d_(?:fast|slow|failure)_\d+')


def sha(data):
    return sha256(data).hexdigest()


def validate_text(data):
    s=data.decode()
    assert not SECRETS.search(s),'credential pattern'
    assert not PRIVATE_PATH.search(s),'private locator'
    return data


def public(path):
    top=path.parts[0]
    if len(path.parts)==1:return top=='README.md' or top in OUTPUTS
    if top.startswith(('P438_', 'P439_', 'P440_', 'P441_', 'P442_')):
        return path.name in SAFE_SUB or path.name.endswith('_GO_STOP_Decision.md')
    if top=='src':return path.suffix in ('.py','.c')
    if top=='reproduction':return path.name in ('README.md','env.sh','mirror.py','restart_pool.sh','check_delivery.py')
    if top=='manifests':return path.name in ('prereg.md','source_identity.csv')
    if top=='figures':return len(path.parts)==2 and path.suffix in ('.svg','.png','.pdf','.csv','.md')
    return False


def aggregated_counts():
    groups=defaultdict(list)
    with (R/'P442_Physical_Evaluation_Count.csv').open() as f:
        for row in csv.DictReader(f):
            ix=tuple(row[k] for k in ('phase','mode','arm','measurement'))
            groups[ix].append(row)
    out=io.StringIO(newline='')
    f=csv.writer(out,lineterminator='\n')
    names=['ref_physical','new_physical','ref_rejected_fg','new_rejected_fg','ref_failed','new_failed','ref_uncertain','new_uncertain']
    f.writerow(('phase','mode','arm','protocol','n_pairs','same_counts_pairs',*names))
    for keys,rows in sorted(groups.items()):
        f.writerow((*keys,len(rows),sum(r['same_physical_counts']=='True' for r in rows),
                    *(sum(float(r[k]) for r in rows) for k in names)))
    return out.getvalue().encode()


def stage(repo):
    git=lambda *args: subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
    assert git('rev-parse','HEAD')==BASE and git('remote','get-url','origin')==REMOTE
    assert not git('status','--porcelain')
    output=repo/ARCHIVE
    assert not output.exists()
    sealed=dict(reversed(line.split('  ',1)) for line in (R/'SHA256SUMS').read_text().splitlines())
    pending=[]
    for rel,h in sorted(sealed.items()):
        path=Path(rel)
        if not public(path):
            continue
        data=(R/rel).read_bytes()
        assert sha(data)==h and len(data)<25*1024*1024,rel
        if path.suffix not in ('.pdf','.png'):
            try:
                validate_text(data)
            except AssertionError as ex:
                raise ValueError(f'{rel}: {ex}') from ex
        pending.append((rel,data,h))
    scope="""# Public scope

This increment includes the P438–P442 execution overlays, preregistration, aggregate timing, correctness checks, failures, figure and decision. Original candidate structures, checkpoint assets, per-case solver traces, host logs and machine-local caches remain in the local archive. The optional B16 history arm depends on the earlier P416–P437 source archive and authorized local runtime assets. The published hashes cover files staged in this increment. The historical C2 and B3 releases retain their own version records.
"""
    pending.extend((('PUBLIC_SCOPE.md',scope.encode(),''),('LOCAL_SEAL.sha256',(sha((R/'SHA256SUMS').read_bytes())+'  local-evidence-manifest\n').encode(),''),
                    ('P442_Public_Physical_Evaluation_Summary.csv',aggregated_counts(),'')))
    for rel,data,_ in pending:
        dest=output/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(data)
    index=[dict(path=p,sha256=sha(d),source_sha256=h,bytes=len(d)) for p,d,h in pending]
    (output/'PUBLIC_SHA256SUMS').write_text(''.join(f"{x['sha256']}  {x['path']}\n" for x in index))
    with (R/'logs/publication_index.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=index[0],lineterminator='\n')
        w.writeheader();w.writerows(index)
    readme=repo/'README.md';old=readme.read_text()
    anchor='## Exploratory D4 scheduling (P411–P415)'
    assert old.count(anchor)==1
    headline=(R/'P442_GO_STOP_Decision.md').read_text().splitlines()[0].removeprefix('# ')
    block=f"""## B3 execution optimization (P438–P442)

CPU-only profiling, workspace reuse, ordered perturbation threading, and strict metric term reuse were tested against the frozen B3 implementation. The decision is archived as {headline}.

[Experimental evidence]({ARCHIVE}/README.md) · [Decision]({ARCHIVE}/P442_GO_STOP_Decision.md) · [Public SHA256]({ARCHIVE}/PUBLIC_SHA256SUMS)

"""
    assert validate_text(block.encode())
    readme.write_text(old.replace(anchor,block+anchor))
    print(f"Scanned {len(index)} files, {sum(x['bytes'] for x in index)} bytes, plus public manifest.")


if __name__=='__main__':
    stage(Path(sys.argv[1]))
