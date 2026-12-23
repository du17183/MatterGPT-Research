"""Verify private supplement checksums and original paths, without extracting or loading weights."""
from argparse import ArgumentParser
from collections import Counter
import csv
from hashlib import sha256
import json
import posixpath
from pathlib import Path, PurePosixPath
import tarfile

def digest(stream):
    h=sha256()
    for chunk in iter(lambda:stream.read(1024*1024),b""):
        h.update(chunk)
    return h.hexdigest()

def checked_path(name):
    path=PurePosixPath(name)
    assert path.parts and not path.is_absolute() and ".." not in path.parts, name
    return path

def check_archive(file):
    name=file.name.removesuffix(".tar.gz")
    prefix="_BACKUP_METADATA/"+name
    expected=None
    found={}
    omitted=Counter()
    entries=[]
    with tarfile.open(file,mode="r|gz") as tar:
        for member in tar:
            path=checked_path(member.name)
            assert member.name not in found, member.name
            if member.name==prefix+".csv":
                assert expected is None and member.isfile()
                expected={r["path"]:r for r in csv.DictReader(tar.extractfile(member).read().decode().splitlines())}
            elif member.name==prefix+".omitted.jsonl":
                assert member.isfile()
                entries=[json.loads(row) for row in tar.extractfile(member).read().decode().splitlines()]
                omitted=Counter(r["reason"] for r in entries)
            elif member.isfile():
                found[member.name]=(member.size,digest(tar.extractfile(member)),"regular","")
            elif member.issym():
                assert not member.linkname.startswith("/"), member.name
                checked_path(posixpath.normpath(posixpath.join(str(path.parent),member.linkname)))
                found[member.name]=(0,"","symlink",member.linkname)
            else:
                raise ValueError(f"Unsupported archive member {member.name!r}")
    assert expected is not None and expected.keys()==found.keys(),file.name
    for p,r in expected.items():
        assert found[p]==(int(r["size"]),r["sha256"],r["type"],r["target"]),p
    return dict(archive=file.name,entries=len(found),bytes=sum(r[0] for r in found.values()),
                omitted=dict(omitted))

def check_release(directory, metadata, state):
    expected={}
    for row in (directory/"RELEASE_SHA256SUMS").read_text().splitlines():
        check,path=row.split("  ",1)
        assert checked_path(path).parent==PurePosixPath(".")
        expected[path]=check
    with (directory/"RELEASE_SHA256SUMS").open("rb") as f:
        expected["RELEASE_SHA256SUMS"]=digest(f)
    if metadata:
        doc=json.loads(metadata.read_text())
        assert doc["tag_name"]=="recovery-supplement-20261210" and doc["draft"] is (state=="draft")
        assert doc["target_commitish"]=="0893548981427589d668e16342a33633b56368e6"
        remote={asset["name"]:asset for asset in doc["assets"]}
        assert remote.keys()==expected.keys(),sorted(remote.keys()^expected.keys())
        for entry,h in expected.items():
            a=remote[entry]
            assert a["state"]=="uploaded" and a["digest"]=="sha256:"+h and a["size"]==(directory/entry).stat().st_size,entry
    for name,h in sorted(expected.items()):
        path=directory/name
        with path.open("rb") as f:
            assert digest(f)==h,path
        if name.endswith(".tar.gz"):
            print(json.dumps(check_archive(path),ensure_ascii=False),flush=True)
    print(f"Verified {len(expected)} release attachments",flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("path",type=Path)
    p.add_argument("--metadata",type=Path)
    p.add_argument("--state",choices=("draft","published"),default="published")
    a=p.parse_args()
    if a.path.is_dir():
        check_release(a.path,a.metadata,a.state)
    else:
        print(json.dumps(check_archive(a.path),ensure_ascii=False))
