"""Seal candidate-specific evidence and the complete local deliverable."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]


def digest(path):
    h=sha256()
    with path.open('rb') as stream:
        for b in iter(lambda:stream.read(1<<20),b''):h.update(b)
    return h.hexdigest()


def include(p):
    if p.is_symlink() or not p.is_file():return False
    rel=p.relative_to(ROOT)
    if '__pycache__' in rel.parts:return False
    if rel.parts[0]=='runtime':return p.name=='ordered_metric.so'
    return True


def seal(folder):
    mark=folder/'SHA256SUMS'
    assert not mark.exists(),mark
    files=[p for p in sorted(folder.rglob('*')) if include(p) and p!=mark]
    with mark.open('x') as f,ThreadPoolExecutor(max_workers=8) as workers:
        for p,h in zip(files,workers.map(digest,files),strict=True):
            f.write(f'{h}  {p.relative_to(folder)}\n')
    return len(files)


if __name__=='__main__':
    assert (ROOT/'P437_final_decision/P437_GO_STOP_Decision.md').is_file()
    for p in sorted(ROOT.glob('P4??_B[0-9][0-9]_*')):
        seal(p)
    print('P437 SHA seal',seal(ROOT),'files')
