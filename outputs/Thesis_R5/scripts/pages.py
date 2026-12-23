import subprocess as sp, sys,os
from pathlib import Path as P
from PIL import Image,ImageDraw
import xml.etree.ElementTree as ET
import csv,math
doc,prefix=sys.argv[1:3]
folder=P('tmp')/prefix; folder.mkdir(exist_ok=True,parents=True)
if "reuse" not in sys.argv:sp.run(['pdftoppm','-scale-to','550','-png',doc,str(folder/'p')],check=True,stderr=open('logs/render_'+prefix,'w'))
bbox=sp.check_output(['pdftotext','-bbox-layout',doc,'-'],stderr=sp.DEVNULL)
import re
docroot=ET.fromstring(re.sub(rb"[\x00-\x08\x0b-\x0c\x0e-\x1f]",b" ",bbox))
pages=docroot.findall('.//{*}page')
r=[]
for i,p in enumerate(pages):
 words=list(p.iterfind('.//{*}word'));s=''.join((a.text or '') for a in words)
 bounds=[round(f([float(w.get(k)) for w in words] or [0]),2) for k,f in [('xMin',min),('yMin',min),('xMax',max),('yMax',max)]]
 r.append([i+1,len(s),*bounds,s[:27],s[-17:]])
with open('results/pages_'+prefix+'.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow('page characters left top right bottom heading tail'.split());w.writerows(r)
print(len(r),'empty',[a[0] for a in r if not a[1]],'margin',[(a[0],a[2],a[4]) for a in r if a[1] and (a[2]<45 or a[4]>553)])
for k in range(0,len(r),25):
 out=Image.new('RGB',(5*226,math.ceil(min(25,len(r)-k)/5)*323),'#dbe4eb')
 d=ImageDraw.Draw(out)
 for i in range(k,min(k+25,len(r))):
  im=Image.open(folder/('p-'+str(i+1).zfill(len(str(len(r))))+'.png'));im.thumbnail((222,306))
  x=(i-k)%5*226;y=(i-k)//5*323
  out.paste(im,(x,y+15));d.text((x+7,y),str(i+1),fill='#131933')
 out.save(folder/('grid%d.png'%(k//25+1)))
