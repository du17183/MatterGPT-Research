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
def labels_as_paths(self,gc,x,y,s,prop,angle,ismath=False,mtext=None):
    self._draw_text_as_path(gc,x,y,s,prop,angle,ismath)
RendererPdf.draw_text=labels_as_paths
for p in ['/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc']:
 font_manager.fontManager.addfont(p)
blue='#1A3A55';teal='#00796F';red='#A44626';gray='#53697A';c=[blue,teal,red,'#857B52']
mpl.rcParams.update({'font.family':font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name(),'svg.fonttype':'none','pdf.fonttype':3,'font.size':11,'axes.labelcolor':blue,'text.color':blue,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#9AACBD','xtick.color':gray,'ytick.color':gray,'axes.unicode_minus':False,'grid.color':'#DBE4E8','axes.axisbelow':True,'legend.frameon':False})
D=P('figure_data');F=P('figures');tmp=P('build/fig');tmp.mkdir(parents=True,exist_ok=True)
def data(n):return pd.read_csv(D/(n+'.csv'))
def panel(w=8,h=3.6):
 fig,ax=plt.subplots(figsize=(w,h));ax.grid(axis='y',lw=.7);return fig,ax
plan=[]
def done(fig,id,title,section,ref):
 for ext in ('svg','pdf','png'):fig.savefig((tmp if ext=='png' else F)/(id+'.'+ext),bbox_inches='tight',pad_inches=.16,dpi=210)
 plt.close(fig);plan.append(f'|[{id}](figures/{id}.svg)|{title}|{section}|{ref}|')
def flows(id,title,section,ref,rows):
 fig,ax=plt.subplots(figsize=(10,1.02*len(rows)+.4));ax.axis('off');n=len(rows);ax.set(xlim=(0,10),ylim=(0,n))
 for i,(name,*r) in enumerate(rows):
  y=n-i-.5;ax.text(.04,y,name,ha='left',va='center',weight='bold',color=c[i%3],fontsize=12)
  b=8.45/len(r)
  for j,v in enumerate(r):
   x=1.5+b*j
   ax.add_patch(FancyBboxPatch((x,y-.32),b-.42,.64,boxstyle='round,pad=0.04,rounding_size=.06',edgecolor=c[i%3],facecolor=['#ECF2F7','#E6F4F0','#FFF1E8'][i%3],lw=.9))
   ax.text(x+b/2-.21,y,v,ha='center',va='center',fontsize=10.8)
   if j+1<len(r):ax.annotate('',xy=(x+b-.05,y),xytext=(x+b-.37,y),arrowprops=dict(arrowstyle='->',color=gray,lw=1.3))
 done(fig,id,title,section,ref)
flows('01','冻结 MatterGPT 的两个条件分支','2.4','model.py 与 config/lock.json',[['属性路径','词元与位置嵌入','前置形成能投影','8 层因果块\n8 头、宽 512'],['晶系路径','共享嵌入输入','前置晶系投影','8 层因果块\n8 头、宽 512'],['输出','两路特征拼接','线性融合与归一化','183 词的分数']])
flows('02','从条件提示到晶体输出的两个干预位置','2.2、5.1','P116、P410',[['离散生成','组成与目标条件','条件约束解码','周期边序列'],['连续重构','图解析与初始嵌入','保序几何求解','松弛与几何检查'],['集合输出','三维匹配与去重','质量约束选择','结构与代理复评']])
flows('03_04','声明、覆盖和预算的必要条件示例','3.3、3.4','mask30.py，构造示例，无实验量',[['编号范围','已声明 5 个节点','可引用 0 至 4','编号 5 被屏蔽'],['长度下界','5 个节点未覆盖','至少再写 3 条边','至少需要 9 个词'],['结束条件','提交完整平移词','检查边界与全覆盖','允许自然结束']])
flows('05','C2 每一步的状态更新和失败处理','3.5','scheduler_interface.py',[['正常步','读取前缀状态','计算相位阈值','掩码与截断','抽样并更新'],['继续生成','边尚未写完','暂存端点','补齐平移词','更新覆盖位集'],['异常步','无支持或超长','按协议停止','保留失败码','计入请求分母']])
z=data('failures').set_index('status')
def bars(id,t,s,src,labels,series,ylim,unit,digits=1,width=8):
 f,a=panel(width);x=np.arange(len(labels));n=len(series);d=.74/n
 for i,(k,y) in enumerate(series.items()):
  b=a.bar(x+(i-(n-1)/2)*d,y,width=d*.88,label=k,color=c[i],hatch=['','///','...','xx'][i],edgecolor='white',linewidth=.42)
  a.bar_label(b,fmt='%.'+str(digits)+'f',fontsize=10,padding=2)
 a.set_xticks(x,labels);a.set_ylim(0,ylim);a.set_ylabel(unit);a.legend(ncol=n,loc='lower center',bbox_to_anchor=(.5,1),borderaxespad=0);done(f,id,t,s,src)
bars('06','P96 互斥判定中的未输出请求','3.1','failures.csv，每臂 3,072',[n.replace('无效结构','原生检查未通过') for n in z.index],{'原始' if k=='C0' else '约束':z[k] for k in z},1060,'请求数',0,9)
z=data('summary');z=z[(z.layer=='pools')&(z.stage=='old')].copy();z['rate']=100*z.valid/z.slots
bars('07_09','合理率的权重及组成分层','3.7、3.9','summary.csv，分组不可相加',['总体','9301','9302','9303','已见组成','未见组成'],{'原始' if k=='C0' else '约束':z[z.arm==k].rate.to_numpy() for k in ['C0','C2']},104,'合理结构生成率（%）',1,9.4)
def intervals(id,title,section,ref,labs,y,lo,hi,unit):
 f,a=panel(8.5,3.6);a.grid(False);a.grid(axis='x');a.axvline(0,color=gray,lw=1);a.set_yticks(range(len(labs)),labs);a.set_ylim(len(labs)-.45,-.55);a.set_xlabel(unit)
 d=max(hi)-min(min(lo),0);a.set_xlim(min(0,min(lo))-d*.06,max(hi)+d*.26)
 for i,(m,l,h) in enumerate(zip(y,lo,hi)):
  a.errorbar(m,i,xerr=[[m-l],[h-m]],color=teal if l>0 else red,fmt='o',capsize=4,lw=1.7)
  a.text(h+.02*d,i,f'{m:.2f}',va='center',fontsize=10)
 done(f,id,title,section,ref)
z=data('ablation');intervals('08','自由生成组件配对差及 95% 区间','3.8','P16，ablation.csv，不能跨行相加',z.test+' 相对 '+z.base,z.delta_pp,z.lo_pp,z.hi_pp,'合理率差（百分点）')
flows('10_11','参考逐点求值与保序批处理','4.3、4.4','P400、P401',[['参考路径','基点与扰动点','逐点几何求值','按实际位移差分'],['批量路径','按坐标分块','跨行批量几何','逐行保序求值'],['确定性提交','按全局索引回填','检查梯度完整性','回交原求解器']])
flows('12_13','周期图的几何依赖及浮点边界','4.4、4.5','B3 独立章，算法与式 4.1 至 4.5',[['共享','周期拓扑与索引','边映射与项顺序','固定权重'],['跨行','扰动参数','度量及提升坐标','所需内积槽'],['点内','参考标量幂与夹紧','顺序加权与排斥','标量目标值']])
z=data('fixed_trace');f,axs=plt.subplots(1,2,figsize=(9,3.3),layout='constrained')
for i,(a,k,t,d) in enumerate(zip(axs,['max_obj_abs','max_grad_abs'],['目标值最大绝对差','梯度分量最大绝对差'],[1e-13,1e-5])):
 a.plot(z.step,z[k]/d,'o-',color=c[i],lw=2);a.set_xticks(z.step);a.set_ylim(0,3.9);a.grid(axis='y');a.set_xlabel('固定求解请求序号');a.set_title(t+('（$\\times 10^{-13}$）' if not i else '（$\\times 10^{-5}$）'),fontsize=12)
done(f,'14','JVASP-8063 参考轨迹上的反序归约误差','4.5','fixed_trace.csv，7 个同点比较，非自由轨迹')
flows('15','按求值行预约与真实预算反例','4.6','P403，budget.csv',[['严格协议','总容量 15,000 行','405 组共 14,985 行','余 15 行，不足 37 行'],['原生协议','按外层请求检查','第 406 组完成','累计 15,022 行']])
s=data('contrasts')
for k,id,y,arms in [('wall_s','16','完整重构用时降幅',[('W46','A1'),('W47','G'),('new','T')]),('core_s','17','完整重构核秒降幅',[('W46','A1'),('W47','G'),('new','T')]),('solver_s','19','局部与全程的用时降幅',[('W47','G'),('new','T')])]:
 labels=[];v=[]
 for g,b in arms:
  for kind in (['native','hard'] if id!='19' else ['native']):
   for metric in ([k] if id!='19' else ['solver_s','wall_s']):
    q=s[(s.stage==g)&(s.base==b)&(s.protocol==kind)&(s.metric==metric)&(s.test.isin(['A5','B']))];assert len(q)==1
    labels.append({'W46':'多进程','W47':'批量几何','new':'同核回调'}[g]+'　'+(('原生' if kind=='native' else '严格') if id!='19' else ('求解' if metric==k else '全程')))
    v.append(q.iloc[0])
 q=pd.DataFrame(v);intervals(id,y+'及 95% 区间','4.8、4.9','contrasts.csv，W46、W47、专项，图19为原生协议',labels,q.effect_pct,q.lo,q.hi,y+'（%）')
z=data('consistency').query('stage=="W47" and protocol=="native"').set_index('arm').loc[['B','N','R']]
bars('18','W47 相对参考数值路径的分层一致性','4.9','consistency.csv，原生协议，每臂 84',['保序批量','NumPy 向量化','逆序归约'],{'轨迹一致':z.solver,'CIF 字节一致':z.byte,'双向三维匹配':z.structure_match},97,'一致数',0)
flows('20_21_22','系统层的三维匹配与多样化输出','5.2 至 5.4','P65、P111',[['候选池','8 条固定提议','逐请求几何判定','记录全部失败'],['结构去重','原胞与尺度处理','双向结构匹配','池内代表类'],['集合选择','按质量选锚点','优先增大最近距离','不足按质量补齐']])
flows('23','I11 的三项执行调整','5.5','i11-factorial 与 W49-A',[['共享预载','预载选择依赖','服务间共享准备','减少重复初始化'],['目标专用','选择所需能量输出','仅求形成能','核对代理输出'],['依赖裁剪','历史校准记录','求阶段依赖集合','执行固定导入策略']])
z=data('system');f,a=panel(9,3.6);xx=np.arange(12)
for k,m,n,clr in [('fixed','o','固定共享',blue),('six','s','六候选',red),('auto','^','集成优化',teal)]:
 a.scatter(xx,z[k+'_rate'],s=48,color=clr,marker=m,label=n)
a.axvline(5.5,color='#AAB6BF',ls='--');a.set_xticks(xx,z.group);a.set_ylabel('合理唯一 CIF / 分钟');a.legend(ncol=3,loc='lower center',bbox_to_anchor=(.5,1));a.set_ylim(60,148)
done(f,'24','I11 两轮正式验收的逐组吞吐','5.6','system.csv，固定版每组成 3 提议，后两者为 6 提议')
o=json.load(open(D/'example.json'));L=np.array(o['lattice']['matrix']);p=np.array([u['abc'] for u in o['sites']])%1;species=np.array([u['species'][0]['element'] for u in o['sites']]);f,axs=plt.subplots(1,2,figsize=(8,4),layout='constrained')
for i,a in enumerate(axs):
 x,y=(0,1) if not i else (0,2)
 for w in itertools.product([0,1],repeat=3):
  for j in range(3):
   b=np.array(w)
   if not b[j]:
    corners=np.stack([b,b+np.eye(3)[j]])@L;a.plot(corners[:,x],corners[:,y],color='#A6B9C4',lw=1,zorder=0)
 for k,color in zip(sorted(set(species)),c):
  a.scatter(*(p[species==k]@L)[:,[x,y]].T,s=103,c=color,label=k,marker={'Sc':'o','Pt':'s','Ge':'^'}[k],edgecolor='white',lw=.72)
 a.set_aspect('equal');a.set_xlabel('x（Å）');a.set_ylabel(('y' if not i else 'z')+'（Å）');a.margins(.18)
 for j in [0,16,17,14,8]:
  xy=(p[j]@L)[[x,y]]
  offsets={0:(-10,16),16:(15,-15),14:(-20,16),8:(18,15),17:(16,-13)} if i else {0:(-10,16),16:(16,11),14:(12,15),8:(9,12),17:(16,-13)}
  a.annotate(str(j),xy,xytext=offsets[j],ha='center',va='center',textcoords='offset points',fontsize=11,weight='bold',arrowprops=dict(arrowstyle='-',lw=.9,shrinkB=4,color=gray))
 if not i:a.legend(loc='lower center',bbox_to_anchor=(.5,1),ncol=3)
done(f,'25','新机实际 ScGePt 结构的两个笛卡尔投影','5.8','example.json、CIF 及请求标识，分数坐标按单位晶胞取模，边框为晶胞，无虚构键')
