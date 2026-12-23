"""Resume the single official MP snapshot. Validate the ZIP CRC before taking any rows."""
from pathlib import Path
import subprocess,concurrent.futures as cf,zipfile,hashlib,struct,time
base=Path(__file__).resolve().parents[1]
dest=base/'raw/mp2020.zip'
url='https://ndownloader.figshare.com/files/26791259'
n=1057694012+69
def segment(t):
 a,b=t
 p=base/'raw'/f'segment.{a}.{b}'
 if not p.exists() or p.stat().st_size!=b-a:
  code=subprocess.check_output(['curl','--fail','--silent','--show-error','--location','--retry','2','--max-time','240','--connect-timeout','25','--range',f'{a}-{b-1}','--output',str(p),'--write-out','%{response_code}',url])
  assert code==b'206'
 assert p.stat().st_size==b-a or (b==n+4096 and 0<p.stat().st_size<=4096)
 print('Verified size',a,p.stat().st_size,flush=True);return p
if __name__=='__main__':
 if not zipfile.is_zipfile(dest):
  first=dest.stat().st_size if dest.exists() else 0
  assert first<=n
  step=32*1024**2
  runs=[(i,min(i+step,n))for i in range(first,n,step)]+[(n,n+4096)]
  with cf.ThreadPoolExecutor(6)as x:segs=list(x.map(segment,runs))
  assert dest.stat().st_size==first
  with dest.open('ab')as f:
   for p in segs:f.write(p.read_bytes())
 with zipfile.ZipFile(dest)as z:
  assert z.namelist()==['all_mp.json'] and z.infolist()[0].file_size==2979391860 and z.infolist()[0].CRC==2791828358 and z.testzip() is None
 print('Valid',hashlib.sha256(dest.read_bytes()).hexdigest())
