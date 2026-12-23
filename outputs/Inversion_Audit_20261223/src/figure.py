import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import pandas as pd,numpy as np
def font(b=False):return FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc')
def typ(x,y,s,n,b=False,c='#152D41'):
 fig.text(x,y,s,fontproperties=font(b),fontsize=n,color=c,va='center')
fig=plt.figure(figsize=(11,5.25),facecolor='#FAFBFA')
typ(.045,.92,'重构前预测反演对称性  |  独立反证',19,True)
typ(.045,.843,'4,188 条开发记录与 5,484 条独立回放记录按元素集合隔离。新增响应特征未稳定降低预测损失。',11)
typ(.045,.72,'相对强基线的对数损失降幅',13,True)
typ(.556,.72,'平衡准确率对未见连接模式敏感',13,True)
ax=fig.add_axes([.15,.25,.33,.395])
ax.set_facecolor('#FAFBFA')
ax.axvline(0,color='#90A0A9',lw=1)
ax.axvline(5,color='#177868',lw=1.3,ls='--')
ax.set_xlim(-8,8);ax.set_ylim(-.48,1.55)
for i,s in enumerate(['dev','external']):
 r=pd.read_csv('results/'+s+'_pairs.csv').iloc[0]
 ax.errorbar(r.pct,1-i,xerr=[[r.pct-r.low],[r.high-r.pct]],fmt='o',lw=2,capsize=4,color='#AD522D')
 ax.text(r.pct,1-i+.17,f'{r.pct:+.2f}%',ha='center',fontsize=11,weight='bold',color='#943A19')
ax.set_yticks([1,0],['开发五折','独立回放'],fontproperties=font(),fontsize=11)
ax.set_xticks([-6,-3,0,3,5],['−6%','−3%','0','3%','5%'])
ax.tick_params(length=0,pad=8,colors='#334C5B')
for p in ax.spines.values():p.set_visible(False)
typ(.046,.105,'横线为 95% 配对区间，绿色虚线为开发目标。',10)
z=pd.read_csv('results/novel.csv').query('panel=="wl_disjoint"').set_index('model')
a=pd.read_csv('results/external_base_score.csv',index_col=0);b=pd.read_csv('results/external_extra_score.csv',index_col=0)
typ(.56,.61,'方法',10);typ(.737,.61,'全部',10);typ(.86,.61,'未见连接',10)
for j,(k,s) in enumerate([('topo','拓扑规则'),('base_avg','强基线'),('extra_avg','新增机制')]):
 y=.515-.113*j
 typ(.56,y,s,11,True);typ(.737,y,format((b if j==2 else a).loc[k,'ba'],'.2%'),12,True,'#146B63');typ(.86,y,format(z.loc[k,'ba'],'.2%'),12,True,'#943A19')
typ(.56,.16,'未见连接子集共 4,002 条，仅 31 条有反演中心。',10)
typ(.56,.105,'该子集为探索性诊断，类别比例有显著变化。',10)
fig.savefig('results/overview.png',dpi=155)

