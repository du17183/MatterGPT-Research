from pathlib import Path
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
navy='#152f44';teal='#00756c';grey='#536b7c';blue='#476782';amber='#AE4A1A'
def ft(b=False):return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc')
fig=plt.figure(figsize=(12,6.6),facecolor='#F7F9FA')
def t(x,y,s,c=navy,size=12,b=False,ha='left'):
 fig.text(x,y,s,fontproperties=ft(b),color=c,fontsize=size,ha=ha,va='center')
t(.045,.922,'有限超胞上，共享不同根的路径计算能省多少时间？',size=20,b=True)
t(.045,.851,'两批独立材料图，固定 3–6 元环和原始输出规则，含建表、回退、写回及清理。',grey,12)
t(.045,.742,'相对最快单根对照的查询降时',size=14,b=True)
t(.045,.686,'图级配对重采样 95% 区间，负值表示变慢',grey,11)
a=pd.read_csv('results/effects.csv')
ax=fig.add_axes([.18,.286,.27,.338]);ax.set_xlim(-42,82);ax.set_ylim(-.5,4.5);ax.set_axis_off()
for x in [-40,0,40,80]:
 ax.axvline(x,c='#8BA1A8' if x==0 else '#d4dfe1',lw=1)
 ax.text(x,-.85,str(x)+'%',c=grey,fontsize=10,ha='center')
for i,(name,p,s) in enumerate([('第一批 65 张','confirm','all'),('第二批 67 张','independent','all'),('第二批可共享','independent','active'),('第二批回退','independent','fallback'),('打乱原子编号','challenge_arbitrary','all')]):
 r=a.query("panel==@p and section==@s and ref=='single' and arm=='Lift' and K==500 and U==20").iloc[0]
 y=4-i;c=teal if r.gain>0 else amber
 ax.plot([r.low*100,r.high*100],[y,y],color=c,lw=2);ax.plot(r.gain*100,y,'o',color=c,ms=8)
 ax.text(-45,y,name,color=navy,va='center',ha='right',fontsize=11,fontproperties=ft(i<2))
 ax.text(85,y,f'{r.gain:.2%}',color=c,va='center',fontsize=11,weight='bold')
fig.add_artist(plt.Line2D([.555,.555],[.219,.77],color='#d5dfe0'))
t(.59,.742,'第二批的全图查询时间',size=13,b=True)
t(.59,.686,'67 张图各扫描一次，合计毫秒',grey,11)
d=pd.read_csv('results/totals.csv').query("panel=='independent' and section=='all' and K==500 and U==20").set_index('arm')
ax=fig.add_axes([.754,.279,.204,.342]);ax.set_xlim(0,9.9);ax.set_ylim(-.5,4.5);ax.set_axis_off()
for i,(k,l) in enumerate([('Join','旧短环算法'),('KeyJoin','强化单根对照'),('Lift','原始共享方案'),('LocalKey','逐根字典＋快回退'),('LiftKey','共享字典＋快回退')]):
 y=4-i;x=d.loc[k].total_ms;c=teal if 'Lift' in k else blue
 ax.barh(y,x,height=.46,color=c)
 ax.text(-.32,y,l,va='center',ha='right',color=navy,fontproperties=ft('Lift' in k),fontsize=11)
 ax.text(x+.24,y,f'{x:.3f}',va='center',color=c,fontsize=11,weight='bold')
fig.add_artist(Rectangle((.043,.035),.91,.124,facecolor='#e3eeed',edgecolor='none',zorder=-1))
t(.059,.115,'通过匹配的 96 张图共享计算，另 36 张原样回退。两批共 33,046 个根，原生输出逐整数一致。',size=11.6,b=True)
t(.059,.068,'快回退采用强化单根对照。只测短环查询，不能把局部降时直接换算为完整材料生成吞吐。',grey,10.8)
fig.savefig('results/summary.png',dpi=125)

