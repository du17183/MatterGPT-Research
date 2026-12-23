"""Detect genuine font families with fontconfig. Never install fonts. Linux / TeX Live."""
import os, subprocess as s, json,sys,pathlib as pl
from xml.sax.saxutils import escape
P=pl.Path
mode=sys.argv[1] if len(sys.argv)>1 else 'auto'
if mode not in ['preview','school','auto','sourcehan']:raise SystemExit('use preview / school / auto / sourcehan')
base=P('build');base.mkdir(exist_ok=True)
extra=os.environ.get('USTB_FONT_DIR','')
cfg=base/'fontconfig.xml'
eps=''
if extra:
 d=P(extra).expanduser().resolve()
 if not d.is_dir():raise SystemExit('USTB_FONT_DIR not found')
 eps='<dir>'+escape(str(d))+'</dir>'
cfg.write_text('<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">\n<fontconfig><include>/etc/fonts/fonts.conf</include>'+eps+'</fontconfig>')
os.environ['FONTCONFIG_FILE']=str(cfg.absolute())
def call(*cmd):return s.check_output(cmd).decode().strip()
rows=[]
def check(name,aliases,style='Regular'):
 spec=name+':style='+style
 info=call('fc-match','-f','%{family}|%{style}|%{file}|%{index}',spec)
 families,faces,file,idx=info.split('|')
 actual=call('fc-query','-i',idx or '0','-f','%{family}|%{style}',file)
 f,t=actual.split('|')
 ok=bool(set(f.split(','))&set(aliases)) and (style in t.split(',')or (style=='Regular' and set(t.split(','))&{'Normal','Book','常规'}))
 rows.append(dict(request=spec,family=f,style=t,file=pl.Path(file).name,index=idx,verified=ok))
check('SimSun',['SimSun','宋体']);check('SimHei',['SimHei','黑体'])
for face in ['Regular','Bold','Italic','Bold Italic']:check('Times New Roman',['Times New Roman'],face)
school=all(r['verified'] for r in rows)
if mode=='school' and not school:
 for r in rows:
  if not r['verified']:print('Missing',r['request'],'matched',r['family'])
 raise SystemExit('Supply licensed files or use auto. No files generated.')
for fam,cn in [('Source Han Serif SC','思源宋体'),('Source Han Sans SC','思源黑体')]:
 for face in ['Regular','Bold']:check(fam,[fam,cn],face)
active=mode!='preview'
latin=active and all(r['verified'] for r in rows[2:6])
pair=all(r['verified'] for r in rows[6:])
if mode=='sourcehan' and not (pair and latin):
 raise SystemExit('Missing '+', '.join(r['request'] for r in rows[2:] if not r['verified']))
sh=mode=='sourcehan' or (mode=='auto' and not school and pair)
song=active and not sh and rows[0]['verified']
hei=active and not sh and rows[1]['verified']
sel='sourcehan' if sh else 'school' if active and school else ('partial' if (latin or song or hei) else 'preview')
r={'requested':mode,'effective':sel,'school_available':school,'faces':rows,'song':song,'hei':hei,'latin':latin,'sourcehan':sh}
(base/'font-list.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
for r in rows:print(r['request'],r['family'],r['file'],r['verified'])
flags=['\\def\\'+key+'{'+str(int(ok))+'}' for key,ok in [('ustbUseSchoolFonts',sel=='school'),('ustbHaveSong',song),('ustbHaveHei',hei),('ustbHaveLatin',latin),('ustbSourceHan',sh)]]
(base/'fontmode.tex').write_text('\n'.join(flags)+'\n')
print('font mode',sel)
