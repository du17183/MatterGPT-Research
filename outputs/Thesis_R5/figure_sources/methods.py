"""Run from the thesis root after phase1.py and additions.py."""
from pathlib import Path as P
exec(P('figure_sources/phase1.py').read_text().split("flows('01'")[0])
v=json.load(open('figure_data/checked.json'))
def canvas(h):
 global f,a
 f=plt.figure(figsize=(9,h));a=f.add_axes([0,0,1,1]);a.axis('off');a.set(xlim=(0,9),ylim=(0,h))
def tx(x,y,s,col=blue,sz=12,align='center',b=False):
 a.text(x,y,s,ha=align,va='center',color=col,fontsize=sz,fontweight='bold' if b else 'normal')
def box(x,y,w,h,s,i=0,size=12):
 co=[blue,teal,red,gray];fill=['#edf3f8','#e9f6f3','#fff1e9','#f5f6f8']
 a.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=0.015,rounding_size=0.035',edgecolor=co[i],facecolor=fill[i],lw=1.1))
 tx(x,y,s,co[i],size)
def arrow(x,y,z,q,co=gray):
 a.annotate('',(z,q),(x,y),arrowprops=dict(arrowstyle='-|>',color=co,lw=1.3,mutation_scale=14,shrinkA=0,shrinkB=0))
def finish(n):done(f,n,'','','')
canvas(4.42)
for x,l,r0 in [(1.45,'参考原胞','空间群编码与原子声明'),(4.5,'参考结构分类','晶系独热向量'),(7.58,'目标性质','每原子形成能')]:
 tx(x,4.16,l,gray,11.6,b=True);box(x,3.61,2.66,.54,r0,3,12)
 a.plot([x,x],[3.31,3.08],c=gray,lw=1)
a.plot([1.45,7.58],[3.08,3.08],c=gray,lw=1)
arrow(4.50,3.08,4.50,2.72)
box(4.5,2.41,4.72,.56,'双分支 Transformer 预测下一词分布',0,13)
for j,(x,h,v,w) in enumerate([(1.37,'第三章    约束解码','端点域与节点覆盖','合理结构生成率'),(4.50,'第四章    几何重构','保序批量差分','轨迹一致性与用时'),(7.64,'第五章    集合筛选','匹配、去重与选择','每分钟合理唯一结构')]):
 tx(x,1.55,h,[teal,blue,red][j],11.9,b=True)
 box(x,.98,2.50,.55,v,[1,0,2][j],12.5);tx(x,.27,w,gray,11.8)
 if j<2:arrow(x+1.32,.98,x+1.74,.98)
a.plot([2.09,1.37],[2.41,2.41],c=gray,lw=1.25);arrow(1.37,2.41,1.37,1.83)
finish('route')
canvas(4.85)
tx(.07,4.5,'共享词元序列',blue,12,'left',True)
for x,w,z,k in [(2.48,1.69,'空间群编码',1),(4.37,1.86,'有序原子声明',0),(6.09,1.35,'首端点 0',0),(7.91,1.98,'已生成的边字段',3)]:box(x,4.49,w,.53,z,k,11.7)
a.plot([.06,8.94],[3.95,3.95],c='#aac1cb',lw=.9)
for y,label,cond,i in [(2.94,'性质分支','形成能标量投影',1),(.68,'晶系分支','七维独热向量投影',0)]:
 tx(1.1,y+.46,label,[blue,teal][i],12,b=True)
 box(1.1,y,1.85,.54,cond,i)
 arrow(2.05,y,2.74,y)
 box(3.81,y,2,.97,'8 层因果注意力块\n8 个头，宽度 512',i)
 arrow(4.85,y,5.45,y);a.plot([5.45,5.45],[y,1.8],lw=1.2,c=gray)
 a.plot([2.42,2.42],[y,1.8],lw=1.2,c=gray)
box(1.1,1.8,1.85,.82,'词元、位置\n及类型嵌入',3)
arrow(2.05,1.8,2.42,1.8)
tx(3.9,1.8,'各分支在序列前插入条件向量',gray,10.2)
arrow(5.45,1.8,5.81,1.8)
box(6.55,1.8,1.36,1.47,'特征拼接\n线性映射\n层归一化',3)
arrow(7.29,1.8,7.71,1.8);box(8.35,1.8,1.13,.91,'183 维\n词表分数',2)
finish('01')
canvas(6.63)
tr=json.load(open('figure_data/paired_trace.json'))['cases']
meta=pd.read_csv('figure_data/ScGePt.csv').iloc[0]
assert meta.sg==44 and meta.prompt_len==28
for x,w,z,l,i in [(2,3.83,'第 44 号空间群   /   9 词',meta.prefix,3),(5.58,3.02,'有序声明   /   18 词','Sc × 6    Pt × 6    Ge × 6',0),(8.14,1.44,'首端点   /   1 词','0',1)]:
 tx(x,6.36,z,blue,11.6,b=True);box(x,5.89,w,.48,l,i,12.9)
a.plot([.08,8.94],[5.46,5.46],c='#aac1cb',lw=.8)
for x,label in [(.32,'边'),(1.32,'首端点'),(2.55,'次端点'),(3.81,'平移词'),(6.13,'读入平移词后的覆盖集合'),(8.33,'已覆盖')]:
 tx(x,5.12,label,gray,11.6,b=True)
for i,g in enumerate(tr['C2']['graph_records'][:4]):
 y=4.55-.61*i
 tx(.32,y,str(i+1))
 u,w,t=g['edge'];assert g['edge']==tr['C0']['graph_records'][i]['edge']
 for x,word,k in [(1.32,u,3),(2.55,w,0),(3.81,t,1)]:box(x,y,.86,.44,word,k,13.5)
 for x in [1.81,3.04,4.31]:arrow(x,y,x+.24,y)
 tx(6.12,y,'{ '+', '.join(map(str,g['covered_after']))+' }',blue,12.4)
 box(8.33,y,.99,.44,str(len(g['covered_after']))+' / 18',1)
a.plot([.06,8.91],[2.26,2.26],lw=.85,c='#a9becf')
for x,l in [(.64,'解码方式'),(2.06,'第 1 至 7 条'),(3.98,'第 8 条'),(6.08,'第 17 条'),(8.17,'最终结果')]:tx(x,1.92,l,gray,11.8,b=True)
box(2.06,.88,1.13,1.06,'完全相同',3,12)
for j,(p,l) in enumerate([('C0','原始'),('C2','约束')]):
 y=1.25-.74*j
 tx(.64,y,l,[blue,teal][j],13)
 arrow(2.72,y,3.12,y)
 box(3.98,y,1.48,.49,'  '.join(tr[p]['graph_records'][7]['edge']),j,13.4)
 tx(5,y,'…',gray,14)
 box(6.08,y,1.48,.49,'  '.join(tr[p]['graph_records'][16]['edge']),2-j,13.4)
 arrow(6.93,y,7.33,y)
 tx(8.17,y,['端点越界','合理结构'][j],[red,teal][j],13)
finish('tokens')
canvas(3.40)
tx(.04,3.10,'已声明',gray,12,'left')
for j in range(4):
 box(1.06+.52*j,3.1,.38,.39,str(j),3 if j<2 else 1,12)
tx(3.11,3.1,'已覆盖 0、1，尚缺 2、3',blue,12,'left')
tx(8.96,3.1,'编号 4 超出声明范围',red,12,'right')
a.plot([0,8.97],[2.70,2.70],lw=.8,c='#a9becf')
for j,(w,l,co) in enumerate([(['0','2','ooo'],'仍缺节点 3，余量不足',red),(['2','3','ooo','EOS'],'全覆盖并自然结束',teal),(['2','3','ooo'],'全覆盖，窗口耗尽',blue)]):
 y=2.16-.86*j
 tx(0,y,'剩余 '+('3' if j==2 else '4')+' 个位置',blue,12,'left')
 for i,z in enumerate(w):
  box(2.04+.92*i,y,.76,.52,z,2 if i==j==0 else (1 if z in ['2','3','EOS'] else 0),13)
 if not j:
  a.add_patch(plt.Rectangle((4.42,y-.265),.76,.53,lw=1.2,ls='--',ec=red,fc='#fff7f5'))
  tx(4.80,y,'空',red,11)
 if j==2:
  a.plot([4.37,4.37],[y-.34,y+.34],c=red,lw=1.4)
 arrow(5.42,y,5.87,y,co)
 tx(6.04,y,l,co,12.6,'left')
finish('03_04')
canvas(3.78)
box(.86,1.87,1.63,1.3,'组成、晶系\n与目标形成能',3)
a.plot([1.7,2,2],[1.87,1.87,2.88],lw=1.25,color=gray)
a.plot([2,2],[1.87,.9],lw=1.25,color=gray)
for j,y in enumerate([2.88,.9]):
 vals=[['生成 8 条序列','逐条重构与评价','三维筛选，选 3 份'],['生成 6 条序列','重构前分配 3 个槽','重构与三维评价']][j]
 for x,l,c0,x0 in zip([3.22,5.52,7.95],vals,[0,1 if not j else 2,2 if not j else 1],[2,4.07,6.61]):
  w={3.22:1.58,5.52:2.06,7.95:2.03}[x]
  arrow(x0,y,x-w/2-.051,y)
  box(x,y,w,.77,l,c0,11.7)
 tx(2.38,y-.67,['候选池实验    比较全部候选的重构结果，评价最终三份的差异','在线服务实验    未分配槽位的序列没有三维结果，计时至筛选完成'][j],gray,11.2,'left')
finish('02')
canvas(3.88)
for x,t in [(1.04,'求值点'),(3.33,'当前点的几何量'),(5.85,'单点内的求值次序'),(8.21,'写回位置')]:tx(x,3.61,t,gray,12,b=True)
box(3.33,2.88,2.09,.55,'共享拓扑与索引',1)
box(5.85,2.88,2.07,.55,'共享参考值与权重',1)
for x in [3.33,5.85]:arrow(x,2.55,x,2.24,teal)
for j,y in enumerate([1.88,.98]):
 k=['i','j'][j]
 box(1.04,y,1.43,.61,'$x^{('+k+')}$',0,15)
 box(3.33,y,2.05,.61,'弧、内积、坐标',0)
 box(5.85,y,2.07,.61,'逐项幂运算与累加',2)
 box(8.21,y,1.22,.61,'$f^+_{'+k+'}$',0,15)
 for x,z in [(1.82,2.24),(4.42,4.75),(6.95,7.54)]:arrow(x,y,z,y)
tx(2.42,.24,'沿行维度成批执行，逐行保存计算结果',teal,11.8)
tx(6.74,.24,'各行到齐后，按坐标统一计算差商',red,11.8)
finish('12_13')

