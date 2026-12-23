import os
os.environ['SOURCE_DATE_EPOCH']='1797926400'
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from itertools import groupby
from pathlib import Path
import pandas as pd
base=Path('output/pdf');base.mkdir(parents=True,exist_ok=True)
for nm,path in [('CN','droid/DroidSansFallbackFull'),('EN','dejavu/DejaVuSans'),('EB','dejavu/DejaVuSans-Bold')]:
    pm.registerFont(TTFont(nm,'/usr/share/fonts/truetype/'+path+'.ttf'))
W,H=A4;c=canvas.Canvas(str(base/'Phase2_review.pdf'),pagesize=A4,invariant=1)
c.setTitle('材料逆向生成研究 | 双方法证据与模拟盲审');c.setAuthor('Thesis Phase 2');c.setSubject('2026-12-22');c.setCreator('Phase 2 review')
navy='#152B42';teal='#006F68';blue='#285988';rust='#A24323';muted='#495F71';line='#CCD9DE';tint='#F1F6F7'
M=43;maxw=W-2*M;cn=pm.getFont('CN').face.charToGlyph
def font(t,b=False):return 'CN' if ord(t) in cn else 'EB' if b else 'EN'
def width(s,sz,b=False):return sum(pm.stringWidth(t,font(t,b),sz) for t in s)
def text(x,y,s,sz=10.5,cl=navy,b=False,align='left'):
    if align=='right':x-=width(s,sz,b)
    if align=='center':x-=width(s,sz,b)/2
    assert x+width(s,sz,b)<=W-23,(s,width(s,sz,b))
    for fn,tt in groupby(s,key=lambda t:font(t,b)):
        st=''.join(tt);assert all(ord(j) in pm.getFont(fn).face.charToGlyph for j in st),st
        c.setFillColor(HexColor(cl));c.setFont(fn,sz);c.drawString(x,H-y,st)
        if b and fn=='CN':c.drawString(x+.26,H-y,st)
        x+=pm.stringWidth(st,fn,sz)
def box(x,y,w,h,color=tint):
    c.setFillColor(HexColor(color));c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def rule(y):box(M,y,maxw,.65,line)
def para(y,s,sz=10.5,x=M,w=maxw,cl=navy,gap=17):
    import re
    row=''
    for a in re.findall(r'[a-zA-Z0-9.,+%/-]+|.',s):
        if width(row+a,sz)>w and a not in '。，、！？）]”':
            text(x,y,row.strip(),sz,cl);y+=gap;row=''
        row+=a
    if row:text(x,y,row.strip(),sz,cl)
    return y
def head(i,topic,title,subtitle):
    box(M,33,24,3,teal);text(M+32,39,'THESIS  /  PHASE 2',9,teal,True)
    text(W-M,39,'材料逆向生成研究    /    '+topic,9,muted,False,'right')
    text(M,83,title,21,navy,True)
    assert para(110,subtitle,11,cl=muted,gap=18)<138
    rule(783);text(M,805,'2026.12.22     研究内部复核     /     模拟意见，未经正式评审',8.6,muted);text(W-M,805,str(i)+'    /    4',9,teal,True,'right')
def sub(y,s):text(M,y,s,13.5,teal,True)
def tab(y,widths,rows,sz=10,h=28):
    assert sum(widths)<maxw+2
    for i,row in enumerate(rows):
        box(M,y,maxw,h,navy if i==0 else tint if i%2 else '#FFFFFF');xx=M
        for j,(w,st) in enumerate(zip(widths,row,strict=True)):
            assert width(st,sz,i==0)<=w-8,(st,width(st,sz),w)
            text(xx+(7 if j==0 else w-7),y+h*.5+sz*.33,st,sz,'#FFFFFF' if i==0 else navy,i==0,'left' if j==0 else 'right')
            xx+=w
        y+=h
    rule(y)
def call(y,s,desc,h=74,accent=teal):
    box(M,y,maxw,h);box(M,y,3,h,accent)
    text(M+13,y+21,s,11.5,accent,True)
    assert para(y+41,desc,10.3,M+13,maxw-25,gap=16)<y+h-5
def foot(y,s):assert para(y,s,8.6,cl=muted,gap=13)<779
head(1,'定题裁决','建议保留两章，收窄第二项主张','C2 的生成收益经复核成立。B3 有应用价值，普通向量化也能复现参考求解路径。')
call(148,'模拟盲审意见    /    大修后复审','可按“一项约束解码算法 + 一项可复现数值计算应用改进”向导师定题。若要求两项均为独立原创算法，第二项目前证据不足。',78,rust)
sub(260,'三项结论分别能说到哪里')
for j,(k,n,s) in enumerate([('01','C2    生成质量','128 个外部目标中，106 个合理 CIF 数增加，22 个持平。每臂 3,072 条，合理率由 69.34% 升至 90.01%。作用范围为固定组成与晶系、形成能条件。'),('02','B3    保序求值','只替换 NumPy 残差平方，保留顺序累加及批几何，即复现全部所测求解摘要。B3 在同一 SciPy 回调下约节省 3% 求解时间。未证完整重构优势。'),('03','系统    应用边界','允许改变求解路径时，解析雅可比 TRF 加回退在历史 87 例完整重构中快 17.37%，但双向匹配 71/73。应先说明是否必须复现指定参考轨迹。')]):
    y=291+j*84;text(M,y,k,10,blue,True);text(M+33,y,n,11.7,navy,True)
    assert para(y+21,s,10.4,M+33,maxw-36)<y+62;rule(y+63)
sub(563,'提交导师的决策问题')
para(590,'是否认可把周期几何目标的保序执行、同环境一致性检验和局部计算效率作为应用改进型第二项？如果认可，现有材料可进入改稿准备。如果要求独立的新优化原理，重复计时无法解决这个差距。')
call(656,'当前建议    /    暂停新增大规模实验','冻结 R2 和原始算法。保留历史全部裁决。分开报告已有实验、系统吞吐验收和学位创新性认定。',70)
foot(749,'证据索引    01_B3_Independent_Contribution.md    /    02_C2_Component_Audit.md    /    04_Mock_Blind_Review.md')
c.showPage()
head(2,'生成算法','C2 的主要收益来自哪里','固定权重、组成、提示和随机带。分开报告已有 CIF 的真实计数和前缀回放能确定的反事实范围。')
sub(150,'历史实测    /    3 份权重，128 个目标')
for j,(lab,n,col) in enumerate([('C0',2130,blue),('C2',2765,teal)]):
    y=172+j*35;text(M,y+13,lab,10.5,navy,True);box(M+37,y,331,16)
    box(M+37,y,331*n/3072,16,col);text(W-M,y+12,f'{n:,}   /   {100*n/3072:.2f}%',10.5,col,True,'right')
para(254,'差值为 +20.67 个百分点，按目标配对重抽的 95% 区间为 [16.93, 24.61]。640 对由失败转为成功，5 对反向变化，净增 635 份。')
sub(314,'逐项撤销    /    固定前缀的条件界')
tab(330,[156,78,74,68,133],[['撤销项','轨迹未变','必败','未知','C2 多交付数量'],['覆盖结束门','2,310','670','92','401 至 493'],['端点编号范围','2,326','179','567','74 至 641'],['覆盖前瞻预算','2,968','104','0','54'],['整边词数保留','3,061','11','0','11']],10,27)
para(491,'只保留固定编号域与字段文法，结果界与撤销覆盖结束门相同。2,310 条轨迹未变，其中 2,272 条成功。即使 92 条未知分支全部成功，也最多交付 2,364 份，低于 C2 的 2,765 份。')
para(558,'覆盖前瞻移除后 104 条在首个分叉处必然无法补齐。其中 50 条原本就失败，故净损失为 54 份。各项开关存在交互，禁止相加。',cl=muted)
call(616,'证据边界    /    条件界不等于置信区间','CPU 复放 451,799 个原始采样位置，原选词全部一致。分叉后的合法新后缀未生成，未知项按最好和最坏情况计入。未新建三维重构作业。',79)
foot(727,'覆盖抽象校验    n = 1 至 8 的 30,202 个状态，734,562 个许可阈值与独立动态规划一致。未承诺周期秩、晶格可解或材料稳定性。')
foot(763,'依据    P116 实际端点、冻结 C2 轨迹、原生校验与失败证书。详见 results/C2_effects.csv。')
c.showPage()
head(3,'数值计算','只改一个平方表达式，再比较 B3','保留批量几何和顺序累加。对照 Q 仅将残差平方改为 np.float_power(x, 2.0)。')
sub(155,'定点复核    /    相对原始 D01 的错误计数')
tab(171,[186,104,104,115],[['方法','84 例错值','12 例错值','错梯度合计'],['N   原 NumPy','70','14','74'],['只换 12 次幂','70','14','74'],['Q   只换平方','0','0','0'],['K   原 B3 批核','0','0','0']],10.1,26)
para(325,'两个面板共 133,456 个扰动目标和 3,915 个梯度。采用同一 SciPy 有序回调实际复放求解，Q 和 K 每臂 576 次均与对应协议的参考摘要一致。',cl=muted)
sub(382,'相同保真条件下，K 对 Q 的求解降时')
eff=pd.read_csv('results/effects.csv')
a=eff.query("source=='minimal' and control=='Q' and metric=='wall_s' and subset=='all'")
for j,(p,pr,name) in enumerate([('W84','native','84 例   原生'),('W84','hard','84 例   严格'),('S12','native','12 例   原生'),('S12','hard','12 例   严格')]):
    s=a[(a.panel==p)&(a.protocol==pr)].iloc[0];y=420+j*31
    scale=lambda x:161+x*58
    text(M,y+3,name,10)
    box(scale(0),y-.55,232,1.1,line);box(scale(s.low),y-1.35,scale(s.high-s.low)-161,2.7,teal)
    c.setFillColor(HexColor(navy));c.circle(scale(s.pct),H-y,4,stroke=0,fill=1)
    text(W-M,y+3,f'{s.pct:.2f}%  [{s.low:.2f}, {s.high:.2f}]',9.7,navy,True,'right')
for i in range(5):
    text(scale(i),545,str(i)+'%',8.5,muted,False,'center')
para(577,'单核、三轮配对，先按组成取中位数，再比较合计。线段为按规模分层、组成配对重抽 20,000 次的 95% 区间。两批都是既有数据，Q 为反例驱动的事后检验。',cl=muted)
call(631,'应撤回的论断','“向量化无法保序”“B3 是新优化器”“完整重构快了 3%”均缺少依据。Q 复用了批量几何，替代了专用归约代码。Q 没有新 CIF 证据。',79,rust)
foot(743,'数据    W46/W47 共用 84 个组成，专项另 12 个。原生和严格预算分别比较。完整计时见下页。')
foot(761,'检索依据    SciPy 优化教程的向量化 map 示例、NumPy 浮点幂及累计文档。原文链接见 03_Prior_Art.md。')
c.showPage()
head(4,'综合审查','完整重构收益必须单独审查','降时为 100% × (1 − 试验耗时 / 对照耗时)。每行固定评价协议，正值代表试验方法更快。不能跨行相加。')
sub(149,'冻结历史数据    /    完整 P96 墙钟降时')
tab(165,[242,79,79,109],[['试验方法及对照','原生','严格','范围'],['原 B3 对 D01 串行','7.05%','5.14%','58 组成'],['复用 B3 对常驻 workers','6.16%','4.44%','84 组成'],['复用 B3 对普通 NumPy','0.69%','0.22%','84 组成'],['只改变几何批处理','1.57%','1.79%','84 组成'],['B3 对相同核的有序回调','−0.19%','1.12%','12 组成']],9.9,26)
para(348,'最后三行区间均跨零。W46 严格预算下的 4.44% 未过此前 5% 确认线。W47 的同点几何降时 28.07% 只适用于固定函数和梯度请求。')
sub(409,'两种应用要求的结论')
para(434,'要求复现旧路径时，应报告参考一致性、同环境限制和算术反例。Q 与 K 均可复现。阶段速度仍有小幅优势，但无法独占保序能力。')
para(494,'允许换路径时，TRF 加 8 次 B3 回退在 87 个输入中少用 17.37% 时间。两臂各有 73 个合理 CIF，71 对结构匹配，70 对通过两项代理差阈值，69 对同时满足。')
sub(557,'送审前的三项修改')
for k,s in enumerate(['摘要和第四章写清串行基线、同核对照、Q 反例及更快求解器的结构差异。','第三章把整策略的真实增量与撤销单项的条件界分开，列出所有未知分支。','披露 P406、P116 的样本关联，保留跨机差异、系统吞吐下降和物理验证限制。']):
    y=588+k*34;text(M,y,'0'+str(k+1),10,teal,True);text(M+24,y,s,10.2)
call(682,'导师确认后再定稿','先确认应用改进能否承担第二项。没有证据支持继续堆叠同类计时或直接宣称两项均已获认可。',64)
foot(769,'依据    results/effects.csv、results/TRF_audit.csv、raw/p406_per_case.csv。历史处置与原验收门槛不变。')
c.showPage();c.save()

