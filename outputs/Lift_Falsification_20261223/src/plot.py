from pathlib import Path
import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
a=pd.read_csv('results/effects.csv');v=pd.read_csv('results/counter.csv')
def font(b=0):return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc')
navy='#182F44';muted='#526575';pale='#d4dfe1';colors=['#007565','#335DA2']
fig=plt.figure(figsize=(12.6,7.25),facecolor='#F8FAFB')
def t(x,y,s,size=11,c=navy,b=0,ha='left'):
 fig.text(x,y,s,fontproperties=font(b),color=c,fontsize=size,ha=ha,va='center')
t(.045,.926,'跨库能加速，但在现有 27 块原编号上没有增量',21,b=1)
t(.045,.86,'主试验只读取邻接表。降时为正表示更快，横线与阴影为按来源晶体配对重采样的 95% 区间。',11.5,muted)
for j,label in enumerate(['Materials Project','Alexandria']):
 x=.057+j*.182
 fig.add_artist(Rectangle((x,.787),.011,.018,facecolor=colors[j]));t(x+.018,.797,label,11,colors[j],1)
t(.446,.797,'53 个保留来源晶体  /  261 张图  /  4 种编号  /  7 轮',11,muted)
t(.05,.71,'各规模相对该档最快外部对照的降时',13,b=1)
t(.525,.71,'逐层加强对照后的降时',13,b=1)
ax=fig.add_axes([.09,.27,.34,.377],facecolor='none')
for j,db in enumerate(['MP','AX']):
 d=a.query("db==@db and method=='Auto' and against=='external'").set_index('group').loc[['8','18','27','36','64']]
 x=np.arange(5);ys=100*d.gain.to_numpy()
 ax.fill_between(x,d.low.to_numpy()*100,d.high.to_numpy()*100,color=colors[j],alpha=.115)
 ax.plot(x,ys,'o-',color=colors[j],lw=2.25)
 for k,y in zip(x,ys):
  ax.text(k,y+(-4.2 if j==0 and k>0 else 4 if j==1 and k>0 or j==0 else -4),f'{y:.1f}',fontsize=9,weight='bold',color=colors[j],ha='center',va='center')
ax.set_ylim(-22,45);ax.set_xlim(-.36,4.37);ax.set_xticks(range(5),['8','18','27','36','64'])
ax.set_yticks([-20,0,20,40],['−20%','0','20%','40%']);ax.set_xlabel('超胞块数（各档汇总四种编号）',fontproperties=font(),fontsize=10,color=muted)
ax.axhline(0,color='#7B919C',lw=1);ax.grid(axis='y',color=pale,alpha=.7);ax.set_axisbelow(True)
right=fig.add_axes([.661,.27,.248,.377],facecolor='none')
right.axvline(0,color='#7B919C',lw=1)
right.set_xlim(-9,48);right.set_xticks([0,15,30,45],['0','15%','30%','45%']);right.set_ylim(-.55,4.55)
right.grid(axis='x',color=pale,alpha=.7);right.set_axisbelow(True);right.set_yticks([])
for i,(desc,grp,opt) in enumerate([('批量搜索','all','batch'),('最强外部对照','all','external'),('同对齐独立表','all','local'),('同对齐条件集合¹','all','VF'),('27 块原编号²','27_block','external')]):
 y=4-i;right.text(-10,y,desc,fontproperties=font(),fontsize=10.5,color=navy,ha='right',va='center')
 for j,db in enumerate(['MP','AX']):
  q=v if opt=='VF' else a
  r=q.query("method=='Auto' and group==@grp and against==@opt and db==@db").iloc[0]
  z=y+.157-j*.314
  right.plot([100*r.low,100*r.high],[z,z],c=colors[j],lw=1.8);right.plot(100*r.gain,z,'o',c=colors[j],ms=5)
  right.text(49,z,f'{r.gain*100:+.2f}%',fontsize=9.4,color=colors[j],weight='bold',va='center')
for a0 in [ax,right]:
 a0.spines[:].set_visible(False);a0.tick_params(axis='both',length=0,labelcolor=muted,labelsize=10,pad=6)
fig.add_artist(Rectangle((.04,.033),.92,.122,facecolor='#E8EFF1'))
t(.058,.115,'¹ 追加反证给条件集合相同的平移对齐与遍历。  ² 当前输入布局，与上一轮的 27 块专用算法比较。',10.6,navy,1)
t(.058,.07,'包含布局识别、建表、遍历、回退和写回。所有数据为短环查询时间，不代表完整重构或生成吞吐。',10.6,muted)
fig.savefig('results/summary.png',dpi=136)

