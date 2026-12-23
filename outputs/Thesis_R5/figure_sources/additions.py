from pathlib import Path as P
exec(P('figure_sources/phase1.py').read_text().split("flows('01'")[0])
f,a=plt.subplots(figsize=(8.6,2.9));a.axis('off');a.set(xlim=(0,10),ylim=(-.1,4.25))
for i in range(4):
 y=3.26-i*.85
 for j in range(4):
  x=.4+j*.99
  a.add_patch(FancyBboxPatch((x,y-.31),.88,.62,boxstyle='round,pad=0.02',lw=.6,edgecolor='#91A5AD',facecolor=teal if i==j else '#ECF2F7'))
  a.text(x+.44,y,'$'+('s' if i==j else 'x')+'_{'+str(j+1)+'}$',ha='center',va='center',color='white' if i==j else blue,fontsize=13)
 for x,v in [(5.6,'$F(X_{'+str(i+1)+'})$'),(7.55,r'$(f^+_'+str(i+1)+r'- f_0)/\delta_'+str(i+1)+'$'),(9.4,'$g_{'+str(i+1)+'}$')]:a.text(x,y,v,ha='center',va='center',fontsize=13)
 for x0,x1 in [(4.36,4.96),(6.21,6.62),(8.51,9.03)]:a.annotate('',(x1,y),(x0,y),arrowprops=dict(arrowstyle='->',color=teal))
for x,v in [(2.3,'扰动矩阵'),(5.6,'逐行目标'),(7.55,'按实际位移作差商'),(9.35,'梯度分量')]:a.text(x,3.94,v,ha='center',fontsize=11)
done(f,'matrix','','','')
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
 ax[0].step(np.maximum(.00001,x),np.arange(1,len(x)+1)/len(x),where='post',color=clr,label=('匹配' if match else '未匹配')+f'（{len(x)}）')
ax[0].set_xscale('log');ax[0].set_xlabel('绝对体积变化率（%，对数轴）');ax[0].set_ylabel('累计比例');ax[0].legend(loc='upper left',fontsize=9);ax[0].grid(alpha=.7)
v=df[~df.fit];counts=[sum((v.forward=='lattice')&(v.reverse=='lattice')),sum(v.forward!=v.reverse),sum((v.forward=='sites')&(v.reverse=='sites'))]
a=ax[1];b=a.barh([2,1,0],counts,height=.56,color=[blue,gray,red]);a.bar_label(b,padding=4);a.set_xlim(0,90);a.set_yticks([2,1,0],['双向无晶格映射','单向无晶格映射','双向进入位置检验']);a.set_xlabel('未匹配结构对数')
done(f,'cross','','','')
