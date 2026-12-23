from pathlib import Path
import json
b=Path(__file__).resolve().parents[1]
for ix in range(1,21):
 n='I%02d'%ix;root=b/n
 for file,device in [('test.py',"'cpu'"),('run.py',"sys.argv[1] if len(sys.argv)>1 else 'cpu'")]:
  (root/file).write_text(f'''from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from fit import main
if __name__=='__main__':main({device},['{n}'])
''')
 (root/'config.json').write_text(json.dumps(dict(id=n,seed=59001,protocol='../config/protocol.json',kind='speed' if ix in (11,12) else 'reliability' if 15<=ix<=17 else 'search' if ix in (13,14) else 'quality',impl='algorithm.py'),indent=2)+'\n')
