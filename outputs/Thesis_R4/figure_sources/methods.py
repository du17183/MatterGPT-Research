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
canvas(4.35)
for j,(head,cap,label) in enumerate([('已知条件','原子声明  ·  晶系  ·  形成能','固定目标与抽样次数'),('第三章','端点编号范围  +  节点覆盖与剩余长度','一次请求得到合理结构的概率'),('第四章','扰动点并行求值  +  点内保序与梯度回填','同一输入的轨迹与计算时间'),('第五章','三维匹配  ·  属性评价  ·  结构集合选择','单位时间获得的合理唯一结构数')]):
 y=3.85-j*1.11;i=[3,1,0,3][j]
 tx(.03,y,head,[gray,teal,blue,gray][j],12,'left',True);box(3.16,y,4.07,.68,cap,i,12);tx(5.62,y,label,blue,12,'left')
 if j!=3:
  arrow(3.16,y-.36,3.16,y-.75)
  tx(3.36,y-.55,['条件概率','周期边序列','晶体结构文件'][j],gray,10,'left')
 a.plot([5.39,5.39],[y-.28,y+.28],lw=2,color=[gray,teal,blue,gray][j])
finish('route')
canvas(3.63)
for y,label,cond,i in [(2.94,'性质分支','形成能投影',1),(.68,'晶系分支','晶系投影',0)]:
 tx(1.1,y+.46,label,[blue,teal][i],12,b=True)
 box(1.1,y,1.85,.54,cond,i)
 arrow(2.05,y,2.74,y)
 box(3.81,y,2,.97,'8 层因果注意力块\n8 个头，宽度 512',i)
 arrow(4.85,y,5.45,y);a.plot([5.45,5.45],[y,1.8],lw=1.2,c=gray)
 a.plot([2.42,2.42],[y,1.8],lw=1.2,c=gray)
box(1.1,1.8,1.85,.66,'词元与位置嵌入',3)
arrow(2.05,1.8,2.42,1.8)
tx(3.9,1.8,'各分支在序列前插入条件向量',gray,10.2)
arrow(5.45,1.8,5.81,1.8)
box(6.55,1.8,1.36,1.47,'特征拼接\n线性映射\n层归一化',3)
arrow(7.29,1.8,7.71,1.8);box(8.35,1.8,1.13,.91,'183 维\n词表分数',2)
finish('01')
canvas(3.8)
hd=[(.32,'边'),(1.32,'首端点'),(2.55,'次端点'),(3.81,'平移词'),(6.1,'提交后的覆盖集合'),(8.33,'已覆盖')]
for x,label in hd:tx(x,3.51,label,gray,12,b=True)
seen=set()
for i in range(4):
 y=2.86-.68*i
 tx(.32,y,str(i+1))
 u,w,t=v['case']['start'][3*i:3*i+3];seen.update((int(u),int(w)))
 for x,word,k in [(1.32,u,3),(2.55,w,0),(3.81,t,1)]: box(x,y,.86,.48,word,k,14)
 for x in [1.81,3.04,4.31]:arrow(x,y,x+.24,y)
 tx(6.12,y,'{ '+', '.join(map(str,sorted(seen)))+' }',blue,12.5)
 box(8.33,y,.99,.48,str(len(seen))+' / 18',1)
tx(.11,.17,'编号从 0 开始。首行的 0 来自提示，每条边只有读入平移词后才更新覆盖状态。',gray,11,'left')
finish('tokens')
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
 box(8.21,y,1.22,.61,'$g_{'+k+'}$',0,15)
 for x,z in [(1.82,2.24),(4.42,4.75),(6.95,7.54)]:arrow(x,y,z,y)
tx(2.42,.24,'沿行维度成批执行，逐行保存计算结果',teal,11.8)
tx(6.74,.24,'分子减去基点值，分母取实际位移',red,11.8)
finish('12_13')

