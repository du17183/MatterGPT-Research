"""Report only observed endpoints. Other runs stay UNKNOWN."""
from assess import *
import collections
id=str(read(B/'config/protocol.json')['batch']).zfill(2);title='Batch'+id
def write(n,s): (B/(n+'.md')).write_text('\n'.join(s)+'\n')
def batch(n,s):write(title+'_'+n,s)
def table(head,t):return ['|'+'|'.join(head)+'|','|'+'|'.join(['---']*len(head))+'|']+['|'+'|'.join(map(str,r))+'|' for r in t]
def gain(a,b):return f"{(a['rate']/b['rate']-1)*100:+.3f}%" 
def url(code):return 'https://transformer-circuits.pub/2022/in-context-learning-and-induction-heads/index.html' if code=='induction' else 'https://arxiv.org/pdf/'+code
def f(v):return f'{v:.6f}'
def who(n):return labels.get(n,n)
ideas=list(csv.reader((B/'config/ideas.tsv').open(),delimiter='\t'));assert [v[0] for v in ideas]==names
plan=read(B/'config/selected.json');rank=read(A/'scores.json');proof=read(A/'independent.json')
scr=[read(A/f'screening{i}.json') for i in range(2)]
panels=read(A/'blocks.json');eff=read(A/'effects.json')['dev'];tot=eff['totals'];v=read(A/'verified.json')
labels={'fixed':'固定共享快版','rawsix':'原六候选','six':'六候选＋历史 I11','S2':'W49 S2','mle':'中间层普通 MLE'}
b=tot['six'];mle=tot['mle'];requirements=math.ceil(1.05*max(mle['unique'],b['unique']))
eligible=[n for n,a in eff['decisions'].items() if a['go']]
verdict='开发 GO，须独立确认' if eligible else '开发 STOP'
assert all(len(panels[k])==len(tot) for k in eff['keys'])
cat=['# '+title+'　20 个主干机制','','两条 8 层条件塔共用原词表、输出投影和 C2 合法域。各方法使用独立小模块，512 维状态在原双塔最终拼接前改变。新增参数采用 192 个拟合组成和 64 个互斥验证组成，训练 24 步，使用首个端点后的词及 EOS 标签。没有在本批的 80 个组成上更新参数。仅验证论文中的子机制和本地迁移假设，不代表已证明原创性或复现整篇论文。','']
lit=['# 论文与迁移范围','','列出第一作者、arXiv 首次提交年份及原文链接。每个原型的差异和限制均单独标注。无需把来源方法本身当作论文新贡献。']
index=[];unit=[];gpu=[];cpu=[];nov=[];records=[]
for n,name,code,author,paper,mechanism,limit in ideas:
 d=B/n;u=read(A/f'{n}-cpu.json');h=read(A/f'{n}-cuda.json');r=rank[n];z=proof['screens'][n]
 assert h['readout_frozen'] and min(h['changed_layers'])<8 and h['steps']==24 and len(h['trajectory'])==24 and h['inc_error']<.0005 and h['leak']<.0002
 yr='2022' if code=='induction' else '20'+code[:2]
 reftext=f'{author}（{yr}）[{paper}]({url(code)})'
 phase='候选' if n in plan['full'] else '诊断' if n in plan['diagnostic'] else '初筛'
 if n in eligible:result='DEV_GO'
 elif phase=='候选':result='DEV_STOP'
 elif phase=='诊断':result='DIAGNOSTIC_ONLY'
 elif r['admit']:result='NOT_SELECTED'
 else:result='SCREEN_STOP'
 t=tot.get(n,{})
 def sm(k):return sum(a[n][k] for a in scr)
 rec=dict(id=n,method=name,status=result,paper=url(code),trainable=h['params'],first_layer=min(h['changed_layers']),steps=h['steps'],forward_s=h['forward_s'],backward_s=h['backward_s'],CUDA_peak_MB=h['peak_MB'],val_NLL=h['nll'],frozen_NLL=h['base'],inc_error=h['inc_error'],future_error=h['leak'],screen_draws=z['draws'],EOS=z['EOS'],native=sm('native_valid'),eligible=sm('topology_eligible'),strict_dup=sm('native_strict_graph_duplicates'),quotient_dup=z['quotient_duplicate'],routed_keys=r['routed'],changed_text=sm('changes'),changed_routed=r['change'],generated_tokens=sm('tokens'),batch_steps=sm('steps'),decode_s=sm('wall_s'),capture_s=sm('capture_s'),decode_peak_MB=max(s[n]['peak_MB'] for s in scr),valid=t.get('valid'),unique=t.get('unique'),cold_seconds=t.get('seconds'),rate=t.get('rate'),vs_same_stack=gain(t,b) if t else None)
 records.append(rec)
 note=[f'## {title}-{n}　{name}','',reftext,'',mechanism+'。'+limit+'。',f'首个实测变化在第 {rec["first_layer"]} 层。新增参数 {h["params"]}，验证 NLL {f(h["nll"])}。两套筛查带改变 {r["change"]}/48 个入槽位置上的文本。{result}。','训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。']
 cat+=note+[f'[算法]({n}/algorithm.py) · [配置]({n}/config.json) · [记录]({n}/record.json)','']
 lit+=['',f'### {n}　{reftext}',mechanism+'。'+limit+'。']
 nov.append([n,name,mechanism,limit])
 index.append([n,name,f'[实现]({n}/algorithm.py)',f'[配置]({n}/config.json)',f'[测试]({n}/test.py)',f'[结果]({n}/record.json)',result])
 cpu.append([n,u['steps'],u['params'],f(u['forward_s']),f(u['backward_s']),f(u['inc_error'])])
 unit.append([n,rec['first_layer'],f"{h['original_error']:.2e}",f"{h['inc_error']:.2e}",f"{h['leak']:.2e}",f"{min(x[2] for x in h['trajectory']):.2e}",'PASS'])
 gpu.append([n,h['params'],f(h['nll']),z['EOS'],rec['native'],rec['eligible'],rec['strict_dup'],z['quotient_duplicate'],r['routed'],rec['changed_text'],r['change'],rec['generated_tokens'],rec['batch_steps'],round(rec['decode_s'],3),round(rec['decode_peak_MB']),phase])
 save(d/'record.json',dict(result=rec,cpu=u,gpu=h,screen=[p[n] for p in scr],paired=eff['effects'].get(n),live=t or 'UNKNOWN'))
 save(d/'config.json',dict(id=title+'-'+n,method=name,citation=url(code),protocol='../config/protocol.json',checkpoint=9301,seed=61067,steps=24,lr=.0005,candidates=6,b3=3))
 (d/'README.md').write_text('\n'.join(note)+f'\n\n在独立复跑副本用 python -B {n}/test.py 或 python -B {n}/run.py cuda。所需输入见批次复现命令。\n')
 runner="from pathlib import Path\nimport sys\nsys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))\nfrom fit import main\n"
 (d/'test.py').write_text(runner+f"if __name__=='__main__':main('cpu',['{n}'])\n")
 (d/'run.py').write_text(runner+f"if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else 'cpu',['{n}'])\n")
 (d/'run.log').write_text(''.join(k+' '+line+'\n' for k in ['cpu','fit','screen0','screen1'] for line in (B/'logs'/(k+'.log')).read_text().splitlines() if line.startswith(n+' ')))
with (B/(title+'_Experiment_Results.csv')).open('w') as o:
 w=csv.DictWriter(o,fieldnames=records[0]);w.writeheader();w.writerows(records)
batch('20_Innovation_Catalog',cat);batch('Literature_Review',lit)
batch('Novelty_Comparison',['# 机制区别与风险','']+table(['ID','方法','实际接口','差异或风险'],nov))
batch('Implementation_Index',['# 实现索引','','[主干和增量路径](src/backbone.py) · [同预算拟合](src/fit.py) · [实际生成](src/screen.py) · [配对核验](src/verify.py)','','初筛失败标 SCREEN_STOP，过初筛但未赢得方向名额为 NOT_SELECTED，诊断组不可事后晋级。','']+table(['ID','名称','实现','配置','测试','记录','结果'],index))
batch('CPU_Screening',['# CPU 最小机制检查','','2 步，每步 2 个样本，最长 64 位置。秒数包含首次调用，不能直接排名。','']+table(['ID','更新','参数','前向秒','反向秒','整段对增量误差'],cpu))
batch('Unit_Test_Report',['# 因果与机制检查','','原始误差比较不加模块的共用执行路径和原权重直接调用。六条验证短序列各取 48 步，改写后 16 步核对前 32 步。首层为最早观察到差异的块输出，训练只更新新增参数。各序列轮转六次教师强制计算平均 NLL，不采样。训练按样本顺序轮转通路，实际推理按六行固定。KV 增量误差使用独立逐位置预填和 step。仅为有限样本检查。','']+table(['ID','首层','原始误差','增量误差','未来扰动','最小梯度范数','运行'],unit)+['',f'独立核对 {proof["counts"]}。','[C2 和 E3](raw/verified.json) · [划分](raw/splits_audit.json) · [逐面板](raw/proof.csv)'])
batch('GPU_Screening',['# 4090 模块与生成筛查','',f'冻结验证 NLL {f(rank["six"]["nll"])}，中段普通 MLE {f(rank["mle"]["nll"])}。同训练集、学习率、更新步数与种子，不同模块的参数量和计算量不等。初筛为 8 个 dev-a 组成 × 两带 × 六候选。C2 保持不变。严格重复依据编号边键，规范重复依据 W41 quotient。入槽图按池对三个被选中且合格的图去重。槽变是顺序对应文本差异，与三维新结构无等价关系。调度步包含条件预填、提示和展开的尾步，不含预热。显存为 PyTorch 分配峰值。','']+table(['ID','参数','NLL','EOS','原生','拓扑','严格重复','规范重复','入槽图','文本变','槽变','词','步','解码秒','峰值MB','阶段'],gpu)+['','初筛和完整开发复用 dev-a 配对带。完整计时重新生成，初筛不消耗 B3。没有进入完整实测的三维产出与耗时均 UNKNOWN。'])


summary=table(['实验','提议','计费','实际B3','合理','合理唯一','形成能','带隙','联合唯一','冷启动秒','份/分','对固定','对同底座'],[[who(n),t['proposals'],96,sum((root(g.split(':')[0],int(g[-1]),n)/f'pool_{i:03d}/draw-{j:03d}/receipt.json').exists() for g in eff['keys'] for i in range(8) for j in range(3)),t['valid'],t['unique'],t['eform'],t['gap'],t['joint'],round(t['seconds'],3),round(t['rate'],2),gain(t,tot['fixed']),gain(t,b)] for n in list(labels)+plan['full']+plan['diagnostic'] for t in [tot[n]]])
overview=['# '+title+'　开发决策','',f'**{verdict}**。{("通过开发的候选为 "+",".join(eligible)) if eligible else "没有方法通过全部开发标准"}。主干内部实现 20 项，4090 逐项训练及生成筛查，{len(plan["full"])} 项具有晋级资格，{len(plan["diagnostic"])} 项只作诊断。','',
f'16 个新组成，A、B 两个面板各配两套随机带，每次 8 组成。每臂 96 个计费槽。固定快版按历史三条配置，其余每组成固定六候选、三个槽，不补采样。{len(tot)*4} 次真实冷启动。跨种子按请求累加，不表示全局去重新材料。','']+summary+['',
f'与历史 I11 同底座原六候选和普通 MLE 同时比较，至少交付 {requirements} 份。实际放行还要求逐块数量不退、合理数与属性护栏、质量线保速和额外 5% 吞吐线。正式仍要求六组逐一严格超过固定版 10%。','']
for n in plan['full']+plan['diagnostic']:
 t=tot[n]
 word='仅诊断，不可事后晋级' if n not in plan['full'] else '未过项目为 '+'、'.join(dict(quantity='交付数量',quality='质量护栏',rate='吞吐',paired='逐块数量',retention='保速')[k] for k,vv in eff['decisions'][n]['gates'].items() if not vv)
 overview.append(f'- {n} 交付 {t["unique"]} 份，相对同底座 {gain(t,b)}。{word}。')
overview+=['','未进 B3 的方法，三维交付为 UNKNOWN。旧 I11 继续作为系统优化。C2、B3、E3、D4、原权重与 R2 保留。R3 暂缓。','',
'[实测表](Batch'+id+'_Experiment_Results.csv) · [消融](Batch'+id+'_Ablation_Report.md) · [实现](Batch'+id+'_Implementation_Index.md) · [原始论文](Batch'+id+'_Literature_Review.md) · [复现](Batch'+id+'_Reproduction_Commands.md)']
if not eligible:overview+=['','独立确认和正式六组均为 NOT_RUN。未使用预留样本训练或筛选。']
batch('GO_STOP_Decision',overview)
ab=['# '+title+'　配对和消融','','仅切换一种中间机制，冻结 C2 及物理链。以 W48 auto 六候选为净增量分母。固定版、原六候选、W49 S2 和普通中间层 MLE 均为额外对照。每项更新步数一致，参数量不同。以历史 runtime.start 到末份 D4 delivered 计时，吞吐取 60 × 总合理唯一数 / 总时长。命中以全部计费槽为分母，联合命中按 E3 类计。','']+summary+['','## 各块数量及每分钟交付','']
ab+=table(['组','种子起点']+[who(n) for n in tot],[[key,rosters()[key.split(':')[0]]['seeds'][int(key[-1])]]+[f"{panels[key][n]['unique']} / {panels[key][n]['rate']:.2f}" for n in tot] for key in eff['keys']])
ab+=['','## 同底座对照与结构替换','','按全部四个配对面板带放回枚举 256 次，报告比值重抽样中间 95%。只有两个独立组成块，区间限于样本描述，不据此宣称总体显著。新增和流失为冻结三维匹配，可能同时存在。','']
ab+=table(['ID','净变化','更快面板','敏感区间','新增','流失','未知方向数','同组成距离','满额/32'],[[n,gain(t,b),e['wins'],' 至 '.join(f'{x:+.2f}%' for x in e['resampling95']),v[n]['six_novel'],v[n]['six_lost'],v[n]['six_novel_unknown']+v[n]['six_lost_unknown'],round(v[n]['distance'] or 0,5),t['full']] for n,t in tot.items() if n!='six' for e in [eff['effects'][n]['six']]])
ab+=['','## 成本','','B3 并发槽秒不能与其他阶段直接相加。步数含预填和图展开，未统计预热为新增候选。','']+table(['方法','生成词','调度步','解码秒','图捕获秒','B3 槽秒','图重复'],[[who(n),t['tok'],t['steps'],round(t['gen'],3),round(t['capture'],3),round(t['b3'],3),v[n]['graph_duplicates']] for n,t in tot.items()])+['','[逐组成](raw/per_target.csv) · [配对](raw/performance.csv) · [结构核对](raw/verified.json) · [完整效应](raw/effects.json)']
batch('Ablation_Report',ab)
write('Innovation2_Continuous_Research_Report',[f'# 创新点二研究进展　{title}','',f'此前 {20*(int(id)-1)} 项保留，本批新增 20 个独立原型，累计 {20*int(id)} 个编号。旧 I11 维持系统优化定位。编号仅记录已实现的机制，未通过正式验收不得作为论文创新点。','']+overview[2:])

