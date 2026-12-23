from common import *
z=pd.read_csv('figure_data/factorial.csv');z=z[(z.metric=='valid')&z.contrast.isin(['index','cover','interaction','both'])]
intervals=['编号主效应','覆盖主效应','交互效应','联合相对全关']
f,a=panel(8.2,3.05)
for i,x in enumerate(z.itertuples()):
 a.errorbar(x.effect,3-i,xerr=[[x.effect-x.lo],[x.hi-x.effect]],color=[blue,teal,red,blue][i],marker='o',capsize=4,lw=2)
 a.text(x.hi+.8,3-i,'%.2f'%x.effect,va='center')
a.set_yticks(range(4),intervals[::-1]);a.axvline(0,color=gray,lw=.8);a.set_xlim(-1,56);a.set_ylim(-.55,3.55);a.set_xlabel('合理率差与按组成配对的 95% 区间（百分点）')
done(f,'factor','','','')
df=pd.read_csv('figure_data/cross.csv');f,ax=plt.subplots(1,2,figsize=(9.2,3.2),layout='constrained')
for match,clr in [(True,teal),(False,red)]:
 x=df[df.fit==match].abs_vol_change_pct.sort_values()
 ax[0].step(np.maximum(.00001,x),np.arange(1,len(x)+1)/len(x),where='post',ls='-' if match else '--',color=clr,label=('匹配' if match else '未匹配')+f'（{len(x)}）')
ax[0].set_xscale('log');ax[0].set_xlabel('绝对体积变化率（%，对数轴）');ax[0].set_ylabel('累计比例');ax[0].legend(loc='upper left',fontsize=11);ax[0].grid(alpha=.7)
v=df[~df.fit];counts=[sum((v.forward=='lattice')&(v.reverse=='lattice')),sum(v.forward!=v.reverse),sum((v.forward=='sites')&(v.reverse=='sites'))]
a=ax[1];b=a.barh([2,1,0],counts,height=.56,color=[blue,gray,red]);a.bar_label(b,padding=4);a.set_xlim(0,90);a.set_yticks([2,1,0],['双向无晶格映射','单向无晶格映射','双向进入位置检验']);a.set_xlabel('未匹配结构对数')
done(f,'cross','','','')
