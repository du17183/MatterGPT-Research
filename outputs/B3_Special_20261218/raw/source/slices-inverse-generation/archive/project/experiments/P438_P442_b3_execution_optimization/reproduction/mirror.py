"""Materialize a verified temporary source mirror of the frozen dependency."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp
import json

root=Path(__file__).resolve().parents[1]
previous=root.parent/'P416_P437_b3_algorithm_enhancement_discovery/manifests/cpu_import_mirror_source.json'
lock=json.loads(previous.read_text()); source=Path(lock['original']); mirror=Path(mkdtemp(prefix='p442_src_'))

def copy(row):
    name,digest,size=row
    payload=(source/name).read_bytes()
    assert len(payload)==size and sha256(payload).hexdigest()==digest,name
    p=mirror/'transformers'/name
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(payload)
    assert sha256(p.read_bytes()).hexdigest()==digest
    return size

with ThreadPoolExecutor(8) as pool:
    total=sum(pool.map(copy,lock['entries']))
(root/'manifests/mirror_identity.json').write_text(json.dumps(dict(files=len(lock['entries']),bytes=total,asset_lock_sha=sha256(previous.read_bytes()).hexdigest()),indent=2)+'\n')
(root/'runtime/mirror.path').write_text(str(mirror)+'\n')
print('Verified temporary source mirror',len(lock['entries']),total,flush=True)
