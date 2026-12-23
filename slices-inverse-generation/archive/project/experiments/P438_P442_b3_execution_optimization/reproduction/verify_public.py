"""Check the remote commit, subtree, and every released artifact's SHA256."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
from stage_public import ARCHIVE,BASE

REPO='du17183/slices-inverse-generation'
R=Path(__file__).resolve().parents[1]


def api(endpoint):
    return json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/{endpoint}'],timeout=35))


def verify(repo):
    git=lambda *args: subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
    head=git('rev-parse','HEAD')
    assert git('rev-parse','HEAD^')==BASE
    assert api('git/ref/heads/main')['object']['sha']==head
    commit=api(f'git/commits/{head}')
    assert commit['tree']['sha']==git('rev-parse','HEAD^{tree}')
    assert commit['parents'][0]['sha']==BASE
    tree=api(f'git/trees/{git("rev-parse",f"HEAD:{ARCHIVE}")}?recursive=1')
    assert not tree['truncated']
    ids={x['path']:x['sha'] for x in tree['tree'] if x['type']=='blob'}
    local=repo/ARCHIVE
    manifest=(local/'PUBLIC_SHA256SUMS').read_bytes()
    expected={k:h for h,k in (s.split('  ',1) for s in manifest.decode().splitlines())}
    expected['PUBLIC_SHA256SUMS']=sha256(manifest).hexdigest()
    assert ids.keys()==expected.keys()

    def check(pair):
        path,digest=pair
        data=api(f'git/blobs/{ids[path]}')
        assert data['encoding']=='base64'
        payload=b64decode(data['content'])
        assert payload==(local/path).read_bytes()
        assert sha256(payload).hexdigest()==digest,path
        return len(payload)

    with ThreadPoolExecutor(max_workers=6) as e:
        tally=sum(e.map(check,expected.items()))
    report=dict(repository=REPO,head=head,parent=BASE,archive=str(ARCHIVE),remote_sha256_verified_files=len(ids),bytes=tally)
    (R/'logs/github_verified_commit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':
    verify(Path(sys.argv[1]))
