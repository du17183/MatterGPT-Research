import sys,math,hashlib
from PIL import Image,ImageDraw
from pathlib import Path as P
for d in sys.argv[1:]:
 ff=sorted((P('tmp')/d).glob('p-*.png'));p=0
 out=[]
 for i,f in enumerate(ff):
  im=Image.open(f)
  if im.convert('L').getextrema()[0]<200:out.append(f)
 print(d,len(ff),len(out))
 for a in range(0,len(out),30):
  group=out[a:a+30];page=Image.new('RGB',(6*185,math.ceil(len(group)/6)*273),'#c3d0dd')
  x=ImageDraw.Draw(page)
  for k,f in enumerate(group):
   im=Image.open(f);im.thumbnail((182,255));j=k%6*185;m=k//6*273
   page.paste(im,(j,m+16));x.text((j+5,m+1),f.stem,fill='black')
  page.save('tmp/'+d+str(a//30)+'.jpg',quality=90)

