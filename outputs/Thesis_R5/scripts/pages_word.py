import subprocess as sp, json, re, sys
from pathlib import Path as P
root=P('tmp')/sys.argv[1]
marks=json.loads((root/'marks.json').read_text())
p=7 if 'blind' in sys.argv[1] else 11
entries=[]
for line in sp.check_output(['pdftotext','-f',str(p),'-l',str(p+4),'-layout',str(root)+'.pdf','-']).decode().splitlines():
 m=re.search(r'[.]{4,}\s*([0-9IVX]+)\s*$',line)
 if m:entries.append(m[1])
assert len(entries)==len(marks)==103,(len(entries),entries)
entries[:6]=['I','III','VII','IX','XI','XIII']
print('目录与图表条目',len(marks),entries[6:14],entries[-3:])
(root/'pages.json').write_text(json.dumps(dict(zip(marks,entries)),ensure_ascii=False))

