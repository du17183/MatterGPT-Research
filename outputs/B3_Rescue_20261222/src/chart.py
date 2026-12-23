import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.font_manager import FontProperties
def font(b=False):
 return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc')
d=pd.read_csv('results/new_effects.csv').query("test=='Replay' and metric=='wall_s' and band=='all'")
fig=plt.figure(figsize=(11,6.25),facecolor='#f7f9fc')
a=fig.add_axes([.26,.18,.54,.65],facecolor='#f7f9fc')
ink='#122b45';t1='#006d68';t2='#ab4717';sub='#485b70'
fig.text(.052,.91,'保序重算的完整重构降时',fontproperties=font(1),fontsize=20,color=ink)
fig.text(.052,.854,'18 个新组成  ·  3 轮配对  ·  横线为按组成重抽得到的 95% 区间',fontproperties=font(),fontsize=11,color=sub)
a.set_xlim(-5,15);a.set_ylim(-.55,5.55);a.spines[:].set_visible(False)
a.set_xticks([-5,0,5,10,15],['−5%','0','5%','10%','15%']);a.set_yticks([])
a.tick_params(axis='x',length=0,pad=7,colors=sub);a.grid(axis='x',color='#dae2ec',lw=.9);a.axvline(0,color=ink,lw=1.25)
for x,txt,color in [(16.4,'原生',t1),(19.5,'严格',t2)]:
 a.text(x,5.52,txt,fontproperties=font(1),fontsize=11,color=color,ha='right',va='center')
for i,(ref,label) in enumerate([('B','原 B3（对象复用）'),('Q','原 Q'),('QY','强化 NumPy QY'),('Slots','同编译，仅目标槽'),('Col','同编译，仅列共享'),('TRF','解析 TRF 含回退')]):
 y=5-i
 a.text(-5.5,y,label,fontproperties=font(1 if ref=='QY' else 0),color=ink,fontsize=11.3,ha='right',va='center')
 for p,o,c,mark,x in [('native',.115,t1,'o',16.4),('hard',-.115,t2,'s',19.5)]:
  r=d.loc[(d.ref==ref)&(d.protocol==p)]
  if len(r):
   h=r.iloc[0];z=100*h.gain
   a.errorbar(z,y+o,xerr=[[z-100*h.low],[100*h.high-z]],color=c,fmt=mark,lw=2,ms=6,capsize=3)
   text=f'{z:.2f}%'.replace('-','−')
  else:text='—'
  a.text(x,y,text,va='center',ha='right',fontsize=11,color=c)
fig.text(.052,.042,'正值表示 Replay 更快。严格协议的物理评价上限为 15,000 行。TRF 仅作原生对照。',fontproperties=font(),fontsize=10.3,color=sub)
fig.savefig('results/完整重构对照.png',dpi=152)
