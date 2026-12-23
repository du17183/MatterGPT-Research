"""Append later batches to the read-only four-batch archive, preserving original column names."""
import json, sys, hashlib, csv, math, subprocess
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parent
E=P.parent
OLD=E/'innovation2-continuous'
def read(p):return json.loads(p.read_bytes())
def rows(p):return list(csv.DictReader(p.open()))
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(name,records):
 with (P/(name+'.csv')).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in records for k in r)))
  w.writeheader(); w.writerows(records)
def text(n):return (OLD/('Innovation2_'+n+'.md')).read_text().rstrip().splitlines()
def md(name,z):(P/('Innovation2_'+name+'.md')).write_text('\n'.join(z)+'\n')
subprocess.run(['sha256sum','-c','--quiet','Innovation2_SHA256SUMS'],cwd=OLD,check=True)
n=int(sys.argv[1])
index=text('All_Batches_Index')
papers=text('Paper_Library')
imp=text('Implemented_Methods')
reject=text('Rejected_Methods')
audit=rows(OLD/'Innovation2_Audit.csv')
results=rows(OLD/'Innovation2_Experiment_Results.csv')
locks=[];controls=[];evidence=[];cold=[];allforms=[];codes=[]
for i in range(1,n+1):
 id=f'{i:02d}';name='Batch'+id;d=E/('innovation2-batch'+id);a=d/'raw'
 manifest=d/(name+'_SHA256SUMS')
 locks.append(hashfile(manifest)+'  ../'+d.name+'/'+manifest.name)
 if i<5:continue
 # Actual files are per-batch. The common schema is a convenience, not a substitute.
 records=rows(d/(name+'_Experiment_Results.csv'))
 assert len(records)==20
 meta=read(a/'effects.json')['dev'];tot=meta['totals'];blocks=read(a/'blocks.json')
 proofs=read(a/'independent.json')['counts'];proof=read(a/'verified.json')
 assert sum(len(v) for v in blocks.values())==proofs['runs']
 method_names=[z for z in tot if z.startswith('I')]
 summary=Counter()
 for z in records:
  k=z['id']
  path=d/k/'algorithm.py'
  h=hashfile(path); codes.append((h,name+'-'+k))
  t=tot.get(k,{})
  corrected=(i==9 and k in ('I17','I18'))
  if corrected:
   t={}
   f=d/'correction';path=f/k/'algorithm.py'
   h=hashfile(path);a0=f/'raw';sc=read(a0/'scores.json')[k]
   c0=read(a0/(k+'-cuda.json'));vals=[read(a0/f'screening{j}.json')[k] for j in range(2)]
   z.update(status='SCREEN_STOP',val_NLL=sc['nll'],native=sum(q['native_valid'] for q in vals),eligible=sum(q['topology_eligible'] for q in vals),changed_routed=sc['change'],generated_tokens=sum(q['tokens'] for q in vals),forward_s=c0['forward_s'],backward_s=c0['backward_s'])
  phase=meta['decisions'].get(k)
  status=z.get('status',z.get('decision'))
  title=z.get('method',z.get('title'))
  reason=z.get('why')
  if i>5:
   reason={'DIAGNOSTIC_ONLY':'仅诊断，不允许晋级','NOT_SELECTED':'合格但未进入方向名额','SCREEN_STOP':'初筛未通过，详见双带记录','DEV_GO':'需要独立确认'}.get(status)
   if phase is not None and not phase['go']:
    reason='未通过 '+','.join(p for p,v in phase['gates'].items() if not v)
  if corrected:reason='更正后未过筛，原 I18 诊断不计有效结论，见 Batch09/Correction.md'
  assert reason and status
  if phase and phase['go']:status='DEV_GO'
  p=proof.get(k,{})
  summary[status]+=1
  imp.append(f'|{name}-{k}|[{title}](../{d.name}/Correction.md)|{status}|') if corrected else imp.append(f'|{name}-{k}|[{title}](../{d.name}/{k}/README.md)|{status}|')
  if status!='DEV_GO':reject.append(f'|{name}-{k}|{title}|{reason}|')
  r=dict(batch=name,id=k,status=status,reason=reason,method=title,sha256=h,paper=z.get('paper',z.get('source')),nll=z.get('val_NLL',z.get('val_nll')),steps_train=z.get('steps',z.get('gpu_steps')),trainable=z.get('trainable',z.get('params')),screen_tok=z.get('generated_tokens',z.get('tokens')),screen_native=z.get('native'),screen_topology=z.get('eligible',z.get('topology')),screen_changed=z.get('changed_routed',z.get('changed_selected_positions')),fit_fwd_s=z['forward_s'],fit_bwd_s=z['backward_s'],gpu=read(a/f'{k}-cuda.json').get('device'))
  if t:
   r.update(t)
   r.update({key:p.get(key) for key in ['six_novel','six_lost','graph_duplicates','distance']})
   r.update(vs_six_pct=(t['rate']/tot['six']['rate']-1)*100,vs_fixed_pct=(t['rate']/tot['fixed']['rate']-1)*100,b3_slots=96)
   cold.append(dict(batch=name,id=k,method=title,status=status,reference=tot['six']['unique'],mle=tot['mle']['unique'],unique=t['unique'],net=t['unique']-tot['six']['unique'],vs_six=r['vs_six_pct'],vs_fixed=r['vs_fixed_pct'],vs_s2=(t['rate']/tot['S2']['rate']-1)*100,vs_mle=(t['rate']/tot['mle']['rate']-1)*100,reason=reason))
  results.append(r)
 index.append(f'|[{name}](../{d.name}/{name}_GO_STOP_Decision.md)|20|{dict(summary)}|[源码](../{d.name}/{name}_Implementation_Index.md)|[结果](../{d.name}/{name}_Experiment_Results.csv)|[校验](../{d.name}/{manifest.name})|')
 papers+=['',f'## [{name} 论文与迁移边界](../{d.name}/{name}_Literature_Review.md)','']+['- ['+r.get('method',r.get('title'))+']('+r.get('paper',r.get('source'))+')' for r in records]
 audit.append(dict(batch=name,methods=20,cpu=len(list(a.glob('I??-cpu.json'))),cuda=len(list(a.glob('I??-cuda.json'))),entered_b3=len(method_names),blocks=proofs['runs'],proposals=sum(v['proposals'] for v in tot.values()),slots=24*proofs['runs'],stop=sum(1 for t in records if t.get('status') in ['SCREEN_STOP','DEV_STOP']) -int(i==9) if i>=6 else 20,blocked=0,dev_go=sum(bool(q['go']) for q in meta['decisions'].values()),confirm_go=0,formal_go=0,commit=(d/'logs/report.rev').read_text().strip(),receipts=proofs['receipts'],charged_without_b3=proofs.get('charged_without_B3',0),invalidated=int(i==9),diagnostic_only=summary['DIAGNOSTIC_ONLY'],not_selected=summary['NOT_SELECTED']))
 for k,v in tot.items():controls.append(dict(batch=name,arm=k,**v))
 if i>=6:
  for p in d.glob('config/roster-*.json'):allforms.extend((name,x['raw']) for x in read(p))
  for m in method_names:
   if i==9 and m=='I18':continue
   s=tot['six'];t=tot[m];v=proof[m]
   evidence.append(dict(batch=name,id=m,validation=read(a/f'{m}-cuda.json')['nll'],eligible=m in meta['decisions'],changed=read(a/'scores.json')[m]['change'],base=s['unique'],new=t['unique'],required=math.ceil(1.05*max(s['unique'],tot['mle']['unique'])),gain=t['unique']-s['unique'],added=v['six_novel'],lost=v['six_lost'],unknown=v['six_lost_unknown']+v['six_novel_unknown'],rate=t['rate'],vs_six=100*(t['rate']/s['rate']-1),valid_delta=t['valid']-s['valid'],gap_delta=t['gap']-s['gap'],joint_delta=t['joint']-s['joint']))
assert len(results)==20*n and len(set(h for h,k in codes))==len(codes)
assert not any(int(q['dev_go']) for q in audit[4:]),'A GO requires updating the independent records before release'
md('All_Batches_Index',index);md('Rejected_Methods',reject);md('Implemented_Methods',imp);md('Paper_Library',papers)
dump('Innovation2_Audit',audit);dump('Innovation2_Experiment_Results',results);dump('Cold_Comparisons',cold);dump('Backbone_Evidence',evidence);dump('System_Controls',controls)
trials=audit[5:];items=[v for v in evidence if v['eligible']]
def total(k):return sum(a[k] for a in trials)
def group(h):return [v for v in evidence if v['batch']==h]
top=max(items,key=lambda v:(v['gain'],v['vs_six']))
report=[f'# 创新点二连续实验汇总，第 1 至 {n} 批','',f'累计 {n*20} 个编号，历史判定保留。下表仅涉及新增主干批次 06 至 {n:02d}。共 {len(trials)*20} 个运行原型，{len(items)} 个获得开发晋级资格，{len(evidence)-len(items)} 个有可解释的诊断结果。第九批 I18 的原始诊断作废，仅计资源消耗，见[更正说明](../innovation2-batch09/Correction.md)。冷启动到 D4 共 {total("blocks")} 次，计费 {total("slots")} 槽，存在 {total("receipts")} 个实际 B3 回执，{total("charged_without_b3")} 个槽计费但未执行。没有方法通过开发。独立确认和正式六组未运行。','',
'模型完整运行的主要指标为每个组成和随机带内的合理唯一 CIF 数。每批 16 个新组成，各跑两套带，每臂共 96 个计费槽。固定共享快版沿用三提议，原六候选、同底座六候选、W49 S2、普通 MLE 和新算法均为六提议、三个槽。全部实验臂以 Batch04-I11 为相同系统底座。质量比较按冻结物性链，同底座分母中已包含这部分加速。','','|批次|方法|可晋级|同底座|交付|需达|新增/丢失三维类|吞吐/分|比同底座|带隙变化|联合变化|','|---|---|---|---|---|---|---|---|---|---|---|']
for q in evidence:report.append('|'+ '|'.join(map(str,[q['batch'],q['id'],'是' if q['eligible'] else '仅诊断',q['base'],q['new'],q['required'],str(q['added'])+'/'+str(q['lost']),round(q['rate'],2),f"{q['vs_six']:+.2f}%",q['gap_delta'],q['joint_delta']]))+'|')
report+=['',f'在可晋级的 {len(items)} 项中，按相对本批同底座的交付净增量、再按吞吐增幅排序，最高为 {top["batch"]}-{top["id"]}，交付净增 {top["gain"]}，吞吐 {top["vs_six"]:+.2f}%。不同批次的组成不一样，这个排序只能描述现有样本。三维替换存在双向抵消，图变化不代表净新增。未进 B3 的其他原型三维结果为 UNKNOWN。','',
'**边界**　所有“候选”只验证了指定预算内的原型。训练使用 192 个 W41 训练组成，验证 64 个另取组成。第六至九批使用同一划分，第十、十一批各自重新抽取。共享验证集重复使用会带来选择偏差，不能当作独立确认。全部通过预填与逐步输出、未来扰动、梯度和选中结果的有限核验。屏蔽由原 C2 处理。首次出现的实验编号不等于学术首创。系统六组仍要求逐组相对固定共享快版严格超过 10%。C2、B3 和 R2 保留，未写 R3。','',
'[各批报告和实现](Innovation2_All_Batches_Index.md) · [论文](Innovation2_Paper_Library.md) · [跨批全部原型](Innovation2_Experiment_Results.csv) · [冷启动多基线](Cold_Comparisons.csv) · [逐批对照](System_Controls.csv) · [逐池三维匹配](../innovation2-batch'+str(n).zfill(2)+'/Cross_Batch_Comparison.md) · [第八批长尾](../innovation2-batch08/Tail_Audit.md)','',
'前四批沿用原始登记。第五批起由各批报告重建，空白列表示该批没有对应字段。开发外的预留组成未用于模型选择。每批压缩包包含批次级校验清单及 git bundle，原始权重和上游依赖按本机路径复用。']
if n>=11:
 report+=['','[逐位置分支诊断](../innovation2-batch11/Support_Audit.md) · [逐池空间](../innovation2-batch11/Observed_Headroom.md) · [训练条件覆盖](../innovation2-batch09/Training_Support.md) · [长尾](../innovation2-batch08/Tail_Audit.md)']
 md('Continuous_Research_Report',report)
else:md('Continuous_Research_Report',report)
if n>=11:
 current=E/'innovation2-batch11'
 head=[f'# 创新点二实测结论，累计 {n*20} 个编号','',
 '第六至十一批各实现 20 个互异原型，全部进入 CPU 检查和 RTX 4090 短程拟合、两带筛查。开发 STOP。原型按机制计数，不等于已证实的学术创新。新模型采用原 9301 权重和独立新增模块。历史 I11 只提供一致的系统执行条件。','',
 '## 能否替换当前方案','',
 '|批次|符合初筛并获得名额|同底座|普通 MLE|开发需达|批内交付最多的晋级候选|实际交付|相对同底座吞吐|相对 W49 S2|相对普通 MLE|',
 '|---|---|---|---|---|---|---|---|---|---|']
 for i in range(6,12):
  b=f'Batch{i:02d}';c=[t for t in cold if t['batch']==b and t['status']=='DEV_STOP']
  if not c:continue
  a=max(c,key=lambda q:(q['unique'],q['vs_six']))
  target=math.ceil(max(a['reference'],a['mle'])*1.05)
  head.append(f"|[{b}](../innovation2-batch{i:02d}/{b}_GO_STOP_Decision.md)|{len(c)}|{a['reference']}|{a['mle']}|{target}|{a['id']} {a['method']}|{a['unique']}|{a['vs_six']:+.2f}%|{a['vs_s2']:+.2f}%|{a['vs_mle']:+.2f}%|")
 head+=['','各批使用不同组成，比较限于同批同条件。仅列具有晋级资格的开发候选，完整表含诊断和对照。按交付数再按相对同底座吞吐排序，不以回看排名再改变门槛。','','## 重复交付损失的证据','']
 for f in ['Observed_Headroom','Repeated_Yield','Support_Audit']:
  for line in (current/(f+'.md')).read_text().splitlines():
   if line.startswith(('共 ','回放 ','去除同批','对有资格晋级','13 个晋级','这里的固定')):
    head+=[line,'']
 head+=['[生成支持核验](../innovation2-batch11/Support_Audit.md) · [逐组成双带交付](../innovation2-batch11/Repeated_Yield.md) · [逐池诊断](../innovation2-batch11/Observed_Headroom.md) · [训练数据可用性](../innovation2-batch09/Training_Support.md)','',
 'W41 的 4,096 个训练样本以及 Q09 的 20,000 条重新编码记录，按实际 FP32 形成能、晶系与完整提示分组，分别没有重复条件。两者存在来源重叠，不能加成 24,096 个独立样本。无法直接从这些记录取得同一条件下多个三维不同的参考答案。该结论不排除其他数据或训练方法。','',
 '## 实验界限','','没有放行独立确认或正式六组。各批正式条件仍为相对固定共享快版的端到端合理唯一 CIF/min 逐组严格超过 10%，质量护栏同时满足。固定版保留真实三提议设置，新方法及其同底座对照维持六提议和三个 B3 槽，失败不补。不得把系统优化的收益计给主干。第九批 I17、I18 见[勘误](../innovation2-batch09/Correction.md)。','',
 '[汇总报告](Innovation2_Continuous_Research_Report.md) · [实现](Innovation2_Implemented_Methods.md) · [全部批次](Innovation2_All_Batches_Index.md) · [主要效应](Backbone_Evidence.csv) · [全部实测](Innovation2_Experiment_Results.csv)']
 head[3:3]=['[六批研究判定](../innovation2-batch11/Research_Decision.md) · [跨批次重复标签核查](../innovation2-batch11/Prior_Labels.md) · [早期信号](../innovation2-batch11/Early_Signal.md)','',
 '在 13 个具备晋级资格的候选中，第七批 I04 增量最大。每套随机带各多交一份，但来自不同组成。带隙命中 64 降至 60，联合唯一命中 37 降至 35。相较固定版的 +31.75% 包含系统与候选预算差异。可归因于本改动的同底座配对结果为 +2.33%，重抽样敏感区间包含零。','',
 '最关键的数据缺口是缺少同一条件下的多份已认证目标，以及相同干预跨种子稳定增产的正例。第 1 至 11 批同一 I 编号与组成有多次六提议开发配对的 560 个组合中，187 个每带都有余量，稳定增产为 0。这个结论只覆盖已实测的动作和数据。此处暂缓依赖该标签的后续训练，不推断所有生成架构都没有潜力。','',
 '回放 104,918 个位置得到与原日志一致的词。B 面板上，前 12 步少有可分支位置，能提示缺额（AUROC 0.815）。在已缺额的方法池中，沿这个方向预测干预会增产的 AUROC 只有 0.146。仅有 11/100 个增产对，不能反向调参后再当作独立结论。','']
 md('Findings',head)

files=[p for p in sorted(P.iterdir()) if p.is_file() and p.name!='Innovation2_SHA256SUMS']
(P/'Innovation2_SHA256SUMS').write_text('\n'.join([hashfile(p)+'  '+p.name for p in files]+locks)+'\n')
print(report[2]);print(report[-5])

