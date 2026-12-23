import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
import pandas as pd
from pathlib import Path
navy='#142E44';blue='#26556d';teal='#00776B';light='#eaf4f0';red='#b65023';grey='#526b78'
def font(b=False):
 return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc')
fig=plt.figure(figsize=(12,6.6),facecolor='#F7F9F9')
def txt(x,y,t,c=navy,sz=12,b=False,align='left'):
 fig.text(x,y,t,color=c,fontsize=sz,fontproperties=font(b),ha=align,va='center')
txt(.05,.932,'保序短环枚举的收益来自哪里？',sz=21,b=True)
txt(.05,.864,'所有时间都含建表和清理。每张图遍历全部根，取多轮中位数后按数据集求和。',grey,12)
txt(.05,.76,'原预算下，短环查询总降时',sz=14,b=True)
txt(.05,.702,'与七种对照中耗时最短者比较，线段为 95% 配对区间',grey,10.4)
d=pd.read_csv('results/contrasts.csv').query("K==500 and U==20 and vs=='Best'").set_index('family')
ax=fig.add_axes([.176,.305,.241,.329]);ax.set_xlim(0,30);ax.set_ylim(-.45,3.45);ax.axis('off')
for x in [0,10,20,30]:
 ax.axvline(x,color='#d5dfe0',lw=1)
 ax.text(x,-.69,str(x)+'%',ha='center',fontsize=10,c=grey)
for i,(k,v) in enumerate([('GFN','材料图  39'),('DD','DD  48'),('COIL-DEL','COIL-DEL  48'),('NCI1','NCI1  48')]):
 y=3-i;a=d.loc[k];color=teal if not i else blue
 ax.plot([a.low*100,a.high*100],[y,y],color=color,lw=2)
 ax.plot(a.gain*100,y,marker='o',ms=8,color=color)
 ax.text(-1.5,y,v,va='center',ha='right',fontproperties=font(i==0),fontsize=11,color=navy)
 ax.text(31.7,y,f'{a.gain:.2%}',ha='left',va='center',color=color,weight='bold',fontsize=11)
fig.add_artist(plt.Line2D([.512,.512],[.23,.775],color='#d5dfe0'))
txt(.55,.76,'材料图上，两道限额作用不同',sz=14,b=True)
txt(.55,.702,'追加消融，39 张图合计毫秒，GCC -O3，九轮',grey,10.4)
a=pd.read_csv('results/quota.csv').query("opt=='O3'").set_index('ref')
ax=fig.add_axes([.706,.304,.23,.33]);ax.set_xlim(0,38);ax.set_ylim(-.45,3.45);ax.axis('off')
for i,(name,time,col) in enumerate([('保留双限额',a.join_ms.iloc[0],teal),('去掉事件上限¹',a.loc['NoKStop'].ref_ms,blue),('取消写满即停',a.loc['NoUStop'].ref_ms,red),('等价逆向索引',a.loc['Reverse'].ref_ms,blue)]):
 y=3-i;ax.barh(y,time,color=col,height=.45)
 ax.text(-1.6,y,name,ha='right',va='center',color=navy,fontproperties=font(i==0),fontsize=11)
 ax.text(time+1,y,f'{time:.2f}',va='center',color=col,weight='bold',fontsize=11)
fig.add_artist(Rectangle((.046,.042),.913,.125,facecolor='#e4efed',ec='none',zorder=-1))
txt(.06,.123,'¹  原预算为 500 次闭合事件和 20 个写入列。10,073 个材料根查询均未触发 500 次上限。',navy,11.2,True)
txt(.06,.078,'取消该限制只用于诊断，其他输入可能改变输出。图中数据只覆盖短环查询，不能推算完整重构或生成吞吐。',grey,10.7)
fig.savefig('results/evidence.png',dpi=132)

