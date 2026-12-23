"""Stage the publishable P411–P415 increment from a locally sealed experiment."""
from pathlib import Path
import csv
import hashlib
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = Path('archive/project/experiments') / ROOT.name
BASE = 'f92be3542a98739ceadcb738fdd12737eea72977'
REMOTE = 'https://github.com/du17183/slices-inverse-generation.git'
PRIVATE = {
    'P411_Candidate_Pool_Manifest.csv', 'P411_Development_Test_Split.csv',
    'P411_D4_Marginal_Utility.csv', 'P411_Oracle_Upper_Bound.csv',
    'P411_Reconstruction_Redundancy.csv', 'P412_Early_Stop_Regret.csv',
    'P412_Incremental_Consistency.csv', 'P414_Independent_Test_Manifest.csv',
    'P415_Reconstruction_Redundancy.csv', 'P415_Oracle_Upper_Bound.csv',
}
SOURCE = {
    'P412_Early_Stopping_Algorithms.py', 'analysis.py', 'common.py', 'data.py',
    'deliver.py', 'env.sh', 'features.py', 'figures.py', 'models.py',
    'oracle.py', 'r4_audit.py', 'replay.py', 'selector.py',
}
MANIFESTS = {
    'prereg.md', 'development_rules.md', 'R4_coverage_addendum.md',
    'engineering_verification.json', 'oracle_gate.json', 'budget_replay_event_parity.csv',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def allowed(path):
    top = path.parts[0]
    if top.startswith(('P411_', 'P412_', 'P413_', 'P414_', 'P415_')):
        return path.name not in PRIVATE and path.suffix in {'.md', '.csv'}
    if top == 'src':
        return path.name in SOURCE
    if top == 'manifests':
        return path.name in MANIFESTS
    if top == 'reproduction':
        return path.name in {'README.md', 'check_delivery.py', 'figure_qa.sh', 'verify_and_snapshot.py'}
    if top in {'tables', 'figures'}:
        return 'qa' not in path.parts and path.suffix in {'.pdf', '.png', '.svg', '.md', '.csv'}
    return path.as_posix() == 'README.md'


def stage(repo, scanner):
    def git(*args):
        return subprocess.check_output(('git', '-C', str(repo), *args), text=True).strip()

    assert git('rev-parse', 'HEAD') == BASE
    assert git('remote', 'get-url', 'origin') == REMOTE
    assert not git('status', '--porcelain')
    output = repo / ARCHIVE
    assert not output.exists()
    seal = dict(reversed(line.split('  ', 1)) for line in (ROOT / 'SHA256SUMS').read_text().splitlines())
    policy = runpy.run_path(str(scanner))
    index = []

    def write(relative, data, origin=None):
        final = output / relative
        final.parent.mkdir(parents=True, exist_ok=True)
        with final.open('xb') as stream:
            stream.write(data)
        index.append(dict(path=relative, public_sha256=digest(data), local_sha256=origin, bytes=len(data)))

    files = []
    for relative, expected in sorted(seal.items()):
        path = Path(relative)
        if not allowed(path):
            continue
        data = (ROOT / path).read_bytes()
        assert digest(data) == expected and len(data) < 25 * 1024 * 1024, path
        if path.suffix not in {'.png', '.pdf'}:
            text = data.decode('utf-8')
            assert not policy['credential'](text), path
            text = policy['redact'](text)
            assert not policy['credential'](text) and '@ATTACHMENTS@' not in text, path
            data = ('\n'.join(line.rstrip() for line in text.splitlines()) + '\n').encode('utf-8')
        files.append((relative, data, expected))
    assert len(files) > 60
    for args in files:
        write(*args)
    scope = '''# Public reproduction scope

This increment publishes P411–P415 source, aggregate tables, negative results, figures and methods. Candidate records, raw structures, per-trajectory timings, detailed data provenance and the unopened strategy holdout roster are retained in the private experiment seal. Prior history and checkpoint assets retain their existing coverage. The public manifest hashes the bytes in this archive. Full source reconstruction depends on the corresponding historical archives and their authorized local assets.
'''
    write('PUBLIC_SCOPE.md', scope.encode())
    write('LOCAL_SEAL.sha256', (digest((ROOT/'SHA256SUMS').read_bytes()) + '  private-SHA256SUMS\n').encode())
    manifest = ''.join(f"{row['public_sha256']}  {row['path']}\n" for row in index)
    (output / 'PUBLIC_SHA256SUMS').write_text(manifest)
    with (ROOT / 'logs/publication_index.csv').open('x', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(index[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(index)
    readme = repo / 'README.md'
    existing = readme.read_text()
    anchor = '## P115 generation and selection system'
    assert existing.count(anchor) == 1
    update = f'''## Exploratory D4 scheduling (P411–P415)

On the 32-target development replay, an oracle with access to complete outcomes could reduce P96 reconstruction service time by 58.17%. The tested policies with access to completed candidates all missed the diversity guard. C2 and B3 remain the two frozen contributions, with full D4 used for candidate selection.

[Experimental evidence]({ARCHIVE}/README.md) · [Decision]({ARCHIVE}/P415_final_contribution_decision/P415_GO_STOP_Decision.md) · [Public SHA256]({ARCHIVE}/PUBLIC_SHA256SUMS)

'''
    readme.write_text(existing.replace(anchor, update + anchor))
    print(len(index), 'hashed public files,', sum(row['bytes'] for row in index), 'bytes, plus hash list')


if __name__ == '__main__':
    stage(*map(Path, sys.argv[1:]))
