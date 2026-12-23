from common import *
z=data('failures').set_index('status')
def bars(id,t,s,src,labels,series,ylim,unit,digits=1,width=8):
 f,a=panel(width);x=np.arange(len(labels));n=len(series);d=.74/n
 for i,(k,y) in enumerate(series.items()):
  b=a.bar(x+(i-(n-1)/2)*d,y,width=d*.88,label=k,color=c[i],hatch=['','///','...','xx'][i],edgecolor='white',linewidth=.42)
  a.bar_label(b,fmt='%.'+str(digits)+'f',fontsize=11.8,padding=2)
 a.set_xticks(x,labels);a.set_ylim(0,ylim);a.set_ylabel(unit);a.legend(ncol=n,loc='lower center',bbox_to_anchor=(.5,1),borderaxespad=0);done(f,id,t,s,src)
bars('06','P96 互斥判定中的未输出请求','3.1','failures.csv，每臂 3,072',[n.replace('无效结构','原生检查未通过') for n in z.index],{'原始' if k=='C0' else '约束':z[k] for k in z},1060,'请求数',0,9)
z=data('summary');z=z[(z.layer=='pools')&(z.stage=='old')].copy();z['rate']=100*z.valid/z.slots
bars('07_09','合理率的权重及组成分层','3.7、3.9','summary.csv，分组不可相加',['总体','9301','9302','9303','已见组成','未见组成'],{'原始' if k=='C0' else '约束':z[z.arm==k].rate.to_numpy() for k in ['C0','C2']},104,'合理结构生成率（%）',1,9.4)
def intervals(id,title,section,ref,labs,y,lo,hi,unit):
 f,a=panel(8.5,3.6);a.grid(False);a.grid(axis='x');a.axvline(0,color=gray,lw=1);a.set_yticks(range(len(labs)),labs);a.set_ylim(len(labs)-.45,-.55);a.set_xlabel(unit)
 d=max(hi)-min(min(lo),0);a.set_xlim(min(0,min(lo))-d*.06,max(hi)+d*.26)
 for i,(m,l,h) in enumerate(zip(y,lo,hi)):
  a.errorbar(m,i,xerr=[[m-l],[h-m]],color=teal if l>0 else red,fmt='o',capsize=4,lw=1.7)
  a.text(h+.02*d,i,f'{m:.2f}',va='center',fontsize=11.8)
 done(f,id,title,section,ref)
z=data('fixed_trace');f,axs=plt.subplots(1,2,figsize=(9,3.3),layout='constrained')
for i,(a,k,t,d) in enumerate(zip(axs,['max_obj_abs','max_grad_abs'],['目标值最大绝对差','梯度分量最大绝对差'],[1e-13,1e-5])):
 a.plot(z.step,z[k]/d,['o-','s--'][i],color=c[i],lw=1.85);a.set_xticks(z.step);a.set_ylim(0,3.9);a.grid(axis='y');a.set_xlabel('固定求解请求序号')
 a.set_title(t,fontsize=13,pad=8);a.text(.005,1.025,r'$\times 10^{-13}$' if not i else r'$\times 10^{-5}$',transform=a.transAxes,ha='left',va='bottom',fontsize=13)
done(f,'14','固定求值点的误差','4.3','fixed_trace.csv')
s=data('contrasts')
for k,id,y,arms in [('wall_s','16','完整重构用时降幅',[('W46','A1'),('W47','G'),('new','T')]),('core_s','17','完整重构核秒降幅',[('W46','A1'),('W47','G'),('new','T')]),('solver_s','19','局部与全程的用时降幅',[('W47','G'),('new','T')])]:
 if id!='17':continue
 labels=[];v=[]
 for g,b in arms:
  for kind in (['native','hard'] if id!='19' else ['native']):
   for metric in ([k] if id!='19' else ['solver_s','wall_s']):
    q=s[(s.stage==g)&(s.base==b)&(s.protocol==kind)&(s.metric==metric)&(s.test.isin(['A5','B']))];assert len(q)==1
    labels.append({'W46':'多进程','W47':'逐行几何','new':'同核回调'}[g]+'　'+(('原生' if kind=='native' else '严格') if id!='19' else ('求解' if metric==k else '全程')))
    v.append(q.iloc[0])
 q=pd.DataFrame(v);intervals(id,y+'及 95% 区间','4.8、4.9','contrasts.csv，W46、W47、专项，图19为原生协议',labels,q.effect_pct,q.lo,q.hi,y+'（%）')
z=data('consistency').query('stage=="W47" and protocol=="native"').set_index('arm').loc[['B','N','R']]
bars('18','W47 相对参考数值路径的分层一致性','4.9','consistency.csv，原生协议，每臂 84',['保序批量','NumPy 向量化','逆序归约'],{'轨迹一致':z.solver,'CIF 字节一致':z.byte,'双向三维匹配':z.structure_match},97,'一致数',0)
z=data('system');f,a=panel(9,3.6);xx=np.arange(12)
for k,m,n,clr in [('fixed','o','固定共享',blue),('six','s','六候选',red),('auto','^','集成优化',teal)]:
 a.scatter(xx+{'fixed':-.14,'six':0.,'auto':.14}[k],z[k+'_rate'],s=48,color=clr,marker=m,label=n)
a.axvline(5.5,color='#AAB6BF',ls='--');a.set_xticks(xx,z.group);a.set_ylabel('合理唯一 CIF / 分钟');a.legend(ncol=3,loc='lower center',bbox_to_anchor=(.5,1));a.set_ylim(60,148)
done(f,'24','I11 两轮正式验收的逐组吞吐','5.6','system.csv，固定版每组成 3 提议，后两者为 6 提议')

f,a=plt.subplots(figsize=(9,3.6))
a.grid(axis='x');a.axvline(0,color=blue,lw=1.3,ls='--')
q=[('fixed','G','wall_s','逐行几何　固定点'),('W47','G','solver_s','逐行几何　求解'),('W47','G','wall_s','逐行几何　完整'),('new','T','solver_s','同核回调　求解'),('new','T','wall_s','同核回调　完整')]
for i,(stage,base,unit,title) in enumerate(q):
 t=s[(s.stage==stage)&(s.base==base)&(s.protocol==('fixed' if i==0 else 'native'))&(s.metric==unit)&(s.test=='B')]
 assert len(t)==1
 row=t.iloc[0];m,l,h=row.effect_pct,row.lo,row.hi
 co=[blue,teal,red][0 if not i else 1 if i<3 else 2]
 a.errorbar(m,i,xerr=[[m-l],[h-m]],fmt='s' if i>2 else 'o',ms=7,capsize=5,lw=1.8,color=co,mfc=co if l>0 else 'white')
 a.text(31.6,i,f'{m:6.2f}   [{l:.2f},  {h:.2f}]'.replace('-','−'),va='center',fontsize=13.5)
a.text(31.6,-.88,'降幅与 95% 配对区间',va='center',fontsize=12)
a.set(yticks=range(5),yticklabels=[r[-1] for r in q],xticks=np.arange(-5,31,5),xlim=(-5,30.5),ylim=(4.55,-.85),xlabel='相对参照的用时降幅（%）')
for y in [.5,2.5]:a.axhline(y,color='#a1b2bc',lw=.7)
done(f,'19','','','')
o=json.load(open(D/'example.json'));L=np.array(o['lattice']['matrix'])
v=(D/'example.cif').read_text().split('_atom_site_occupancy')
u=[r.split() for r in v[1].strip().splitlines() if r.strip()]
species=np.array([r[0] for r in u]);p=np.array([r[3:6] for r in u],float)
assert species.tolist()==[s['species'][0]['element'] for s in o['sites']]
assert len(u)==18 and abs((p-np.array([s['abc'] for s in o['sites']])+.5)%1-.5).max()<1e-7
for k in ['length_a','length_b','length_c','angle_alpha','angle_beta','angle_gamma','volume']:
 assert abs(float(v[0].split('_cell_'+k)[1].split()[0])-o['lattice'][k.split('_')[-1]])<1e-7
p=p%1
f,axs=plt.subplots(1,2,figsize=(8.8,4.75))
f.subplots_adjust(top=.85,bottom=.14,wspace=.23)
for i,a in enumerate(axs):
 x,y=(0,1) if not i else (0,2)
 for w in itertools.product([0,1],repeat=3):
  for j in range(3):
   b=np.array(w)
   if not b[j]:
    corners=np.stack([b,b+np.eye(3)[j]])@L;a.plot(corners[:,x],corners[:,y],color='#A6B9C4',lw=1,zorder=0)
 for k,color in zip(['Sc','Pt','Ge'],[blue,teal,red]):
  a.scatter(*(p[species==k]@L)[:,[x,y]].T,s=118,facecolor=(color if k!="Ge" else "white"),label=k,marker={'Sc':'o','Pt':'s','Ge':'^'}[k],edgecolor=color,lw=1.3)
 a.set_aspect('equal');a.set_xlabel('x（Å）');a.set_ylabel(('y' if not i else 'z')+'（Å）');a.margins(.18)
 for j in [0,16,17,14,8]:
  xy=(p[j]@L)[[x,y]]
  offsets={0:(-10,16),16:(15,-15),14:(-20,16),8:(18,15),17:(16,-13)} if i else {0:(-10,16),16:(16,11),14:(12,15),8:(9,12),17:(16,-13)}
  a.annotate(str(j),xy,xytext=offsets[j],ha='center',va='center',textcoords='offset points',fontsize=13,arrowprops=dict(arrowstyle='-',lw=.9,shrinkB=4,color=gray))
 if not i:f.legend(*a.get_legend_handles_labels(),loc='upper center',ncol=3,columnspacing=3,handletextpad=.35)
done(f,'25','新机实际 ScGePt 结构的两个笛卡尔投影','5.8','example.json、CIF 及请求标识，分数坐标按单位晶胞取模，边框为晶胞，无虚构键')
