"""Regenerate the Chinese decision dossier from saved receipts."""
from assess import *
from collections import Counter
import itertools
def doc(name,lines):
 (B/(name+'.md')).write_text('\n'.join(lines)+'\n')
def batch(name,lines):doc('Batch05_'+name,lines)
def tab(head,body):return ['|'+'|'.join(head)+'|','|'+'|'.join(['---']*len(head))+'|']+['|'+'|'.join(map(str,row))+'|' for row in body]
def f(x,p=4):return '—' if x is None else f'{x:.{p}f}'
def pct(x):return f'{x:+.2f}%'
def add(n,k):return sum(s[n][k] for s in screens)
def cite(code):return 'https://cdn.aaai.org/Workshops/1998/WS-98-05/WS98-05-007.pdf' if code=='1998' else 'https://arxiv.org/pdf/'+code
ideas=list(csv.reader((B/'config/ideas.tsv').open(),delimiter='\t'))
assert [x[0] for x in ideas]==names
plan=read(B/'config/selected.json');screens=[read(A/f'screening{k}.json') for k in [0,1]]
eff=read(A/'effects.json')['dev'];tot=eff['totals'];effects=eff['effects'];gates=eff['decisions']
assert set(gates)==set(plan['full'])=={'I11','I12'} and not any(x['go'] for x in gates.values()),'New results require a fresh decision'
verified=read(A/'verified.json');ind=read(A/'independent.json');c=ind['counts']
panels=read(A/'blocks.json');labels={'fixed':'固定共享快版','rawsix':'原六候选','six':'六候选＋历史 I11','S2':'W49 S2 强组合','mle':'普通 MLE＋历史 I11','I11':'本批 I11 按需捕获','I12':'本批 I12 地址复用'}
proof=list(csv.DictReader((A/'proof.csv').open()));perf=list(csv.DictReader((A/'performance.csv').open()))
def cnt(n,k):return sum(int(v[k]) for v in proof if v['arm']==n)
mle=read(A/'mle-cuda.json')
catalog=['# Batch05　20 个独立算法原型','', '所有实验方法固定六条提议、三个计费槽。以冻结 C2 检查每一步，未改原始主干、B3、E3、D4。候选编号仅代表研究假设，能否构成原创贡献须看独立验证。成本见[实测表](Batch05_Experiment_Results.csv)。']
lit=['# 原始论文与本轮迁移边界','','列出第一作者或双作者，年份按 arXiv 首次提交，I17 使用 AAAI 1998 Workshop 原文。按方法核对，均只实现迁移子机制。未复跑原论文数据集，也未把已有算法列为原创。']
nov=[];units=[];cpu=[];gpu=[];indices=[];results=[];risks=[];decision=[]
for n,title,area,author,code,paper,problem,method,eq,distinct,risk in ideas:
 year='1998' if code=='1998' else '20'+code[:2]
 source=f'{author}（{year}）[{paper}]({cite(code)})'
 speed=n in ('I11','I12');riskhead=n in ('I15','I16','I17')
 fit=read(A/f'{n}-cuda.json');u=read(A/f'{n}-cpu.json')
 assert fit['device'].endswith('4090') and u['device']=='CPU'
 if speed:
  flow='无训练参数。直接安装到 DeviceLoop，在合法掩码和采样口径不变下复现原序列。'
  goal='两带 Token 及全层有效 KV 一致，再以同输出完整吞吐超过开发三对照至少 5% 为目标。'
  result='开发 STOP';reason='完整吞吐相对同底座 '+pct(effects[n]['six']['gain'])+'，低于 5%。'
  test='预热污染回滚与命中' if n=='I11' else '415 个索引值逐项回放'
 elif riskhead:
  flow='W40–42 开发原六候选，使用声明和前两边词频，预测最终原生或拓扑未过。按组成拆分，只在拟合集更新，不改变路由。'
  goal='校准集平衡准确率 >60%、失败召回 ≥70%、Brier 小于拟合阳性率常数，三项缺一不干预。'
  result='预测初筛 STOP';reason='校准 Brier 高于常数。盲集结果仅展示。';test='截断前缀不变与概率范围'
  for part in ('fit','cal','blind'):
   sub=fit[part];risks.append([n,part,sub['n'],sub['pos'],sub['tp'],sub['fp'],f(sub['tp']/sub['pos']),f(sub['balanced']),f(sub['brier']),f(sub['reference'])])
 else:
  flow='W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。'
  goal='验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。'
  result='生成初筛 STOP';reason='验证 NLL '+f(fit['nll'],5)+' 高于冻结 '+f(fit['base'],5)+'，未测 B3 产出。';test='反传、目标方向、批量与逐步一致'
  assert u['online_error']<2e-4 and len(fit['grad'])==24 and min(fit['grad'])>0
 d=B/n
 lines=[f'## Batch05-{n}　{title}',f'领域为{area}。{source}',f'假设　{problem}。',f'实现　{method}。',f'计算　{eq}。',flow,goal,f'与已有方案的差别　{distinct}。',f'风险　{risk}。',f'实测　{result}。{reason} [源码]({n}/algorithm.py) · [记录]({n}/record.json)']
 catalog+=['']+lines
 lit+=['',f'### {n}　{source}',f'{method}。{distinct}。风险为{risk}。']
 nov.append([n,area,distinct,risk]);decision.append([n,result,reason]);indices.append([n,title,f'[源码]({n}/algorithm.py)',f'[测试]({n}/test.py)',f'[配置]({n}/config.json)',f'[记录]({n}/record.json)'])
 units.append([n,test,f(u.get('desc')),f(u.get('online_error'),7),f(max(fit.get('grad',[0])),3) if 'grad' in fit else '—','PASS'])
 cpu.append([n,u['params'],u['steps'],f(u.get('forward_s')),f(u.get('backward_s')),f(u.get('nll')),f(u['cal']['balanced']) if riskhead else '—'])
 z=[] if riskhead else [s[n] for s in screens];meta=ind['screens'].get(n,{})
 def count(k):return add(n,k) if z else None
 rr=dict(id=n,title=title,area=area,source=cite(code),params=fit['params'],gpu_steps=fit['steps'],fit_peak_MB=fit['peak_MB'],fit_prepare_s=fit.get('prepare_s'),forward_s=fit.get('forward_s'),backward_s=fit.get('backward_s'),val_nll=fit.get('nll'),cal_balanced=fit.get('cal',{}).get('balanced'),cal_brier=fit.get('cal',{}).get('brier'),screen_proposals=meta.get('draws'),screen_EOS=meta.get('EOS'),native=count('native_valid'),topology=count('topology_eligible'),strict_duplicate=count('native_strict_graph_duplicates'),quotient_duplicate=meta.get('quotient_duplicate'),changed_selected_positions=count('routed_changes'),tokens=count('tokens'),scheduled_steps=count('steps'),decode_s=count('wall_s'),capture_s=count('capture_s'),screen_peak_MB=max([v['peak_MB'] for v in z],default=None),KV_equal=count('equal_kv') if speed else None,charged_slots=96 if n in tot else None,valid=tot.get(n,{}).get('valid'),unique=tot.get(n,{}).get('unique'),cold_s=tot.get(n,{}).get('seconds'),rate=tot.get(n,{}).get('rate'),gain_vs_same_stack_pct=effects[n]['six']['gain'] if speed else None,decision=result,why=reason)
 results.append(rr)
 if z:gpu.append([n,f(rr['val_nll'],5),rr['screen_EOS'],rr['native'],rr['topology'],rr['strict_duplicate'],rr['quotient_duplicate'],rr['changed_selected_positions'],rr['tokens'],rr['scheduled_steps'],f(rr['decode_s'],3),f(rr['capture_s'],3),f(rr['screen_peak_MB'],1)])
 save(d/'record.json',dict(analysis=rr,cpu=u,cuda=fit,screen=[s[n] for s in screens],paired=effects.get(n),elapsed=tot.get(n)))
 save(d/'config.json',dict(name=title,id='Batch05-'+n,area=area,fit_seed=59001,base_seed=9301,method=method,rule=goal,protocol='../config/protocol.json',paper=cite(code),draws=6,B3=3,training_updates=fit['steps']))
 (d/'README.md').write_text('\n\n'.join(lines).replace(n+'/','')+f'\n\n在新副本运行 python -B {n}/test.py 或 python -B {n}/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。\n')
 runner="from pathlib import Path\nimport sys\nsys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))\nfrom fit import main\n"
 (d/'run.py').write_text(runner+f"if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else 'cpu',['{n}'])\n")
 (d/'test.py').write_text(runner+f"if __name__=='__main__':main('cpu',['{n}'])\n")
 with (d/'run.log').open('w') as log:
  for file in ['cpu','fit','screen0','screen1']:
   for line in (B/'logs'/(file+'.log')).read_text().splitlines():
    if line.startswith(n+' '):log.write(file+' '+line+'\n')
with (B/'Batch05_Experiment_Results.csv').open('w') as out:
 w=csv.DictWriter(out,fieldnames=results[0]);w.writeheader();w.writerows(results)
batch('20_Innovation_Catalog',catalog)
batch('Literature_Review',lit+['','## 原作者项目','[SimSiam](https://github.com/facebookresearch/simsiam)、[ELECTRA](https://github.com/google-research/electra)、[fastText](https://github.com/facebookresearch/fastText) 仅用于方法核对。所有计时来自本机仓库。'])
batch('Novelty_Comparison',['# 机制去重与原创性判断','','20 个试验分属 8 类。I01–I02 仅改输出侧注意力，没有替换冻结自注意力主干。I08 是通用训练基线，I13、I14 的搜索发生在专家分配与编码树构造，在线均保持六候选。I11、I12 为执行策略。原论文迁移、局部工程实现均不足以单独证明学术原创性。','']+tab(['ID','方向','与既有工作差别','失败风险'],nov))
batch('Implementation_Index',['# 20 个入口','','[封存协议](config/protocol.json) · [执行次序](config/selected.json) · [统计脚本](src/verify.py) · [逐项实测](Batch05_Experiment_Results.csv)','']+tab(['ID','模块','实现','CPU','参数','结果'],indices))
batch('Unit_Test_Report',['# 运行检查','','在统一驱动内逐项测试。目标下降方向为首批真实标签对 logits 的梯度为负的比例。逐步误差为小片段与整批下绝对差最大值。风险模型采用正梯度范数、有限概率及前缀信息检查，未存梯度峰值。','']+tab(['ID','检查','目标方向','逐步误差','GPU 梯度峰值','执行'],units)+['',f'原始收据独立复算 {c["runs"]} 次冷启动、{c["receipts"]} 个实际 B3、{c["cif_bytes"]} 份 CIF 字节哈希。固定快版另有 {c["charged_without_B3"]} 个原生判退计费槽。没有替补。','', '[核验代码](src/independent.py) · [划分审计](raw/splits_audit.json) · [C2 重放](raw/verified.json) · [逐块物理一致性](raw/proof.csv)'])
batch('CPU_Screening',['# CPU 筛查','','冻结状态按 Batch04 SHA256 复用。192 条拟合、64 条验证组成互斥，合计 18,774 个有效目标词位。风险数据按组成分 63 / 14 / 19 组。80 个封存组成与这些集合均无交集。CPU 两次更新用于检查接口，秒数含首次调用开销，不能直接排名。','']+tab(['ID','可训练参数','更新','前向秒','反向秒','NLL','校准平衡准确率'],cpu))


for n in ['mle','six']:
 z=[s[n] for s in screens]
 gpu.insert(0,[n,f(mle['base' if n=='six' else 'nll'],5),ind['screens'][n]['EOS']]+[add(n,k) for k in ('native_valid','topology_eligible','native_strict_graph_duplicates')]+[ind['screens'][n]['quotient_duplicate'],add(n,'routed_changes'),add(n,'tokens'),add(n,'steps'),f(add(n,'wall_s'),3),f(add(n,'capture_s'),3),f(max(a['peak_MB'] for a in z),1)])
batch('GPU_Screening',['# RTX 4090 实测','','生成初筛使用 dev-a 八组成，两套随机带各 48 条。冻结主干、种子 9301。监督读出 24 步，批量 8，学习率 0.0005；I08 是 Lion，其余为 AdamW。风险预测器按完整拟合集做 24 步更新。没有使用新组成训练。','',
'重复列分别为原生通过后严格带编号边键重复与 W41 quotient 规范化重复。均按池内超出首个的条数计。槽变为选中位置的序列变化数，不能当成新增结构数。步数按条件预填、提示及八步展开计，含屏蔽尾步，不含图预热。捕获和解码的秒数来自共享进程，各方法受顺序影响，正式比较只使用独立冷启动。峰值为 PyTorch 分配器 MB。','']+tab(['ID','NLL','EOS','原生','拓扑','严格重复','规范重复','槽变','词数','步数','解码秒','捕获秒','峰值'],gpu)+['','15 项生成方法均未同时满足验证损失门槛和初筛规则。I10 有 95 条原生通过，拓扑合格 93 条，规范图重复 27 条。它和 I20 的真实三维交付均为 UNKNOWN。两个推理方案在两套随机带各有 8/8 全层有效 KV 哈希相同，全部 96 条提议一致。','','## 风险预测诊断','','阈值为拟合阳性率。放行看 cal，blind 只披露。即便盲集有正信号，禁止事后换阈值或调整判定。','']+tab(['ID','集合','n','失败','TP','FP','召回','平衡准确率','Brier','常数'],risks))
rows=[]
for n,label in labels.items():
 t=tot[n];s=effects[n]
 rows.append([label,t['proposals'],96,93 if n=='fixed' else 96,t['valid'],t['unique'],t['eform'],t['gap'],t['joint'],f(t['seconds'],3),f(t['rate'],2),pct(s['fixed']['gain']),pct(s['six']['gain'])])
summary=tab(['方法','提议','槽','进 B3','合理','合理唯一','形成能','带隙','联合唯一','总秒','份/分','比固定','比同底座'],rows)
p_rows=[]
for key,panel in panels.items():
 idx=eff['keys'].index(key)
 panel_id,k=key.split(':')
 p_rows.append([key,rosters()[panel_id]['seeds'][int(k)]]+[f(panel[n]['rate'],2) for n in labels]+[pct(effects[n]['six']['panels'][idx]) for n in ['I11','I12']])
bygroup=tab(['配对','种子起点','固定','原六','历史 I11','S2','MLE','本批 I11','I12','I11 净增','I12 净增'],p_rows)
ab=['# 冷启动到 D4 的独立消融','','每个面板 8 个组成，每个组成 3 个计费重构槽，6 个 B3 工作进程。每个实验臂从冷启动时钟 runtime.start 算到最后一个 D4 delivered。计算 60 × Σ合理唯一数 / Σ秒数。合理、唯一和命中均在每个组成和种子内统计，跨种子累积，不表示不同材料总数。固定快版按历史三条配置单列，其余全部六条。','']+summary+['','## 每个配对的吞吐与净增量','', '后两列分别以同一面板启用历史 I11 的六候选作分母。开发面板不能代替六个正式组。','']+bygroup+['','## 机制与不确定性','',
'W48 auto 作为相同底座。只改 GPU 端的一项机制，保留六选三顺序和物理流水线。S2 另用 W49 固定共享 D4、通用推理优化和自动导入作强对照。两个新方法未叠加。','']
tests=[]
for n in ('I11','I12'):
 for control in ['fixed','rawsix','six','S2','mle']:
  h=effects[n][control]
  tests.append([n,labels[control],pct(h['gain']),str(h['wins'])+'/4',pct(h['median']),' 至 '.join(map(pct,h['resampling95']))])
ab+=tab(['ID','比较对象','合并吞吐变化','更快','中位数','重抽样中间 95%'],tests)+['',
'枚举四个面板带放回抽四次的 256 种配对重抽样，按总量比重算。每套组成重复两个种子，只有两个独立组成块。这些区间仅描述开发样本敏感度，不能当作总体显著性证据。','',
'## 成本分解','','下表前三个阶段量为四次运行合计，B3 列为各槽并发时长之和，不是主路径。首槽与尾段是每块平均秒数。不能把这些量直接相加。','']
cost=[]
for n in labels:
 t=tot[n];vk=[r for r in perf if r['arm']==n]
 cost.append([labels[n],t['tok'],t['steps'],f(t['gen'],3),f(t['capture'],3),f(t['b3'],3),f(st.mean(float(r['first_worker']) for r in vk),3),f(st.mean(float(r['tail']) for r in vk),3),f(verified[n]['distance'],5),t['full']])
ab+=tab(['方法','生成词','调度步','解码秒','捕获秒','B3 槽秒','首槽秒','末次 B3 后秒','同组成距离均值','满额/32'],cost)
budget=tot['six']['seconds']/1.05
ab+=['',f'在产出 63 份不变时，开发 +5% 要求总时长不超过 {budget:.3f} 秒。本批 I12 仍需减少 {tot["I12"]["seconds"]-budget:.3f} 秒。把对照的全部捕获时间直接从墙钟扣除，只是极端假设，所得 {tot["six"]["seconds"]-tot["six"]["capture"]:.3f} 秒依然超线。此计算不限制其他机制对并行时序的作用。','',
'本批 I11 在 A 两个面板触发全部 112、222、416 桶；B 两个面板省去 416 桶。捕获总共节约约 88 毫秒，额外备份和运行波动使端到端没有可靠净增益。I12 复用每层整数地址，解码与捕获合计约少 61 毫秒。完整流程还包含 CPU 重构、性质评价与队列等待，不能把两次运行的墙钟差全部归因于该算子。','',
'## 一致性核对','']+tab(['方法','提议相同','队列相同','D4 与物理相同','已核对收据','非空 CIF','非空轨迹'],[[labels[n]]+[cnt(n,k) for k in ('identical_text','identical_queue','equal_physical','checked_receipts','nonempty_CIF','nonempty_trace')] for n in ('rawsix','S2','I11','I12')])+['',
'逐一核对采样带和条件、B3 输入、求解轨迹及参数哈希、CIF、P0、属性值、E3、距离及 D4 顺序。8 个无有效 CIF 的槽仍保留在分母中。MLE 与同底座虽同为 63 份，双向结构匹配显示各有 39 类对方未交付，联合唯一命中从 52 降至 47。','',
'[原始配对表](raw/performance.csv) · [逐组成](raw/per_target.csv) · [物理核对](raw/proof.csv) · [增益](raw/effects.json) · [结构匹配](raw/verified.json)']
batch('Ablation_Report',ab)
batch('GO_STOP_Decision',['# Batch05　开发结论','','**STOP。20 个原型全部完成 CPU 和 RTX 4090 筛查，2 个进入完整配对，0 个达到开发门槛。创新点二尚未确定。**','','I12 相对固定共享快版快 26.88%，但六候选加历史 I11 已快 26.40%。相对同底座的实际比值只有 +0.38%，相对 W49 S2 为 +0.51%。按需捕获为 −0.61% 和 −0.48%。不能将整套系统的优势归为新算法。','']+summary+['',
'开发使用 16 个新组成、每组两套随机带，共 4 个面板，每面板 7 个方法，28 次冷启动。每个六候选方法 192 条提议、96 个 B3 槽。固定共享快版按历史配置发 96 条，三次入口判退仍计费。详细记录见[消融与逐块比较](Batch05_Ablation_Report.md)。','','## 逐项判定','']+tab(['ID','结论','证据'],decision)+['',
'## 边界','','生成实验只验证冻结主干的读出、轻量辅助模块及解码端，没有全量微调 Transformer。初筛未过的方案没有 B3 或 D4 结果，不能据此断言真实交付一定下降。风险模型未介入生成。开发实验的两项推理优化都未达到新增 5% 吞吐要求。独立确认与正式六组均 NOT_RUN，仍须逐组严格超过固定共享快版 10% 并通过护栏。','','旧 I11 维持系统优化定位。保留 C2、原 B3、E3、D4、原权重与 R2，不写 R3，不用未通过的模块替换基线。本批未开启第六批。','',
'[20 项目录](Batch05_20_Innovation_Catalog.md) · [论文](Batch05_Literature_Review.md) · [GPU 初筛](Batch05_GPU_Screening.md) · [逐项结果](Batch05_Experiment_Results.csv) · [复现](Batch05_Reproduction_Commands.md)'])

z=read(A/'invariants.json')
with (B/'Batch05_Unit_Test_Report.md').open('a') as fo:
 print('\n## 补充检查\n',file=fo)
 print('在初始读出权重上，I06 第一批次没有负向冲突。遍历拟合分区 24 个批次，梯度投影有',z['I06']['observed_nonzero'],'次改变梯度，未统计每个实时训练步的触发。人工冲突仅用来测试算子。I04 固定点残差、I13 专家概率、I14 零修正复原及 I19 三值基数均通过；15 个输出头都通过了逐步重排验证。详见 [invariants.json](raw/invariants.json)。',file=fo)
