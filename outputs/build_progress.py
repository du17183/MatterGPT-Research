from pathlib import Path
from html import escape
from collections import defaultdict,Counter
import os, csv, json, re
O=Path(__file__).resolve().parent
E=O.parent/'work/innovation-research/experiments'
C=E/'innovation2-continuous-v2'
def rows(p):
 with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def link(p,t):
 if isinstance(p,str) and p.startswith('https://'): url=p
 else:
  p=Path(p)
  assert p.is_file(),p
  url=os.path.relpath(p,O)
 return f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(t)}</a>'
def td(s):return '<td>'+str(s)+'</td>'
def tbl(names,data):
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+u+'</th>' for u in names.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join(map(td,line))+'</tr>' for line in data)+'</tbody></table></div>'
def detail(name,content,cls=''):
 return f'<details class="{cls}"><summary>{name}</summary>{content}</details>'
def esc(s):return escape(str(s))
def folder(i):return E/f'innovation2-batch{i:02}'
a=rows(C/'Innovation2_Audit.csv')
r={(v['batch'],v['id']):v for v in rows(C/'Innovation2_Experiment_Results.csv')}
assert len(r)==220
themes=['注意力和读出、损失、前缀风险、缓存写入','通道输运、几何读出、风险预测、阶段间复用','张量分解、聚焦损失、能量专用计算、排序消除','差分与稀疏注意力、软对齐、依赖裁剪','跨头与双轴融合、梯度冲突、CUDA 图与 KV 缓存','深度注意力、双塔交换、历史记忆、边状态','主干参数适配、层间蒸馏、跨塔寻址、前缀游走','注意力和 FFN、位置编码、共享潜变量、周期状态','Q/K/V 分解、生成进度监督、跨层回归、连接关系','残差与共享通道、序列对比、多层算子、因果状态','六分支内部差异化、路径约束、跨塔读写、角色回读']
out=[]; cards=[]; summary=[]; recent=[]
for i,v in enumerate(a,1):
 b=v['batch'];d=folder(i)
 z=json.loads((d/'raw/blocks.json').read_text())
 raw=list(csv.reader((d/'config/ideas.tsv').open(),delimiter='\t'))
 assert len(raw)==20 and sum(len(x) for x in z.values())==int(v['blocks'])
 assert sum(q['proposals'] for ar in z.values() for q in ar.values())==int(v['proposals'])
 n3=0
 for x in raw:
  j,name=x[:2]; key=b+'-'+j; f=r[b,j];status=f['status'];reason=f['reason']
  source=f['paper'];source=source if source.startswith('https://') else ''
  if i<=4: mech=x[5]; note=x[8]+'。'+x[9];paper='本批来源标记 '+x[3];eq=x[6]
  elif i==5:mech=x[7];note=x[9]+'。'+x[10];paper=x[3]+' · '+x[5];eq=x[8]
  else:mech=x[5];note=x[6];paper=x[3]+' · '+x[4];eq=''
  paired=[ar for k,ar in z.items() if k.startswith('dev-') and j in ar]
  k=len(paired); n3+=bool(k)
  bad=key=='Batch09-I18'; corrected=bad or key=='Batch09-I17'
  if corrected:reason='修正原子声明解析后重新筛查，未通过。'+('原诊断仅计资源消耗。' if bad else '')
  tag='初筛停止' if not k else '开发停止'
  if status=='NOT_SELECTED':tag='未入选开发'
  if 0<k<4:tag='提前停止'
  if status=='DIAGNOSTIC_ONLY':tag='仅诊断'
  if bad:tag='诊断作废'
  if key=='Batch03-I11':tag='正式 4/6';reason='开发和独立确认通过，正式 D、E 分别 +6.09%、+8.67%，未逐组过线。'
  if key=='Batch04-I11':tag='系统优化';reason='原六候选对照 A 组超时。后续另行修复并完成两轮六组达标，强对照下增量有限。'
  code=(d/'correction' if corrected else d)/j/'algorithm.py'
  def metrics(arm):
   q=[ar[arm] for ar in paired]
   s=lambda key:sum(t[key] for t in q)
   return (s('unique'),s('valid'),s('gap'),s('joint'),s('seconds'),60*s('unique')/s('seconds'))
  label=''; table=''; measure=['']*9
  if k and not bad:
   u,vv,g,l,t,rate=metrics(j)
   su,sv,sg,sl,st,sr=metrics('six')
   delta=100*(rate/sr-1)
   label=f'{su} → {u}　{delta:+.2f}%'
   measure=[su,u,vv,g,l,round(t,4),round(sr,3),round(rate,3),round(delta,3)]
   arms=[(j,name),('six','同底座六候选' if i>=5 else '原六候选'),('mle','普通 MLE'),('S2','W49 S2'),('rawsix','原六候选'),('fixed','固定共享快版')]
   xx=[]
   for arm,n in arms:
    if not all(arm in ar for ar in paired):continue
    m=metrics(arm);xx.append([esc(n),*m[:4],f'{m[4]:.3f}',f'{m[5]:.2f}'])
   table=tbl('开发配对 · '+str(k)+'/4 块|唯一|合理|带隙命中|联合唯一|秒|份/分',xx)
   if i>=6:recent.append([key[5:],esc(name),tag,su,u,metrics('mle')[0],f'{delta:+.2f}%',g-sg,l-sl])
  code_ref=link(code,'实现'); report=link(d/f'{b}_GO_STOP_Decision.md','批次判定')
  lit=link(d/f'{b}_Literature_Review.md','文献对照')
  links=' · '.join([code_ref,report,lit,link(d/f'{b}_GPU_Screening.md','GPU 筛查')]+([link(d/'Correction.md','勘误')] if corrected else [])+([link(d/'raw/blocks.json','配对原始记录')] if k else []))
  title=f'<small>{key}</small><b>{esc(name)}</b><span>{esc(label)}</span><em>{tag}</em>'
  text=f'<p>{esc(mech)}</p>'+ (f'<p><code>{esc(eq)}</code></p>' if eq else '')+f'<p class="muted">{esc(note)}</p><p><strong>{esc(status)}</strong>　{esc(reason)}</p>'+table+f'<p>{link(source,paper) if source else esc(paper)}</p><p>{links}</p>'
  group='bad' if bad else 'diag' if tag=='仅诊断' else 'partial' if 0<k<4 else 'full' if k else 'screen'
  cards.append(f'<details class="item" data-b="{i}" data-stage="{group}"><summary>{title}</summary><div class="inside">{text}</div></details>')
  out.append([key,name,themes[i-1],mech,note,tag,status,reason,k,*measure,paper,source,str(code.relative_to(E))])
 assert n3==int(v['entered_b3'])
 summary.append([link(d/f'{b}_GO_STOP_Decision.md',b),themes[i-1],n3,v['blocks'],v['proposals'],v['slots'],v['confirm_go']])
assert sum(bool(p[8]) for p in out)==50 and len(recent)==23
with (O/'Innovation2_Progress.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow('编号|名称|批次主题|实现机制|边界与风险|进度|原批判定|原因与复核|历史开发块数含作废|配对六候选合理唯一|本方法合理唯一|合理|带隙命中|联合唯一|开发秒|六候选每分|方法每分|比六候选百分比|来源|论文|源码相对experiments'.split('|'));w.writerows(out)
H=folder(1)/'history'
ww=json.loads((H/'waves.json').read_text()); items=defaultdict(list)
for p in rows(H/'proposals.csv'):items[p['wave']].append(p)
assert len(ww)==39 and all(len(items[v['wave']])==50 for v in ww)
waves=[]
for v in ww:
 w=v['wave'];pp=items[w]
 ll='<ol>'+''.join('<li>'+esc(' · '.join(q.strip() for q in p['line'].strip(' |').split('|')) )+'</li>' for p in pp)+'</ol>'
 waves.append(detail(w+'　'+esc(v['topic']),'<p>'+link(E/v['path']/'reports'/v['report'],'本轮报告')+'　'+link(E/pp[0]['path'],'来源清单')+'</p>'+ll,'wave'))
w43=E/'innovation2-historical-audit-wave43/reports/W43_Historical_Contribution_Audit.md'
assets=[];head=[]
for line in w43.read_text().splitlines():
 if not line.startswith('|'):continue
 vals=[s.strip().replace('**','') for s in line.strip('|').split('|')]
 if vals[0]=='范围':break
 if vals[0]=='资产':head=vals;continue
 if vals[0].startswith('-'):continue
 assets.append(detail(esc(vals[0]),''.join(f'<p><b>{esc(h)}</b>　{esc(c)}</p>' for h,c in zip(head[1:],vals[1:]))))
print(len(assets),len(out),len(waves),len(recent))

earlier=[
('第 236 项','CUDA 语法表解码、并行原生校验、固定 FIFO 和自适应派发。72 个新组成的固定调度复验未逐组超过两种强基线 10%。','236-fixed/reports/fixed236'),
('六选三路由','前缀分层、周期图去重、按需补采样。原方案 2/6，去分层 3/6 过线。后者剔除异常 C 组后的合并增益为 8.69%。','routing-confirm/reports/results'),
('Q01 与 Q02–06','64 个组成、384 条提议、1,280 组真实组合评价。当前 161 份，事后最优 165 份，仅多 2.48%。17 个组成即使事后最优也填不满，Q02–06 未启动。','q01-oracle/reports/Q01_Oracle'),
('Q07 采样与协同','27 份 Oracle 缺额中，23 份源于池内重复，4 份源于合理候选不足。温度与 Top-p 开发数量 +5.26%、吞吐 +6.76%，持出仅 1/6 过线。周期边协同增产为零。','q07/reports/Q07_GO_STOP_Decision'),
('并发上界','72 次冷启动。分组事后最优相对单一最佳固定配置合并 +0.32%，0/6 超过 10%。','contention-ceiling/reports/Contention_Ceiling'),
('EOS 和末边回退','133 个碰撞处均无可用动作。末边回退在 Q01 至多多一份，在 Q07 开发和持出无增量。','eos-equivalence/reports/Equivalence_Decoding_Upper_Bound'),
('前四边分叉','只算纯生成，CPU 乐观估计 165→169，+2.42%。','early-graph-assignment/reports/Early_Graph_Assignment_Upper_Bound'),
('定向分叉','最强已测在线规则的 CPU 乐观估计 165→173，+4.85%。没有放行 GPU。','risk-targeted-fork/reports/Risk_Targeted_Fork_Upper_Bound'),
('Q08 结构条件化','确认生成概率集中，模式条件可部署性和原始等价类频次证据不够。仅 CPU 审计。','q08/reports/Q08_GO_STOP_Decision'),
('Q09 表示复核','Z1 合并 303/587 个三维不同对。17 个缺额组成中仅 2 个观察到两种有效模式，解码前成功找到两个不同模式的组成数为 0。','q09/reports/Q09_Final_GO_STOP_Decision'),
('Q10 属性控制','发现条件控制缺陷，但未定位可由训练改善的可靠机制，停在 CPU 审计。','q10/reports/Q10_GO_STOP_Decision'),
('W37 → W40','活跃分支多边交叉。独立复验合理唯一 334→363，+8.68%，吞吐 +3.45%，合理数 413→412。','cross-wave40/reports/W40D_GO_STOP_Decision'),
('W41 学习编辑','Graph Edit Transformer 交付 119→122，+2.52%，吞吐 +3.18%。质量和数量未过线。','graph-edit-wave41/reports/W41_GO_STOP_Decision'),
('W42 局部重生成','冻结预训练模型排除原边重生成，113→117。保留一槽到 119，合理数 143→142。关闭编辑路线。','pretrained-edit-wave42/reports/W42_GO_STOP_Decision'),
('W43 已有算法审计','回查 P、Q、W 及其他实验。下方收录 15 条当时的资产记录，后续证据以各轮报告为准。','historical-audit-wave43/reports/W43_Historical_Contribution_Audit'),
('W44 B3 现代对照','保序 FP64 批量有限差分有局部优势，原实现完整重构更慢。','b3-baselines-wave44/reports/W44_GO_STOP_Decision'),
('W45 对象复用','复用 SLICES 对象，减少重复初始化与回收，相对有序 workers 有收益。保留原 B3。','b3-reuse-wave45/reports/W45_Decision'),
('W46 独立确认','84 个新持出组成、2,016 次完整重构。对 SciPy workers，原生和严格预算降时 6.16%、4.44%。严格协议未达 5% 独立确认线。','b3-confirmation-wave46/reports/W46_Decision'),
('W47 机制消融','固定对象复用后，几何批量执行局部快约 28%，完整重构降时 1.57%、1.79%，区间跨零。','b3-ablation-wave47/reports/W47_Decision'),
('Batch04-I11 修复','原版 A 组的六候选对照超时，单独修复后用新组成完成六组。','i11-rescue/report/Decision'),
('I11 因素消融','D4 共享预加载、P0 目标专用计算、自动依赖裁剪。两轮对固定快版各 6/6，合并 +26.55%。相对原六候选 +16.77%，11/12 对超过 10%。自动版与普通延迟加载为 113.77 和 113.06 份/分。','i11-factorial/report/Decision'),
('W48 强基线','把成熟优化合到强对照后，I11 净增益为 +3.14%。','wave48/report/W48E_Review_and_Decision'),
('W49 反序复验','固定 D4 共享等条件后，S3 对 S0 +2.60%，12 面板中 7 胜 5 负，单独切换旧导入策略 S2 为 +2.83%。保留系统优化。','wave49/report/W49A_Decision')]
earlytable=tbl('阶段 · 点击报告|验证内容与证据边界',[(link(E/('innovation2-'+p+'.md'),n),s) for n,s,p in earlier])
old=[('首轮','search50','Innovation2_Status'),('051–102','wave2','Wave2_Results'),('103–202','wave3','decision'),('153–202 采样','wave4','decision'),('203–252','wave5','decision'),('253–302','wave6','decision'),('303–352','wave7','decision'),('236 调度确认','wave8','decision')]
oldlinks='　'.join(link(E/('innovation2-'+p)/'reports'/(f+'.md'),n) for n,p,f in old)
notes=[('交付缺额','Observed_Headroom'),('早期信号','Early_Signal'),('跨种子复现','Repeated_Yield'),('历史标签','Prior_Labels'),('研究裁决','Research_Decision')]
nl='　'.join(link(folder(11)/(f+'.md'),n) for n,f in notes)+'　'+link(folder(9)/'Training_Support.md','同条件监督')+'　'+link(folder(9)/'Correction.md','批次勘误')
style="""
*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#142e42;font:16px/1.7 system-ui,"Microsoft YaHei",sans-serif}
main,header>div{width:min(1140px,94%);margin:auto}header{background:#122e42;color:white;padding:35px 0 28px}
h1{font-size:clamp(25px,4vw,39px);margin:6px 0 12px;line-height:1.32}h2{font-size:24px;margin:0 0 12px}
section{padding:24px;background:white;border:1px solid #dae4e9;border-radius:14px;margin:22px 0;scroll-margin:64px}
p{margin:8px 0 14px}a{color:#056960;text-underline-offset:3px}header a{color:#aaf5e3}
nav{display:flex;gap:20px;flex-wrap:wrap}nav a{white-space:nowrap}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:24px 0}
.stats div{background:#224357;border-radius:9px;padding:15px;color:#d6e6ea}.stats b{display:block;font-size:29px;color:#86f1ce}
.muted,small{color:#506779}small{font-size:14px}strong{color:#006c61}code{overflow-wrap:anywhere}
.scroll{overflow:auto;margin:16px 0}table{width:100%;font-size:14px;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:9px 10px;border-bottom:1px solid #e2e8eb}th{white-space:nowrap;background:#e6f4f1}td:first-child{white-space:nowrap}tr:nth-child(even){background:#f6f9fa}
summary{cursor:pointer;padding:11px 5px}details{border-bottom:1px solid #dce4eb}summary:hover{background:#eaf5f5}details[open]{background:#f5f9fb;padding:0 12px 12px}details[open]>summary{color:#046557}
.item>summary{display:grid;grid-template-columns:102px 1fr 172px 95px;gap:8px;align-items:center;font-size:15px}
.item span{color:#406375;font-variant-numeric:tabular-nums;text-align:right}.item em{text-align:center;background:#edf2f5;border-radius:4px;font:14px/1.8 system-ui}
.item[data-stage=full] em{background:#d9f2ec;color:#095247}.item[data-stage=bad] em{background:#fde5da;color:#853721}
.inside{margin:0 8px}.controls{display:flex;gap:7px;flex-wrap:wrap;align-items:center;background:#fff;padding:12px 0;position:sticky;top:0;z-index:1}
input,select,button{min-width:0;color:#183750;border:1px solid #acc4cd;border-radius:6px;padding:10px;font-size:15px;background:#fff}input{flex:1;min-width:140px}button{cursor:pointer}button:hover{background:#e1f4f3}
output{color:#056960;font-weight:bold}li{padding:6px;overflow-wrap:anywhere}
@media(max-width:740px){.stats{grid-template-columns:1fr 1fr}.stats div{padding:10px;font-size:14px}section{padding:14px}.item>summary{grid-template-columns:1fr auto;gap:4px}.item b{grid-column:1/-1;grid-row:2}.item span{grid-column:1/-1;grid-row:3;text-align:left}.item em{grid-column:2;grid-row:1}.controls{position:static}.scroll table{min-width:590px}nav{gap:10px}}
"""
js="""
const el=id=>document.getElementById(id);
function bind(kind,selector){
 const q=el(kind), entries=Array.from(document.querySelectorAll(selector)).map(e=>[e,e.innerText+' '+e.textContent.toLowerCase()]);
 function filter(){
  const tokens=q.value.trim().toLowerCase().split(/\\s+/);
  let total=0;
  for (const [e,t] of entries){
   const st=el('stage').value, b=el('batch').value;
   const ok=kind!='search'||((!b||b===e.dataset.b)&&(!st||st===e.dataset.stage||(st==='b3'&&e.dataset.stage!=='screen')));
   e.hidden=!(ok&&tokens.every(w=>t.includes(w)));if(!e.hidden)total++;
  }
  el(kind+'N').textContent=total+' / '+entries.length;
 }
 q.addEventListener('input',filter);
 if(kind==='search')for(const x of ['batch','stage'])el(x).addEventListener('change',filter);
 el(kind+'Reset').onclick=()=>{q.value='';if(kind==='search'){el('batch').value='';el('stage').value=''}for(const [e] of entries)e.open=false;filter()};
 filter();
}
bind('search','.item');bind('wh','.wave');
"""

opts=''.join(f'<option value="{i}">Batch{i:02}</option>' for i in range(1,12))
total=[sum(int(row[k]) for row in a) for k in ('entered_b3','blocks','proposals','slots','confirm_go')]
assert total==[50,460,20568,11040,2],total
summary.append(['合计','11 个原始批次，另行复验单列',*total])
page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MatterGPT / SLICES · 创新点二研究记录</title><style>{style}</style></head><body>
<header id="top"><div><div>MATTERGPT　/　SLICES　　 2026-12-14</div><h1>创新点二研究进度　·　已完成第 11 批</h1>
<p>新主干方案均停在开发阶段。I11 已通过系统验收，保留为系统优化。独立算法贡献尚未确定。</p>
<div class="stats"><div><b>220</b>CPU 与 GPU 筛查编号</div><div><b>50</b>曾进入 B3 的编号</div><div><b>2</b>通过批内独立确认</div><div><b>0</b>已认定为创新点二</div></div>
<nav><a href="#all">220 项检索</a><a href="#recent">近期实测</a><a href="#batch">批次工作量</a><a href="#old">早期研究</a><a href="#w">W01–39 提案</a><a href="Innovation2_Progress.csv">下载逐项 CSV</a></nav>
</div></header><main>
<section><h2>最重要的三项结论</h2>
<p><strong>1　最接近开发放行的是 Batch07-I04。</strong> 在第二到五层更新 12,288 个偏置参数。与同底座六候选相比，合理唯一交付从 66 到 68，普通 MLE 为 67，实际门槛为 71。吞吐 109.60 → 112.15 份/分，增幅 2.33%，四块重抽样敏感区间 −1.90% 至 +7.90%。相对 W49 S2 仅 +1.05%。带隙命中 64 → 60，联合唯一 37 → 35。{link(folder(7)/'Batch07_Ablation_Report.md','对照表')}</p>
<p><strong>2　生成改动很少帮助最缺结构的组成。</strong> 六批同底座合计交付 447/576。129 个空缺中，114 个来自合理但重复，15 个来自不合理或未执行。A 面板 1,920 次初筛配对中有 632 次改变了入槽图集合，没有一次改变图键个数。13 项合格开发方案中，对照两种子均有余量的 74 个方法与组成配对，零个两次都增产。这是现有样本的观察，不能用作模型的理论上限。</p>
<p><strong>3　I11 的整套系统收益可复现。</strong> 对固定快版两轮各 6/6 通过，合并 +26.55%。加入普通延迟加载等成熟优化后，W48 净增益 +3.14%。W49 受控复测 +2.60%，7 个面板胜、5 个负。保留系统成果，自动依赖选择尚缺独立、稳定的优势。</p>
<p>{nl}</p>
</section>
<section id="batch"><h2>11 批分别做了什么</h2>
<p>点击批号查看当时的判定。按原始批次的完成记录计数，涵盖对照、提前停止、诊断及确认组和正式组。后续 I11 专项、W 系列和初筛消耗没有加在这里。</p>
{tbl('原报告|主要方向|入 B3 编号|冷启动臂次|生成提议|计费槽|确认通过',summary)}
<p>每个臂次为一个方法在一组 8 个组成上的运行，包含冷启动到最后一份 D4。一次计费不保证实际执行了重构。50 个入槽编号中 14 个提前停止，36 个跑完四个开发块，其中 1 个诊断作废，留下 35 个四块结果。先后通过开发及独立确认的是 Batch03-I11 和 Batch04-I11。前者正式 4/6，后者原批对照超时，在单独修复复验中通过系统门槛。</p>
</section>
<section id="recent"><h2>第 6–11 批　·　冷启动到 D4</h2>
<p>RTX 4090。每批 16 个新组成，两个 8 组成面板各两套随机带。每臂 96 个计费槽。对照含原六候选、六候选加 I11、普通 MLE、W49 S2 及保留历史三提议配置的固定共享快版。新方法维持六候选、三个 B3 槽。216 次冷启动包含对照，计费 5,184 槽，实际 B3 回执 5,163 个。</p>
<p>120 项中 13 项进入可晋级的开发比较，10 项有可解释的诊断数据，另 1 项作废。带隙和联合列是相对同底座的命中数量差。仅诊断结果不参与事后晋级。每次请求内部去重再累加，同一结构在两套种子出现可能计两次。</p>
{tbl('编号|方法|用途与状态|同底座|交付|MLE|吞吐变化|带隙差|联合差',recent)}
<p>开发要求数量和吞吐均至少提高 5%，并满足当批的强对照、质量和逐块要求。所有方法均未通过，独立确认与正式六组未运行。原系统标准仍要求相对固定共享快版六组分别严格超过 10%。</p>
</section>
<section id="all"><h2>逐项检索　·　220 个原型</h2>
<p>展开查看实际改动、依据、限制、判定及源码。标题数字表示配对六候选交付 → 方法交付，以及吞吐相对变化。前四批以原六候选为分母，第五批起使用同样启用 I11 的六候选。早停项只统计已跑的配对块。空白代表没有可解释的真实交付数据。论文链接说明方法来源，各项实现按本项目改造，未逐篇复现所有原论文实验。</p>
<div class="controls"><input aria-label="检索机制" id="search" placeholder="搜索编号、机制或论文"><select id="batch" aria-label="选择批次"><option value="">所有批次</option>{opts}</select><select id="stage" aria-label="选择阶段"><option value="">全部阶段</option><option value="b3">进入过 B3</option><option value="full">四块非诊断</option><option value="diag">有效诊断</option><option value="bad">作废诊断</option><option value="partial">提前停止</option><option value="screen">仅筛查</option></select><button id="searchReset">重置</button><output id="searchN">220 / 220</output></div>
{''.join(cards)}<p><a href="#top">回到顶部</a></p></section>
<section id="old"><h2>前期探索及专项复验</h2>
<p>早期连续编号涵盖双流缓存共享、端点和动作打分、算术采样、无放回解码、自适应预算和异构调度。其中混有设计、轨迹回放、局部验证和独立复验，编号与下方记录有交叉。第 103/112 项在三组中合计 289→302，最后一组 169→171，未达到当时正式标准。</p>
<p>{oldlinks}</p>
{earlytable}
<h3>W43 汇总的历史算法资产</h3><p>展开查看当时的判断。{link(w43,'W43 原始审计')}。B3 以后续 W44–47 为准。</p>
{''.join(assets)}</section>
<section id="w"><h2>W01–W39　·　1,950 条历史提案</h2>
<p>每轮 50 条，保留来源中的原始表格内容。同一方向可能多轮延伸，条目含设计、变体、筛查与实测，不计为 1,950 项独立实现。展开轮次后可进入该轮报告，核查其中哪些真正执行过。</p>
<div class="controls"><input id="wh" aria-label="搜索提案" placeholder="查找包含某个关键词的轮次"><button id="whReset">重置</button><output id="whN">39 / 39</output></div>
{''.join(waves)}</section>
<section><h2>现阶段的证据缺口</h2>
<p>冻结模型首 12 步可选词比例能在 B 面板回顾性识别缺额，AUROC 为 0.815。用同一分数预测对缺额池实施干预能否增产时为 0.146。第 1–11 批六候选 I 编号中，187 个多次配对且每次均有余量的方法与组成组合，无一每次都增产。普通 MLE 和其他编辑动作另有个例，不能直接归给新模块。</p>
<p>W41 训练分区和 Q09 重编码样本中，精确提示、晶系和 FP32 形成能完全相同的多答案组均为 0。若继续，优先补足独立的同条件多结构参考，或能跨种子验证的干预收益标签。现有证据没有排除所有架构或自监督方法。</p>
<p>本页仅复核历史结果。C2、B3、E3、D4、原 checkpoint、论文 R2 保持冻结。未启动第 12 批或 R3。{link(C/'Innovation2_Audit.csv','批次账目')}　{link(C/'Innovation2_Experiment_Results.csv','原始汇总')}　{link(O/'build_progress.py','生成脚本')}　<a href="#top">回到顶部</a></p></section>
</main><script>{js}</script></body></html>"""
(O/'Innovation2_Progress.html').write_text(page,encoding='utf-8')

