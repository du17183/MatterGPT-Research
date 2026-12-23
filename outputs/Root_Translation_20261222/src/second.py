from pathlib import Path
import subprocess,sys
d=Path('replication')
d.mkdir(exist_ok=True)
for a in ('logs','build','data/abi','config','raw','results'):(d/a).mkdir(parents=True,exist_ok=True)
for a in ('config/draw.lock','config/model.lock','config/roster.lock'):
 subprocess.run(['sha256sum','--quiet','-c',a],check=True)
# secondary source filters are extensions only. Original scripts remain unchanged.
s=Path('src/draw.py').read_text().replace('630824','731928').replace("G/'config/roster.json']", "G/'config/roster.json',Path(os.environ['Z'])/'config/roster.json']")
(d/'build/draw2.py').write_text(s)
s=Path('src/collect.py').read_text().replace("D=Path(os.environ['D'])","D=Path(os.environ['Z'])/'replication'").replace("out=[];decoder=", """for item in read(Path(os.environ['Z'])/'config/admission.json'):
 if 'slot' in item:seen.add(item['slot']);colors.add(item['color'])
out=[];decoder=""").replace("sys.path.insert(0,'ref')","sys.path.insert(0,str(Path(os.environ['Z'])/'ref'))")
(d/'build/collect2.py').write_text(s)

