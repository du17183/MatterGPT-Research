"""Restore regular files into a new directory. No pickle load, shell, or automatic symlink traversal."""
from pathlib import Path
import csv,os,sys,hashlib,argparse,shutil
p=argparse.ArgumentParser()
p.add_argument('backup',type=Path);p.add_argument('newroot',type=Path)
p.add_argument('--prefix',action='append',default=[],help='restrict to one or more exact files or directories')
p.add_argument('--links',action='store_true',help='create only validated internal links after all files')
a=p.parse_args()
src=a.backup.resolve(); dst=a.newroot.resolve()
def pick(k):return not a.prefix or any(k==s.rstrip('/') or k.startswith(s.rstrip('/')+'/')for s in a.prefix)
def safe(k):
 x=Path(k)
 if x.is_absolute()or '..'in x.parts or '.git'in x.parts:raise ValueError('invalid archive key')
 return dst/x
paths={}
for k,n,h,m in csv.reader(open(src/'hashes.csv')):
 if pick(k):paths.setdefault(h,[]).append((safe(k),int(n),int(m)))
if not paths:raise SystemExit('no matches')
os.umask(0o077)
dst.mkdir(parents=True,exist_ok=False)
count=0
with open(src/'files.pack','rb')as f:
 for h,t,n in csv.reader(open(src/'offsets.csv')):
  if h not in paths:continue
  if f.tell()!=int(t):f.seek(int(t))
  b=f.read(int(n))
  if hashlib.sha256(b).hexdigest()!=h:raise ValueError('SHA256 mismatch '+h)
  for out,sz,mode in paths.pop(h):
   if len(b)!=sz:raise ValueError('invalid size')
   out.parent.mkdir(parents=True,exist_ok=True)
   with out.open('xb') as fd:fd.write(b)
   out.chmod(mode&0o700);count+=1
if paths:raise ValueError('missing content')
print('verified files:',count)
if a.links:
 made=0;skip=0
 for k,v in csv.reader(open(src/'links.csv')):
  if not pick(k):continue
  link=safe(k)
  if os.path.isabs(v) or not (link.parent/v).resolve().is_relative_to(dst) or not (link.parent/v).exists() or link.is_symlink() or link.exists() or not link.parent.resolve().is_relative_to(dst):skip+=1;continue
  link.parent.mkdir(parents=True,exist_ok=True);link.symlink_to(v);made+=1
 print('internal links:',made,'manual checks:',skip)
