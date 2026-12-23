import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
import pandas as pd
def ft(b=0):return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc')
navy='#162e48';teal='#006c69';gray='#536b7e';amber='#b85521'
fig=plt.figure(figsize=(12,6.2),facecolor='#f8fafb')
def text(x,y,t,c=navy,s=12,b=0,ha='left'):fig.text(x,y,t,ha=ha,va='center',fontproperties=ft(b),color=c,fontsize=s)
text(.046,.925,'GFN-FF 短环搜索省下了多少重构时间？',s=19,b=1)
text(.046,.852,'同一批 18 个新组成，原生协议三轮配对。每个组成取中位数后求和，含 4 个入口失败。',gray,11)
v=pd.read_csv('results/time.csv').query("protocol=='native'").set_index('arm')
ax=fig.add_axes([.195,.50,.678,.26]);ax.set_axis_off();ax.set_xlim(0,10);ax.set_ylim(-.5,2.5)
for i,(a,l) in enumerate([('Ref','冻结库'),('Stop','早停 DFS'),('Join','单轮＋逆向索引')]):
 r=v.loc[a];y=2-i;ax.barh(y,r.wall-r.ring,color=navy,height=.58);ax.barh(y,r.ring,left=r.wall-r.ring,color=amber,height=.58)
 ax.text(-.2,y,l,ha='right',va='center',color=navy,fontproperties=ft(i==2),fontsize=12)
 ax.text(r.wall+.13,y,f'{r.wall:.3f} s',va='center',fontsize=12,color=navy)
text(.665,.79,'■  其余耗时',navy,10);text(.79,.79,'■  短环搜索',amber,10)
text(.046,.436,'把短环搜索单独放大',s=14,b=1)
b=fig.add_axes([.195,.11,.64,.266]);b.set_axis_off();b.set_xlim(0,10.6);b.set_ylim(-.5,3.5)
for i,(a,l) in enumerate([('Stop','早停 DFS'),('One','单轮'),('Index','逆向索引'),('Join','单轮＋逆向索引')]):
 cost=v.loc[a,'ring']*1000;y=3-i;b.barh(y,cost,color=teal if a=='Join' else '#9bb5c5',height=.58)
 b.text(-.22,y,l,ha='right',va='center',color=navy,fontproperties=ft(i==3),fontsize=11.5)
 b.text(cost+.14,y,f'{cost:.2f} ms',va='center',fontsize=11.5,color=navy)
text(.046,.049,'上图单位为秒，下图为毫秒。相对早停 DFS，环搜索省约 6.8 毫秒，完整重构降时的 95% 区间跨零。',gray,10.3)
fig.savefig('results/comparison.png',dpi=143)
