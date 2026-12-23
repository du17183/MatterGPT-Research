"""Vector illustrations. Coordinates are diagram units, not measured data."""
from common import *
from matplotlib.patches import Rectangle,Circle,Polygon
import csv
ice='#e4edf2';wash='#d8ece7';peach='#f9e9db';rule='#a9bbc5';wh='white'
def page(h):
 global f,a
 f=plt.figure(figsize=(12,h));a=f.add_axes([0,0,1,1]);a.set(xlim=(0,12),ylim=(h,0));a.axis('off')
def txt(x,y,s,sz=18,col=blue,ha='center',**kw):
 a.text(x,y,s,ha=ha,va='center',size=sz,color=col,**kw)
def box(x,y,w,h,fill=ice,edge='none',lw=1.25):
 a.add_patch(Rectangle((x,y),w,h,fc=fill,ec=edge,lw=lw))
def dot(x,y,r=.14,fill=blue,edge='none'):
 a.add_patch(Circle((x,y),r,fc=fill,ec=edge,lw=1.7))
def ln(x,y,u,v,col=rule,lw=1.35,ls='-'):
 a.plot([x,u],[y,v],color=col,lw=lw,ls=ls,solid_capstyle='round')
def arr(x,y,u,v,col=blue,lw=1.8,sty='-'):
 a.annotate('',(u,v),(x,y),arrowprops=dict(arrowstyle='-|>',mutation_scale=17,color=col,shrinkA=0,shrinkB=0,lw=lw,linestyle=sty))
def cells(x,y,vs,w=.47,h=.45,fc=ice,sz=17):
 for i,q in enumerate(vs):
  bg=fc if type(fc)==str else fc[i];box(x+i*w,y,w-.022,h,bg);txt(x+(i+.5)*w,y+h/2,q,sz,wh if bg in [blue,teal,red] else blue)
def grid(x,y,n,m,w=.23,col=blue,typ=0):
 for i in range(n):
  for j in range(m):
   z=[(i==j),j<=i,i==0,j<(m/2)][typ]
   box(x+j*w,y+i*w,w-.018,w-.018,col if z else ice)
def title(x,y,s,col=blue):
 txt(x,y,s,19,col)
def finish(key):done(f,key,'','','')
# 1.1. Read the discrete and continuous stages left to right.
page(5.65)
for x,t in zip([1.44,5.98,10.49],['参考结构与属性','端点引用与覆盖约束','周期图']):
 title(x,.29,t)
for i,t in enumerate(['空间群与原子声明','晶系、目标形成能']):txt(1.45,1.05+i*.54,t,17)
arr(2.94,1.34,3.95,1.34);txt(3.43,.99,'提示',15,gray)
cells(4.13,.78,['0','16','ooo','0','17','oo+'],.62,.51,[ice,ice,wash]*2)
txt(6,1.75,'逐边提交端点与平移标签',17)
arr(8.01,1.34,9.05,1.34);txt(8.52,.96,'序列',15,gray)
for x,y,v in [(11.12,.91,'16'),(11.12,1.83,'17')]:
 ln(9.94,1.36+(y-1.36)*.16,x-.22,y+(1.36-y)*.16,teal,2.2);dot(x,y,.233,teal);txt(x,y,v,16,wh)
dot(9.73,1.36,.23);txt(9.73,1.36,'0',16,wh)
txt(10.35,.83,'ooo',15);txt(10.34,1.92,'oo+',15)
ln(10.47,2.14,10.47,2.55);ln(10.47,2.55,7.3,2.55);ln(4.68,2.55,1.44,2.55);arr(1.44,2.55,1.44,3.18)
box(4.67,2.29,2.65,.53,wh);txt(6,2.54,'周期边与原子类型',16,gray)
for x,t in zip([1.44,5.98,10.49],['几何参数化','保序批量有限差分','三维评价与选择']):title(x,3.51,t)
txt(1.43,4.35,'晶格度量与弧向量',17);txt(1.43,4.97,'初始参数 x',17)
arr(2.94,4.65,3.95,4.65);txt(3.43,4.27,'扰动',15,gray)
grid(4.13,4.09,4,4,.28,teal);arr(5.42,4.65,5.98,4.65)
txt(6.99,4.36,'逐行归约',17);txt(6.99,4.97,'回填梯度',17)
arr(8.01,4.65,9.05,4.65);txt(8.53,4.27,'晶体',15,gray)
txt(10.56,4.35,'几何、匹配与属性',17);txt(10.55,4.97,'输出候选结构集',17)
finish('route')
# 2.1. Model.forward: branch-specific condition at position zero.
page(6.42)
txt(.15,.33,'序列输入',19,blue,'left')
txt(2.59,.33,r'$b\times l$',19);arr(3.18,.34,3.94,.34)
txt(6.45,.33,'词元嵌入  +  位置嵌入  +  类型 1',18);arr(8.83,.34,9.55,.34)
txt(10.78,.33,r'$b\times l\times512$',20)
ln(10.78,.63,10.78,.88);ln(10.78,.88,3.84,.88);dot(5.06,.88,.045,gray)
for k,(y,tag,mat,col,sub) in enumerate([(2.02,'形成能',r'$1\rightarrow512$',teal,0),(3.81,'晶系',r'$7\rightarrow512$',blue,2)]):
 txt(.12,y-.25,tag+'投影',17,col,'left');txt(.97,y+.21,mat,19,col)
 arr(1.95,y,2.43,y,col);txt(2.76,y-.49,'类型 '+str(sub),15,col)
 box(2.58,y-.28,.38,.56,col)
 for j in range(4):box(3.01+j*.42,y-.28,.38,.56,ice)
 arr(4.81,y,5.39,y)
 grid(5.59,y-.54,5,5,.222,col,1)
 txt(7.88,y-.24,'因果块 × 8',17,col);txt(7.88,y+.23,'每层 8 头',16,gray)
 arr(8.99,y,9.42,y,col);grid(9.59,y-.55,5,5,.22,col,2)
 ln(10.77,y,11.39,y,col);ln(11.39,y,11.39,2.91,col)
arr(3.84,.88,3.84,1.61,gray,1.65,'--')
ln(5.06,.88,5.06,1.9,gray,1.65,'--');ln(5.06,2.14,5.06,2.91,gray,1.65,'--');ln(5.06,2.91,3.84,2.91,gray,1.65,'--');arr(3.84,2.91,3.84,3.42,gray,1.65,'--')
txt(3.47,4.77,r'$b\times(l+1)\times512$',19)
txt(7.24,4.77,'两路参数独立',16,gray)
dot(11.39,2.91,.23,wh,blue);txt(11.39,2.89,r'$\Vert$',19)
txt(10.21,2.91,'特征拼接',16)
ln(11.64,2.91,11.93,2.91);ln(11.93,2.91,11.93,5.79);arr(11.93,5.79,11.53,5.79)
grid(10.21,5.27,5,6,.21,teal,3)
for i in range(5):
 for j in range(3):box(10.21+(3+j)*.21,5.27+i*.21,.19,.19,blue)
arr(10.05,5.79,9.43,5.79);txt(8.08,5.54,'线性融合与层归一化',16);txt(8.08,6.02,r'$1024\rightarrow512$',20)
arr(6.67,5.79,6.17,5.79);txt(4.9,5.55,'词表投影',17);txt(4.9,6.02,r'$512\rightarrow183$',20)
arr(3.77,5.79,2.99,5.79);txt(1.45,5.55,'去掉条件位的分数',17);txt(1.45,6.02,r'$b\times l\times183$',20)
finish('01')
# 3.1. No invented traces.
o=json.load(open(D/'paired_trace.json'))['cases']
r=o['C2']['graph_records'];base=o['C0']['graph_records'];meta=next(csv.DictReader(open(D/'ScGePt.csv')))
assert int(meta['n'])==18 and next(i for i in range(len(base)) if r[i]['edge']!=base[i]['edge'])==7
assert next(i for i,t in enumerate(base) if t['oob'])==16
page(6.48)
for x,t in [(2.10,'1–9　空间群编码'),(6.40,'10–27　原子声明'),(8.97,'28'),(10.7,'29 起　模型续写')]:title(x,.3,t)
x=.04
for word in meta['prefix'].split():
 w=.59 if len(word)==3 else .402
 cells(x,.73,[word],w,.5,ice,15);x+=w
cells(4.43,.73,[e+' × 6' for e in meta['declarations'].split()[::6]],1.31,.5,wash)
cells(8.67,.73,['0'],.61,.5,blue);cells(9.61,.73,['16','ooo','…'],.78,.5,peach)
ln(9.44,.18,9.44,1.47,red,1.6,'--')
txt(1.29,1.83,'已提交的边',17)
txt(6.82,1.67,'声明编号与覆盖位集',16,gray)
for j in range(18):txt(2.87+j*.451,2.05,str(j),15)
for i,t in enumerate(r[:4]):
 y=2.49+i*.46
 cells(.25,y-.2,t['edge'],.703,.41,ice,16)
 for j in range(18):
  x=2.87+j*.451
  if j in t['covered_after']:
   if j in t['covered_before']:dot(x,y,.106)
   else:box(x-.126,y-.126,.252,.252,teal)
  else:dot(x,y,.093,wh,rule)
 txt(11.56,y,str(len(t['covered_after']))+'/18',17)
txt(6,4.37,'空心圆为未覆盖，方块为本次新增，实心圆为此前已覆盖',16,gray)
ln(.1,4.75,11.9,4.75)
for k,(i,title1) in enumerate([(7,'第 8 条边　首次分叉'),(16,'第 17 条边　原始路径首次越界')]):
 x=.16+k*5.85
 txt(x,5.14,title1,17,blue,'left')
 for j,b in enumerate([base,r]):
  X=x+2.86*j
  txt(X,5.91,['原始','约束'][j],16,blue,'left')
  cells(X+.61,5.68,b[i]['edge'],.665,.46,[ice,(red if k and not j else wash),ice],16)
finish('tokens')

page(3.64)
txt(.15,.33,'初始状态',17,blue,'left')
for i in range(4):
 dot(1.79+.42*i,.32,.18,blue if i<2 else wh,blue)
 txt(1.79+.42*i,.32,str(i),16,wh if i<2 else blue)
txt(5.95,.33,'续写位置',17);txt(9.81,.33,'结果',17);ln(.12,.73,11.9,.73)
for i,(edge,cov,info) in enumerate([(['0','3','ooo','—'],'0，1，3','缺少节点 2'),(['2','3','ooo','EOS'],'0，1，2，3','覆盖且自然结束'),(['2','3','ooo'],'0，1，2，3','覆盖后窗口耗尽')]):
 y=1.26+.88*i
 txt(.36,y,r'$r='+str(len(edge))+'$',19,blue,'left')
 cells(4.09,y-.29,edge,.92,.58,[ice,ice,wash,teal if i else peach],18);arr(8.02,y,8.66,y)
 txt(10.32,y,info,17,teal if i==1 else red)
 # set displayed separately from the field sequence
 txt(2.48,y,'覆盖 '+cov.replace('，',','),16,blue)
finish('03_04')
page(5.4)
txt(2.40,.27,'整边边界　C = {0, 1}，r = 4',18)
txt(8.65,.27,'从首端点到自然结束',18)
ln(4.91,.08,4.91,4.55)
for i,(label,v) in enumerate([('词元',['0','1','2','3','EOS']),(r'$\rho_1$',['6','6','3','3','—']),('许可',['×','×','是','是','×'])]):
 y=.75+i*.66;txt(.54,y+.26,label,17)
 cells(1.14,y,v,.72,.52,ice if i<2 else [peach,peach,teal,teal,peach],18)
txt(2.46,3.04,'编号 4 及以上超出声明域',16,gray)
txt(2.46,3.52,'未全覆盖，屏蔽 EOS',17)
arr(2.46,3.8,2.46,4.09);txt(2.46,4.38,'温度缩放、两次截断与采样',17)
for x,t in [(5.99,'读入'),(7.49,'余量'),(9.01,'暂存'),(10.84,'已覆盖')]:txt(x,.91,t,16,gray)
for i,(q,remain,store,cv) in enumerate([('2','3','2','0，1'),('3','2','2，3','0，1'),('ooo','1','清空','0，1，2，3'),('EOS','0','结束','0，1，2，3')]):
 y=1.49+i*.82
 if i==2:box(5.25,y-.3,6.68,.60,wash)
 cells(5.52,y-.25,[q],1,.50,teal if i==2 else ice)
 txt(7.49,y,remain,18);txt(9.01,y,store,16);txt(10.87,y,cv,16)
 if i<3:arr(6,y+.27,6,y+.54,gray,1.3)
ln(.08,4.72,11.92,4.72);txt(6,5.09,'异常退出　许可集合为空，或用完窗口仍未读到 EOS，均保留失败记录',17,red)
finish('05')
page(3.7)
for x,t in [(2.51,'逐点求值'),(9.52,'跨扰动求值')]:title(x,.28,t)
for i in range(3):
 y=1.09+i*.73
 for x in [.2,6.68]:txt(x,y,'$x^{('+str(i+1)+')}$',19,blue,'left')
 arr(.83,y,1.37,y);box(1.5,y-.26,2.29,.52,ice);txt(2.65,y,'几何与归约',17);arr(3.91,y,4.51,y)
 for x in [5.02,11.62]:txt(x,y,'$f^+_'+str(i+1)+'$',20)
 arr(7.23,y,7.72,y);arr(10.83,y,11.18,y)
 box(9.54,y-.26,1.2,.52,wash);txt(10.14,y,'归约',16)
ln(5.95,.1,5.95,3.45)
box(7.84,.81,1.56,2.02,blue);txt(8.62,1.82,'批量\n几何',18,wh)
txt(2.71,3.33,'每次只接收一个扰动点',17,gray);txt(9.35,3.33,'统一索引，行间独立',17,gray)
finish('10_11')
page(5.36)
txt(1.25,.33,'固定数据',19)
for x,t in [(3.75,r'$U,\ C_0,\ M,\ L_{\rm ref}$'),(7.02,'树遍历与成对索引'),(10.4,'项序、权重与阈值')]:txt(x,.33,t,18)
ln(1.23,.85,10.54,.85)
for x in [2.44,4.81,8.85]:arr(x,.85,x,1.38,gray,1.55,'--')
for x,t in [(.65,'扰动'),(2.44,'逐行变换'),(4.81,'跨行几何'),(8.85,'行内按参考次序累加'),(11.53,'返回')]:txt(x,1.72,t,17)
box(3.55,2.09,2.58,2.3,wash)
for a1 in range(3):
 i=str(a1+1);y=2.48+a1*.75
 txt(.61,y,'$X_{'+i+'}$',19);arr(1.01,y,1.49,y)
 txt(2.42,y,'$G_'+i+',\\ Z_'+i+'$',19);arr(3.09,y,3.48,y)
 txt(4.82,y,r'$\mathcal{Q}_'+i+r',\ r^{('+i+')}$',20,teal)
 arr(6.24,y,6.64,y)
 for x,k in [(7.03,r'\phi_1'),(8.23,r'\phi_m'),(9.35,r'\psi_1'),(10.52,r'\psi_p')]:
  txt(x,y,'$'+k+'$',19)
 txt(7.63,y,'…',17);arr(8.6,y,8.95,y,teal);txt(9.93,y,'…',17)
 arr(10.92,y,11.2,y);txt(11.63,y,'$f^+_'+i+'$',20)
txt(6,4.94,'各行有独立的内积阵和距离向量，按同一索引表依次取项',17,gray)
finish('12_13')
page(5.26)
txt(.12,.36,'严格预算',17,blue,'left');txt(3.24,.36,'可用额度 ≥ 5 行',17)
arr(4.67,.36,5.28,.36);txt(6.72,.36,'预约基点和 4 个扰动',17)
arr(8.32,.36,9.01,.36);txt(9.67,.36,'单算',17);txt(10.91,.36,r'$f_0=F(x)$',19)
ln(.12,.84,11.88,.84)
for x,t in [(2.37,'按坐标构造扰动矩阵'),(5.29,'各行求值'),(8.04,'按原坐标作差商'),(11.14,'梯度')]:txt(x,1.27,t,17)
for i in range(4):
 y=2.01+i*.695;v=str(i+1)
 txt(.29,y,'$'+v+'$',18,gray)
 cells(.73,y-.306,['$'+('s' if j==i else 'x')+'_'+str(j+1)+'$' for j in range(4)],.81,.61,[teal if i==j else ice for j in range(4)],21)
 arr(4.08,y,4.51,y);txt(5.32,y,'$F(X_'+v+')$',19);arr(6.08,y,6.49,y)
 txt(8.13,y,r'$(f^+_'+v+r'-f_0)\,/\,\delta_'+v+'$',21)
 arr(9.68,y,10.41,y);cells(10.67,y-.31,[r'$g_'+v+'$'],.95,.62,wash,21)
txt(1.37,4.89,'实际位移',17,gray);txt(3.64,4.89,r'$\delta_i=\mathrm{fl}(s_i-x_i)$',19);txt(8.55,4.89,'所有扰动行返回后，统一组装梯度',17,gray)
finish('matrix')
page(3.67)
start=3.28
def xp(v):return start+(v-14985)*.16
for y,t,col in [(1.37,'严格预算',teal),(2.42,'原生停止',blue)]:
 txt(.09,y,t,18,col,'left')
 box(1.52,y-.15,1.76,.30,col)
 if y>2:box(3.28,y-.15,37*.16,.3,blue)
 else:box(3.28,y-.15,15*.16,.3,wash)
 dot(xp(14985 if y<2 else 15022),y,.104,wh,col)
 txt(10.69,y,'405 组后停止' if y<2 else '完成第 406 组',17,col)
ln(xp(15000),.83,xp(15000),2.89,red,2,'--')
for v in [14985,15000,15022]:txt(xp(v),.4,f'{v:,} 行',17,red if v==15000 else blue)
txt(4.51,1.83,'余 15 行',16,teal);txt(7.49,1.99,'超出 22 行',16,red)
txt(6,3.35,'触界附近的累计物理求值行数，每组 1 个基点与 36 个扰动点',16,gray)
finish('15')

page(3.98)
for x,t in [(1.52,'生成提议'),(4.77,'重构前分配'),(8.13,'重构槽'),(10.94,'输出')]:title(x,.3,t)
ln(.15,.72,11.9,.72)
for k,(count,bud,key,j) in enumerate([(8,8,'按请求顺序','三维选 3'),(6,3,'序列与图筛查','至多 3')]):
 y=1.45+k*1.56
 for i in range(count):dot(1.52+(i-(count-1)/2)*.316,y,.12,blue)
 arr(3.02,y,3.61,y);txt(4.77,y,key,17)
 arr(5.99,y,6.54,y)
 for i in range(bud):box(8.13+(i-(bud-1)/2)*.316-.12,y-.12,.24,.24,teal)
 arr(9.68,y,10.17,y);txt(11.03,y,j,17,blue)
 txt(1.52,y+.5,['固定池　8 条','在线　6 条'][k],16,gray)
 txt(8.13,y+.5,str(bud)+' 槽',16,gray)
ln(.15,2.31,11.9,2.31,rule,1,'--')
finish('02')
page(3.75)
txt(.14,.35,'结构匹配',18,blue,'left');txt(.14,2.07,'集合选择',18,teal,'left')
for y,col,labs in [(.38,blue,['按顺序读取','逐一双向匹配','继承或新建标签']), (2.08,teal,['质量最优锚点','最大化最近距离','不足时按序补齐'])]:
 for i,lab in enumerate(labs):
  x=3.23+i*3.49
  txt(x,y,lab,17,col);dot(x,y+.45,.073,col)
  if i>0:arr(x-3.4,y+.45,x-.12,y+.45,col)
txt(6.75,1.32,'同池合理候选按首个匹配代表归类，保留原始顺序',16,gray)
ln(.1,1.71,11.9,1.71)
txt(6.75,3.22,r'优先集要求结构合理、指纹可用且形成能误差不超过 0.35 eV/atom',16,gray)
finish('20_21_22')
# Deployment schematic: upper strip shows dependencies, lower lanes exchanges.
page(5.28)
for x,z in [(1.19,'历史校准'),(5.28,'确定各阶段导入范围'),(10.02,'进程启动前固定')]:txt(x,.35,z,18)
arr(2.29,.36,3.57,.36);arr(7.13,.36,8.44,.36)
ln(.11,.83,11.9,.83)
txt(1.27,1.29,'初始化与继承',17,gray);txt(3.99,1.29,'几何依赖预载',17)
arr(5.24,1.29,6.51,1.29,teal,1.8,'--');txt(9.06,1.29,'筛选进程继承已载入的模块',17,teal)
ln(.11,1.74,11.9,1.74)
for x,t in [(1.28,'协调进程'),(4.51,'重构进程池'),(7.55,'快速代理'),(10.75,'结构筛选')]:
 txt(x,2.15,t,18)
 ln(x,2.49,x,5.02,rule,1.2,'--')
for left,right,y,msg in [(1.28,4.51,2.94,'序列与种子'),(4.51,1.28,3.57,'结构文件或失败码'),(1.28,7.55,4.19,'候选结构与所需属性'),(7.55,10.75,4.19,'形成能结果'),(10.75,1.28,4.91,'返回结构标识与选择次序')]:
 arr(left,y,right,y,blue if left<right else teal);txt((left+right)/2,y-.215,msg,16)
finish('23')

