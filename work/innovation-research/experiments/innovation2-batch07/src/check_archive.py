"""Stream-check every packed regular file and all recorded symlink targets."""
import hashlib,tarfile,sys,pathlib
p=pathlib.Path(sys.argv[1]);folder=pathlib.Path(__file__).resolve().parents[1]
def parse(row):
 a,b=row.split("  ",1);return b.removeprefix("./"),a
expect=dict(parse(r) for r in (folder/'Batch07_SHA256SUMS').read_text().splitlines())
expect['Batch07_SHA256SUMS']=hashlib.sha256((folder/'Batch07_SHA256SUMS').read_bytes()).hexdigest()
links=dict(r.split('\t',1) for r in (folder/'report/references.tsv').read_text().splitlines())
count=len(expect)-1;size=len(links)
with tarfile.open(p,'r|gz') as tf:
 for m in tf:
  if m.isdir():continue
  name=m.name.split('/',1)[1]
  if m.issym():
   assert links.pop(name)==m.linkname
  elif m.isfile():
   with tf.extractfile(m) as f:
    assert hashlib.sha256(f.read()).hexdigest()==expect.pop(name),name
  else:raise ValueError(m)
assert not expect and not links,(list(expect)[:3],list(links)[:3])
print('packed files verified',count,'plus manifest and symlinks',size)
