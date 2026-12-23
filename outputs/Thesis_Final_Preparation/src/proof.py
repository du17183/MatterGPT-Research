from PIL import Image,ImageOps
from pathlib import Path as P
import subprocess,sys,math
name,out,c,w=sys.argv[1:];c=int(c);w=int(w);base=P('build')/out;base.mkdir(exist_ok=True)
subprocess.run(['pdftoppm','-scale-to',str(max(720,w)),'-png',name,str(base/'proof')],check=True)
a=[Image.open(x) for x in sorted(base.glob('proof-*.png'))]; h=round(w*a[0].height/a[0].width)
b=Image.new('RGB',((w+4)*c,(h+4)*math.ceil(len(a)/c)),'#b9c7cf')
for i,x in enumerate(a):b.paste(x.resize((w,h)),(i%c*(w+4),i//c*(h+4)))
b.save('build/'+out+'.png')
