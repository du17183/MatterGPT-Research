from pathlib import Path as P
import os,csv,json,hashlib,shutil
R,X,A,V,U,E,S,T,UP=[P(os.environ[k]) for k in 'R X A V U E S T UP'.split()]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2097152),b''):h.update(b)
 return h.hexdigest()
rows=[]
def save(k,g,b,*globs):
 for glob in globs:
  fs=sorted(x for x in b.glob(glob) if x.is_file() and '__pycache__' not in x.parts)
  if not fs:print('unresolved',k,glob);continue
  for p in fs:
   fmt=str(p.relative_to(R));rows.append([k,g,fmt,p.stat().st_size,sha(p)])
save('项目阶段裁决','按阶段读取，旧快照不替代专项结论',R/'outputs','innovation2-progress/Full_Progress_20261218.*','Innovation2_Progress.*','rebuild_report/*.md','thesis-r2/*')
save('R2','原压缩包校验后解压，各文件另见 R2_source',T,'raw/r2/manuscript/**/*')
save('MatterGPT 及 SLICES','v4.0.2 模型、编码、重构及松弛',UP,'MatterGPT/1_train_generate/*.py','src/slices/*.py')
save('P93 · MLE','冻结 P116 两臂共用，9301–9303 step 2000',V,'P93_*/runs/930[123]/training/MLE/step_2000.pt')
save('P100 · 词表','183 词，索引与权重绑定',A,'P100_*/manifests/vocabulary.json')
save('C0/C1/N1/N2/C2/C3','P15 状态机与 P16 组件消融',A.parent,'p15_*/src/constraints.py','scripts/evaluate.py','experiments/P16_constraint*/src/*.py','experiments/P16_constraint*/reports/*')
stages={30:'C2 缓存掩码及消融',38:'三维距离',65:'E3 代表匹配',76:'ALIGNN',81:'D20000 身份与划分',95:'几何调用',96:'D01 参考重构',97:'P0 质量代理',108:'B2 连续批处理',110:'属性绑定',111:'D2/D3/D4 选择与 E3',115:'C0 与 C2 配对',116:'外部目标冻结分析',117:'物理复评',118:'C2 与 D4 消融',396:'原 B3 及预算',401:'P401–406 冻结 B3 与对照',407:'P410 固定服务回放'}
for i,n in stages.items():
 p=next(A.glob('P30_constrained_curriculum' if i==30 else 'P%d_*'%i));save('P%d'%i,n,p,'src/*.py' if i!=81 else 'manifests/*')
 for folder in ('manifests','reports','config','inference'):
  if (p/folder).is_dir() and i!=81 and any(x.is_file() for x in (p/folder).iterdir()):save('P%d'%i,n,p,folder+'/*')
 if i in [117,118]:save('P%d'%i,n,p,'*.md','data/*.csv')
for i in [115,116]:
 p=next(V.glob('P%d_*'%i));save('P%d'%i,'历史独立性按当时锁定范围，正式池与先导分离',p,'manifests/*','data/test/*.csv','data/test/*.json','data/test/evaluation/work/*receipt.json','reports/*','data/pilot/*receipt.json')
save('P406','P405 独立确认，58 组成',V,'P401*/P406*/*.csv','P401*/src/*.c','P401*/manifests/*')
save('P410','综合回放与计时',V,'P407*/manifests/*')
save('迁移清单','全文件原 SHA 链',V.parent,'_migration_manifest_p4*.csv')
save('MP-20 / D20000','CDVAE MP-20 训练表及认证锚点与重编码',E/'innovation2-q09','data/*','raw/token_audit.json','reports/Q09A*')
save('清洁来源','20,000 来源，771 隔离，19,229 干净来源',E,'innovation2-batch12/data/*.json','innovation2-batch12/data/quarantine.csv','innovation2-batch13/data/attribution.csv','innovation2-batch14/data/clean.csv','innovation2-batch14/data/dataset.json')
for k,g in [('i11-factorial','I11 正式验收'),('wave48','系统强基线'),('wave49','I11 固定共享'),('b3-confirmation-wave46','B3 独立确认'),('b3-ablation-wave47','B3 机制消融')]:
 p=E/('innovation2-'+k);save(k,g,p,'config/*','src/*.py','raw/*.csv' if (p/'raw/timing.csv').exists() else 'W*_SHA256SUMS')
save('Batch16','集合选择强对照，同池再利用',E/'innovation2-batch16','results/*.csv','src/*.py','*.md')
save('B3 专项','独立 12 组成、144 次；压缩包内保留原始收据',S,'config/*','B3_*','results/*.csv','src/*')
save('本轮','代表目标与程序预锁',T,'config/panel.csv','config/jobs.json','config/pre.sha256','config/lock.json','config/targets.json','raw/test/generated.json','raw/test/evaluation/work/endpoint_records.json','raw/test/pools.json')
with open('Thesis_01_Code_Data_Map.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['实验或资产','身份及作用','相对项目根路径','字节','SHA256']);w.writerows(rows)
print('map',len(rows))
c=P('raw/context')
for glob in ['P16_constraint*/reports/P16*ablation.md','P16_constraint*/reports/P16_experiment_summary.csv','P117*/*.md','P117*/data/paired_effects.csv','P118*/*.md','P30*curr*/reports/P30_decision.md','P401*/P406*/*.csv','P401*/P406*/*Decision.md']:
 for p in A.glob(glob):shutil.copy(p,c/('P115_summary.csv' if p.name=='summary.csv' else p.name))
for glob in ['P115*/reports/*.md','P116*/reports/*.md','P115*/data/test/summary.csv','P401*/P406*/*.csv']:
 for p in V.glob(glob):shutil.copy(p,c/('P115_summary.csv' if p.name=='summary.csv' else p.name))
for d in ['i11-factorial','wave48','wave49']:
 for z in ['report','config','src']:
  dest=P('raw/i11')/d/z;dest.mkdir(exist_ok=True,parents=True)
  for p in (E/('innovation2-'+d)/z).glob('*'):
   if p.is_file() and p.suffix in ('.py','.md','.json','.sha256'):shutil.copy(p,dest/p.name)
for p in [E/'innovation2-q09/reports/Q09A_Training_Data_Recovery.md',E/'innovation2-q09/raw/token_audit.json',E/'innovation2-batch12/data/quarantine.csv',E/'innovation2-batch14/data/clean.csv']:shutil.copy(p,c/('P115_summary.csv' if p.name=='summary.csv' else p.name))
print('clean',sum(1 for x in csv.DictReader((c/'clean.csv').open())))
p=E/'innovation2-q09/data/mp20-public-train.csv';print('MP',sum(1 for x in csv.DictReader(p.open())),sha(p))
print('D',len(json.loads((p.parent/'D20000_reencoding_candidate_rows.json').read_text())))
