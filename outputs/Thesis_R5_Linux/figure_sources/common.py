"""Study plots, from frozen data and CSVs only. Run from the preparation root."""
from pathlib import Path as P
import numpy as np,pandas as pd,matplotlib as mpl,json,itertools,os
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib import font_manager
from PIL import Image
# Keep labels editable in SVG. Outline the same glyphs in PDF to avoid
# invalid character extraction from Type 3 CJK font subsets.
from matplotlib.backends.backend_pdf import RendererPdf
from collections import Counter
used=Counter()
def labels_as_paths(self,gc,x,y,s,prop,angle,ismath=False,mtext=None):
    if not ismath:
        ft=self._text2path._get_font(prop)
        fontmap=ft._get_fontmap(s)
        for k in s:
            if k.isspace():continue
            real=fontmap.get(k,ft)
            label='han' if '\u3400'<=k<='\u9fff' else 'latin' if k.isascii() and k.isalnum() else 'other'
            used[label+' | '+real.postscript_name]+=1
    self._draw_text_as_path(gc,x,y,s,prop,angle,ismath)
RendererPdf.draw_text=labels_as_paths
import subprocess as sp
from fontTools.ttLib import TTFont
cfg=json.loads(P('build/font-list.json').read_text()) if P('build/font-list.json').exists() else {}
zh='Source Han Sans SC' if cfg.get('sourcehan') else 'SimHei' if cfg.get('hei') else 'Noto Sans CJK SC'
en='Times New Roman' if cfg.get('latin') else 'Liberation Serif'
P('tmp').mkdir(exist_ok=True);P('figures').mkdir(exist_ok=True)
for font in [zh,en]+([zh+':style=Bold'] if cfg.get('sourcehan') else []):
 family,file,index=sp.check_output(["fc-match","-f","%{family}|%{file}|%{index}",font]).decode().split('|')
 assert font.split(':')[0] in family.split(','),(font,family)
 if file.lower().endswith('.ttc') and int(index)>0:
  if cfg.get('hei') and font==zh:raise SystemExit('Provide a standalone licensed plotting font for '+font)
  sc=TTFont(file,fontNumber=int(index));file='tmp/previewSC.otf';sc.save(file);sc.close()
 font_manager.fontManager.addfont(file)
 assert font_manager.FontProperties(fname=file).get_name() in family.split(',')
mpl.rcParams.update({'mathtext.fontset':'stix','font.family':[en,zh],'svg.hashsalt':'USTB-R5','lines.linewidth':1.4})
blue='#1A3A55';teal='#00796F';red='#A44626';gray='#53697A';c=[blue,teal,red,'#857B52']
mpl.rcParams.update({'svg.fonttype':'none','pdf.fonttype':3,'font.size':12.6,'axes.labelcolor':blue,'text.color':blue,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#9AACBD','xtick.color':gray,'ytick.color':gray,'axes.unicode_minus':False,'grid.color':'#DBE4E8','axes.axisbelow':True,'legend.frameon':False})
D=P('figure_data');F=P('figures');tmp=P('build/fig');tmp.mkdir(parents=True,exist_ok=True)
def data(n):return pd.read_csv(D/(n+'.csv'))
def panel(w=8,h=3.6):
 fig,ax=plt.subplots(figsize=(w,h));ax.grid(axis='y',lw=.7);return fig,ax
plan=[]
def done(fig,id,title,section,ref):
 used.clear()
 for ext in ('svg','pdf'):fig.savefig((tmp if ext=='png' else F)/(id+'.'+ext),bbox_inches='tight',pad_inches=.08,dpi=210)
 (P('build')/('draw_fonts_'+str(id)+'.json')).write_text(json.dumps(used,indent=2))
 plt.close(fig);plan.append(f'|[{id}](figures/{id}.svg)|{title}|{section}|{ref}|')
