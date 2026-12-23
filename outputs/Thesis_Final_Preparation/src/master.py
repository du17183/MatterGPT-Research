from pathlib import Path as P
import csv,json,os,re
import pandas as pd
def save(name,r):
 pd.DataFrame(r).to_csv(name+'.csv',encoding='utf-8-sig',index=False)
def read(p):return pd.read_csv(p)
def js(p):return json.loads(P(p).read_text())
ms=[]
def add(cat,exp,data,models,seed,compare,file,code,what,n,val,lim,ci='未估计',level='A'):
 for p in file.split('、'):assert P(p).exists(),p
 ms.append(dict(序号='T%03d'%(len(ms)+1),章节=cat,实验=exp,层级=level,数据集=data,权重=models,种子或定位=seed,对照=compare,原始证据=file,计算入口=code,指标=what,样本分母=n,结果=val,区间95=ci,使用限制=lim))
m='P93 MLE step2000，见 config/lock.json';seed='9301/9302/9303，请求种子见清单';hist='raw/P116/data/test/';code='src/paired.py，src/verify.py'
add('C2','Q09','MP-20 train 与 D20000','不适用','P81 顺序带','绑定原 CIF 与重编码','raw/context/token_audit.json、raw/context/P81_nested_splits.json','src/assets.py，Q09 audit_tokens.py','原始认证范围','27136→20000','1847 已认证，18153 原 Token 未认证','无法推断全训练 Token 的确切频率')
add('C2','Batch12–14','D20000','不适用','按源 ID','隔离前后','raw/context/clean.csv、raw/context/quarantine.csv','src/assets.py','清洁来源数',20000,'19229，隔离771','后续研究用，非 P93 原训练集')
for x in read('Thesis_02_C2_Ablation.csv').itertuples():
 add('C2','P16','自由生成','历史模型，P16 按任务×权重固定','三批 RNG，详见 P16 报告','%s 对 %s'%(x.test,x.base),'raw/context/P16_experiment_summary.csv、raw/context/P16_component_ablation.md','src/report_stats.py','合理率差，百分点',300,'%.3f'%x.delta_pp,x.mechanism+'，区间按旧报告','%.1f 至 %.1f'%(x.lo_pp,x.hi_pp))
add('C2','P115','104 目标',m,seed,'C2 对 C0','logs/p115.log、raw/context/P115_summary.csv','scripts/replay_p115.py','合理率差，百分点','每臂2496','16.59','旧池，P113 有复用','12.30 至 21.23','B')
v=read('results/summary.csv');e=read('results/effects.csv')
for stage in ('old','new'):
 old=stage=='old';freq='P116' if old else 'P116 复现';source=(hist if old else 'raw/test/')+'pools.json'
 for layer,base,test,contrast,cat in [('pools','C0','C2','C2−C0','C2'),('selected','C','D','D−C','系统')]:
  z=v[(v.stage==stage)&(v.layer==layer)]
  for g in z.group.unique():
   r=z[z.group==g].set_index('arm')
   for k in (('valid','native','parsed','relax','unique_ratio','geometry','eform_hit','gap_hit','joint') if g=='all' else ['valid']):
    ci='描述性分组，未估计';key='pool' if layer=='pools' else 'selected'
    if g=='all':
     q=e[(e.stage==stage)&(e.layer==key)&(e.contrast==contrast)&(e.metric==k)]
     if len(q):ci='差值 %.7f 至 %.7f'%(q.iloc[0].low,q.iloc[0].high)
    if old and layer=='pools' and g in ('A','B'):ci='差值 %.7f 至 %.7f'%tuple(js('results/P116.json')['strata'][g]['ci95'])
    den=int(r.loc[base,'slots']);a,b=r.loc[base,k],r.loc[test,k]
    val='%d 到 %d，差 %+.5f 个百分点'%(a,b,100*(b-a)/den) if k!='geometry' else '%.8f 到 %.8f，相对 %+.4f%%'%(a,b,100*(b/a-1))
    add(cat,freq,('外部正式128' if old else '复用旧目标12')+'，层 '+str(g),m,seed if not str(g).isnumeric() else str(g),'C2 对 C0' if layer=='pools' else 'C2池 D4 对 D2',source,code,k+(' 池内均距' if k=='geometry' else ' 槽数，区间为比例差'),str(den)+' 槽或 '+str(den//(8 if layer=='pools' else 3))+' 池',val,'固定组成、形成能单属性输入，事后代理。新机仅技术复现',ci,'B' if old else 'C')
for k,n,res,source,lim in [('历史首越界','每臂3072','908 到 0；C0 EOS 745，数字159，其他4','results/historical_mask.csv','掩码违规不等于最终判退'),('采样秒','各3072','311.37 到 333.29',hist+'compute.csv','H20，非冷启动'),('P96 联合墙钟','6144','1494.02 s，独立4267，复用1831',hist+'evaluation/work/geometry_receipt.json','共享作业不能按臂平分'),('端点失败','各3072','见 figure_data/failures.csv','results/old_endpoints.csv','互斥末态'),('首块 logits','1248请求','165546/165546','results/historical_logits_replay.csv','与本次12目标无交集')]:
 add('C2','P116','正式128',m,seed,'C0、C2',source,'src/c2_replay.py，src/checktrace.py，src/report_stats.py',k,n,res,lim,level='B')
for k,n,res,file in [('同词元、有效标志相等','576','576、574','Thesis_04_C2_Reproduction.csv'),('三维匹配、字节相同','391 对共同有效','298、0','Thesis_04_C2_Reproduction.csv'),('采样计时','每臂288','17.90 与 20.39 秒','raw/test/timings.json'),('重构','576请求','436任务、132复用、8缺EOS，118.71秒','raw/test/evaluation/work/geometry_receipt.json'),('条件数','2 次新增判退','42.685、63.790','results/paired_diagnostics.csv')]:
 add('C2','复现','旧正式集12个目标',m,seed,'新旧配对',file,'src/cross.py，src/report_stats.py',k,n,res,'非新独立确认，不解释单一硬件因果',level='C')
add('C2','P116','正式128',m,seed,'C2 对 C0',hist+'evaluation/work/endpoint_records.json','src/verify.py','形成有限三维端点','每臂3072','2131 到2767','包括诊断几何拒绝，不等同合理 CIF')
bm='固定 SLICES 输入，生成权重不变，几何 S 模型'
for x in read('raw/context/P406_Paired_Effects.csv').itertuples():
 if x.candidate.endswith('original') and x.reference.endswith('serial') and x.stratum=='all' and x.metric in ('end_s','stage2_s'):
  add('B3','P406 '+x.protocol,'58持出',bm,'401406','original 对 serial','raw/context/P406_Paired_Effects.csv、results/P406/p406_per_case.csv','replay_original_p406.py，P401 analyze.py',x.metric+' 降时 %',x.n,'%.5f'%(100*x.effect),'Stage 2 仅可解子集','%.4f 至 %.4f'%(100*x.lo,100*x.hi))
add('B3','P406','58 持出',bm,'固定输入','原版 B3 对串行','results/P406/p406_per_case.csv','src/verify.py','轨迹与字节一致','各协议51可解','51/51','7 个族未交付')
for x in read('results/b3_contrasts.csv').itertuples():
 if x.metric not in ['wall_s','core_s','solver_s','solver_core_s'] or x.test not in ['B','A5']:continue
 fil={'W46':'raw/W46_raw.csv','W47':'raw/W47_raw.csv','fixed':'raw/fixed_raw.csv','new':'Thesis_04_B3_Reproduction.csv'}[x.stage]
 add('B3',x.stage+' '+x.protocol,'原生固定点3485' if x.stage=='fixed' else 'JVASP-12' if x.stage=='new' else 'JVASP-84',bm,'原始表 seed 或 raw/B3_config/roster.json，重抽470505',x.test+' 对 '+x.base,fil,'专项 src/stats.py，src/verify.py',x.metric+' 降幅 %',str(x.n)+' 组成','%.6f'%x.effect_pct,{'W46':'三轮中位，严格未过5%','W47':'复用 W46，单轮消融','fixed':'固定点，局部','new':'三轮中位，同核回调'}[x.stage],'%.6f 至 %.6f'%(x.lo,x.hi))
for x in read('raw/historical_exact_summary.csv').itertuples():
 if x.arm not in ['A5','A1','B','R','N']:continue
 add('B3',x.stage+' '+x.protocol,'确认84或同组复用',bm,'见原始表 seed',x.arm+' 对参考','raw/historical_exact_summary.csv、raw/'+x.stage+'_raw.csv','专项 src/stats.py','轨迹摘要、字节、结构匹配数',252 if x.stage=='W46' else 84,'%d、%d、%s'%(x.states,x.byte,'未另测' if pd.isna(x.structure_match) else str(int(x.structure_match))),'同协议，同环境')
for k,n,val,fil,lim in [('扰动点及梯度','12组成','16884/16884 与430/430','raw/new_perturb.csv','参考点复放'),('摘要与停止','144次','144/144','raw/new_state.csv','同协议'),('字节与双向匹配','72对','均72/72','raw/new_match.csv','同协议'),('定点误差','JVASP-8063，第2请求','目标3.41e-13，梯度3.41e-5','figure_data/fixed_trace.csv','不是自由轨迹'),('预算超支与半组','84×5','软超392，截断半组238，通用与B3均0','raw/budget.csv','B1为模拟'),('P403','15000上限','15022 与14985','raw/budget.csv','同输入，协议不同')]:
 add('B3','专项','原始运行及旧例',bm,'见 raw/B3_config 和专项包','B、T 及边界参照',fil,'专项 src/budget.py、stats.py、extra.py，src/report_stats.py',k,n,val,lim)
for x in read('Thesis_05_System_Performance.csv').itertuples():
 add('系统','I11 '+x.group,'8组成','MLE 9301',x.seed,'auto 对 fixed、six','raw/i11/i11-factorial.csv','src/report_stats.py','冷启动合理唯一 CIF/min 增量 %','24 重构槽','%.5f、%.5f'%(x.gain_fixed,x.gain_six),'仅对 fixed 逐组严大于10%')
for exp,name,file,comp in [('I11','formal','i11-factorial','fixed'),('I11','formal','i11-factorial','six'),('W48','W48','wave48','jit'),('W49-A','W49','wave49','S0')]:
 q=read('results/system_aggregate.csv');x=q[(q.stage==name)&(q.arm==comp)].iloc[0]
 add('系统',exp,'正式或强基线窗口','9301–9303' if exp=='W48' else '9301','原始 CSV 的 seed 或 seeds 列','I11 对 '+comp,'raw/i11/'+file+'.csv','src/report_stats.py','合并合理唯一吞吐增量 %',str(x.cells)+' 组次','%.6f'%x.gain,'合并值不可替代逐组线')
for exp,cf,n,what,val,src,stat,lim,ci in [('P410','A0 对 A3','各768提议，288输出','服务重放份/分','70.50 到52.92','results/P410.json','replay_original_p410.py','历史计时回放','未估计'),('P410','同池 B3 对 D01','各768','重构降时 %','C0 7.04，C2 10.93','results/P410.json','replay_original_p410.py','非系统吞吐','见 JSON b3_timing'),('P117','D4 对 D2','12对中6对双收敛','终态能差 eV/atom','+0.09329','raw/context/paired_effects.csv、raw/context/P117_Physical_Quality_Analysis.md','P117 原统计','MatterSim，非 DFT','0.04755 至 0.16146'),('Batch16','A4、A4E 对 D4','384池','均距','0.16345、0.16332 对 0.14767','raw/context/summary.csv','Batch16 选择重放','旧池再分析','见 raw/context/effects.csv'),('P118','MaxMin 对锚点随机','384池','均距差','0.04088','raw/context/ablation_effects.csv','P118 组件重放','非纯加性分解','0.03532 至 0.04670')]:
 add('系统',exp,'原协议子集',m if exp!='P117' else 'MatterSim',seed if exp!='P117' else '见原协议',cf,src,stat,what,n,val,lim,ci)
save('Thesis_07_Master_Evidence_Table',ms);save('Thesis_03_B3_Claim_Evidence',[e for e in ms if e['章节']=='B3'])
print('claims',len(ms))
