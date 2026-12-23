from pathlib import Path
import sys
from energy import specialize
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'innovation2-wave2/src'))
import resident_proxy as rp
original=rp.setup
def setup(script,stage,root,resource):
 assert stage=='p0'
 f=original(script,stage,root,resource)
 x=specialize(f)
 (root/'energy-only.txt').write_text('total_energy only\n')
 return x
if __name__=='__main__':
 rp.setup=setup
 rp.main()
