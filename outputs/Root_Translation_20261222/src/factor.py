from pathlib import Path
import subprocess
p=Path('build')
s=Path('src/lift.cpp').read_text()
t=Path('build/local.cpp').read_text()
for dest,source in [('liftkey',s.replace('../ref/enum.cpp','key.cpp')),('localjoin',t.replace('key.cpp','../ref/enum.cpp'))]:
 (p/(dest+'.cpp')).write_text(source)
 subprocess.run(['g++','-std=c++17','-O3','-mpopcnt','-fPIC','-shared','-Wl,-Bsymbolic','-Wall',str(p/(dest+'.cpp')),'-o',str(p/(dest+'.so'))],check=True)

