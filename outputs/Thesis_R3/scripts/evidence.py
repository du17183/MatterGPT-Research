import os,csv,hashlib,shutil,subprocess,re,json
from pathlib import Path as P
R,T,B,D,X,A,E,UP=[P(os.environ[k]) for k in 'RTBDXAE']+[P(os.environ['UP'])]
L=R/'outputs/B3_Rescue_20261222';W=next(E.glob('innovation2-*-wave47'))/'src'
def inp(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def write(p,cols,items):
 with open(p,'w',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(cols.split());w.writerows(items)
def auditfile(f):
 z=''
 if f.is_relative_to(X):z=subprocess.check_output(['git','-C',str(X),'log','-1','--format=%h','--',str(f.relative_to(X))],text=True).strip()
 return [str(f.relative_to(R)),hashlib.sha256(f.read_bytes()).hexdigest(),z or '不在归档Git历史或未跟踪',len(f.read_bytes())]
K=next(A.glob('P401_*'));J=next(A.glob('P348_*'))
st=[UP/'src/slices/core.py',J/'src/derivatives.py',J/'src/batch_reduce.c',K/'src/kernel.py',K/'src/objective_budget_validated.py',next(K.glob('P403*/P403_Budget_Controller.py')),next(A.glob('P30*/src/mask30.py')),T/'src/c2_replay.py',D/'src/bench.py',D/'src/minimal.py']+[W/(k+'.py') for k in ['variants47','runtime44','worker_strict46','matched47','driver46','resident45','compare45']]
write('results/Code_Lineage.csv','项目内相对路径 SHA256 归档最近提交 字节',[auditfile(f) for f in st])
for f,name in [(T/'raw/context/P406_Paired_Effects.csv','p406_effects'),(D/'results/effects.csv','phase2_effects'),(D/'results/fixed_identity.csv','fixed_identity'),(D/'results/solver_identity.csv','solver_identity'),(D/'results/TRF_audit.csv','TRF_audit'),(D/'results/overlap.csv','overlap'),(D/'results/budgets.csv','budgets'),(D/'results/C2_effects.csv','C2_effects'),(D/'results/C2_first.csv','C2_first'),(D/'results/C2_target.csv','C2_target'),(B/'B3_04_Paired_Statistics.csv','paired_stats'),(L/'results/new_effects.csv','new_effects'),(L/'results/new_check.csv','new_check'),(T/'Thesis_04_C2_Reproduction.csv','migration576')]:
 shutil.copyfile(f,'results/'+name+'.csv')
out=[]
for x in inp('results/p406_effects.csv'):
 if x['reference'].endswith('_serial') and x['stratum']=='all' and x['candidate'].endswith('_original') and x['metric'] in ['end_s','stage2_s']:
  pairs=[r for r in inp('results/overlap.csv') if r['protocol']==x['protocol']]
  a,b=[sum(float(i[arm+'_seconds']) for i in pairs) if x['metric']=='end_s' else '' for arm in ['serial','b3']]
  out.append(['P406',x['protocol'],'D01','原保序',x['metric'],x['n'],a,b,*[float(x[k])*100 for k in ('effect','lo','hi')],'58含7族，51可解，51/51轨迹与CIF','p406_effects'])
for x in inp('results/paired_stats.csv'):
 if x['band']!='all' or x['stage'] not in ('W46','W47','new','fixed','matched'):continue
 out.append([x[k] for k in 'stage protocol base test metric n base_total test_total effect_pct lo hi'.split()]+[dict(W46='84组成×3轮，A1常驻进程与A5复用版两协议各252次一致，A3对A5只换复用',W47='复用W46组成，原生B/N/R同轨迹84/50/0，字节84/52/7，结构84/82/81',new='新12组成，T和B，144次摘要、72对CIF一致',fixed='同点几何，不是完整重构',matched='共同几何，局部干预')[x['stage']],'paired_stats'])
for x in inp('results/phase2_effects.csv'):
 if x['subset']=='all' and x['source'] in ('solver','minimal'):
  out.append(['Phase2_'+x['source']+'_'+x['panel'],*[x[k] for k in 'protocol control treatment metric n base test pct low high'.split()],'只计求解，未产新CIF','phase2_effects'])
for x in inp('results/new_effects.csv'):
 if x['band']=='all' and x['panel']=='N18':
  out.append(['N18',*[x[k] for k in 'protocol ref test metric n ref_s test_s'.split()],*[100*float(x[k]) for k in ('gain','low','high')],'后续重算新面板，QY含度量向量化','new_effects'])
for x in inp('results/TRF_audit.csv'):out.append(['TRF87','扣共同探针','B','信赖域含回退','end_s',x['total'],*[x[k] for k in 'B trf pct lo hi'.split()],'8回退，73共同合理，69同时满足两类差异要求','TRF_audit'])
write('04_B3_Final_Experiment_Table.csv','实验 协议 对照 试验 指标 样本数 参照量 试验量 降幅百分比 下限95 上限95 范围 results内来源表',out)
a=[['原始 SLICES','D','图和初值→几何解','内置求导配置','优化器内部','单点几何','无专用批','原脚本','原循环','优化器','原生','依具体求导','单点','未作共同计时','未按同一参照判定']]
def arm(k,rel,g,pow,red,cap,t,v,m='批量 b',array='O(bA+d)',steps='边界修正后按坐标写行'):
 a.append([k,rel,'x与图→F及梯度','单边两点，实际位移',steps,g,m,pow,red,'按坐标索引',cap,'O((d+1)A)',array,t,v])
arm('D01','D/项目参考','标量树路径','参考','正序','两协议','178.304/170.936秒','参照','逐列','O(A+d)','单点扰动')
arm('SciPy workers','D+标量参照','标量进程','参考','正序','原生或父端预约','44.345/43.789秒','各252/252','有序 map','每工作进程O(A+d)另计队列','SciPy或通用整组')
arm('NumPy N','A 共用几何','周期弧与内积批量','数组平方与幂','前置零按行累积','两协议','58例降8.48/6.82%','23/51及50/84')
arm('保序 B3','项目内源实现','周期弧与内积批量','参照幂和分支','有序C','两协议','58例降7.05/5.14%','51/51及84/84')
arm('反序 R','A 共享几何','同批几何','参照幂','反向C','两协议','58例降8.80/5.81%','原生0/84')
arm('SciPy 同核 T','A+D','复用保序几何','调用保序核','有序C','两协议','新12例6.833/6.953秒','同协议全部一致','向量化 map',steps='SciPy或通用整组')
arm('Q','A几何+B替换+D算术','沿用N','只换残差平方','按行累积','两协议','84例求解3.191/3.210秒','96例摘要一致，未写CIF')
arm('F','A几何+B替换+D算术','沿用N','平方和十二次幂都换','按行累积','两协议','见phase2_effects','同点差0')
arm('QY','B+D','进一步向量化度量','强化幂路径','按行累积','两协议','18例10.285/10.186秒','后续面板与B一致')
write('03_B3_Algorithm_Difference.csv','实现 继承类别 输入输出 有限差分 扰动点 图几何 批量方式 单点算术 浮点归约 梯度回填 预算 时间 空间 性能 轨迹',a)
r=inp(T/'Thesis_07_Master_Evidence_Table.csv')
supp=[]
for e in inp('results/factorial.csv'):
 supp.append(['3.11','新四臂','C','历史12目标','9301–9303','1152026 配对重抽','共同字段文法','results/ablation_requests.csv','scripts/component_stats.py',e['metric']+' '+e['contrast'],'12×24/臂',e['effect'],e['lo']+' 至 '+e['hi'],'距离为原单位，其余为百分点，非独立持出'])
for a in out:
 supp.append(['4.10–4.14',a[0],'A','各面板见实验表','固定输入',a[1],a[3]+' 相对 '+a[2],'results/'+a[-1]+'.csv','scripts/evidence.py',a[4]+' 降幅%',a[5],a[8],str(a[9])+' 至 '+str(a[10]),a[-2]])
for a in [['3.10','原生有效净增与合理净增','3072','855 / 635','flow','count','按配对转移，非同一交付层'],['5.8','双向匹配','391','298','Cross_391','cross_device','仅双方合理'],['5.8','双失晶格/单向失晶格/均入位置','93','77/4/12','Cross_391','cross_device','匹配阶段而非硬件因果']]:
 supp.append([a[0],'配对补查','B','历史配对','9301–9303','原请求','逐请求','results/'+a[4]+'.csv','scripts/'+a[5]+'.py',a[1],a[2],a[3],'描述',a[6]])
out2=[list(v.values()) for v in r]+[['R3-%03d'%(i+1)]+q for i,q in enumerate(supp)]
for a in inp('results/conditional.csv'):
 out2.append(['R3-P-'+a['field'],'3.13','P116','B','两侧可评价子集','9301–9303','按目标配对','C2 对 C0','results/conditional.csv','scripts/count.py',a['field'],a['targets']+'目标/'+a['pairs']+'池对',a['change'],a['original_lo']+' 至 '+a['original_hi'],'区间来自封存effects.json，非全池'])
assert all(len(a)==15 for a in out2)
write('Master_Evidence_Table.csv',' '.join(r[0]),out2)
mapc=['','1 2 3 4 5 6','1–2.2 3 4–2.5 6 7及4.2 8 7 9 10','1–3.2 3–3.4 5–3.7 5–3.6 6 6–3.8 7 7–3.8 9 11 10及3.12 13–3.14','2–4.3 4 7 5 6–4.7 8 8 8 9 9 10–4.13 13–4.14 15','1 2 2–5.3 6及附录A 4 6 4 5–5.6 7–5.9 10','1 2 2 1 3 4']
a=[]
for x in inp(next(T.glob('Thesis_06*.csv'))):
 old,loc,keep,rev,add,why,evi,_=list(x.values());v=re.match('([1-6])\\.(\\d+)',old)
 if v:
  i,j=map(int,v.groups());loc=str(i)+'.'+mapc[i].split()[j-1]
  add=['','连续生成及向量化回调','同点误差分解','同文法四臂与配对转移','Q、QY、同核及信赖域','迁移差异、负吞吐与强对照','计算保真与材料质量分离'][i]
  evi=['','09_Reference_Verification.csv','正文公式','results/factorial.csv、flow.csv','04_B3_Final_Experiment_Table.csv','results/paired_pools.csv、主证据表','两章证据合并解读'][i]
  rev='按新章节重写，区分观测层次'
 else:
  if old=='参考文献':keep='31 条既有公开来源';add='12 条新增，项目标签退出';why='保留来源审计';rev='按出现次序排列'
  if '声明' in old:add='无虚构签名';why='身份仍待本人填写'
 a.append([old,loc,keep,rev,add,why,evi])
write('R2_to_R3_Section_Mapping.csv','旧章节 R3实际位置 保留内容 变更 新增 限制 证据',a)
print('rows',len(out),len(r),len(out2),len(a))

