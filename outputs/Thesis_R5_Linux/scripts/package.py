from pathlib import Path as P
import re,glob,csv,hashlib,zipfile,sys
def sha(f):return hashlib.sha256(P(f).read_bytes()).hexdigest()
def bundle(name,files,manifest=True):
 with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
  for f in sorted(files):z.write(f)
  if manifest:z.writestr('SHA256SUMS',''.join(sha(f)+'  '+f+'\n' for f in sorted(files)))
 with zipfile.ZipFile(name) as z:assert z.testzip()==None
 print(name,len(files),P(name).stat().st_size)
def paths(patterns):return {f for pat in patterns.split() for f in glob.glob(pat) if P(f).is_file()}
fig=set()
with open('docs/Figures.csv','w',encoding='utf-8-sig')as f:
 w=csv.writer(f);w.writerow(['编号','中文图题','可编辑图','绘图脚本','依据或图表数据'])
 data={'route':'第1、3、4、5章流程','01':'模型实现与配置','02':'第五章系统流程','03_04':'端点域与覆盖下界','tokens':'ScGePt.csv / paired_trace.json','05':'algorithms/decode.tex','06':'failures.csv','factor':'factorial.csv','07_09':'summary.csv','10_11':'差分求值依赖','12_13':'几何求值和回填伪代码','matrix':'四维差分的代数例子','14':'fixed_trace.csv','15':'37 行一组，预算 15000 的算例','17':'contrasts.csv','18':'consistency.csv','19':'contrasts.csv','20_21_22':'同池选择规则','23':'执行策略对照','24':'system.csv','25':'example.json / example.cif / checked.json','cross':'cross.csv'}
 for p in sorted(P('chapters').glob('*.tex')):
  for i,(k,cap) in enumerate(re.findall(r'\\includegraphics\[.*?\]\{figures/(\w+).pdf\}\s*\\bicaption\{([^}]+)',p.read_text()),1):
   fn='methods' if k in ['route','01','02','03_04','tokens','12_13','05','10_11','15','matrix','20_21_22','23'] else 'additions' if k in ['factor','cross'] else 'phase1'
   w.writerow(['图'+p.stem[-1]+'-'+str(i),cap,'figures/'+k+'.svg','figure_sources/'+fn+'.py',data[k]])
   fig.update('figures/'+k+ext for ext in ['.pdf','.svg'])
assert len(fig)==44
base=paths('licenses/* scripts/sourcehan_r5.py *.tex *.bib *.cls compile.sh build_all.sh scripts/fonts.sh scripts/font_config.py scripts/register.json scripts/security.xml scripts/wrun.sh scripts/word.py scripts/pages.py scripts/pages_word.py scripts/font_proof.py BUILD.md frontmatter/*.tex chapters/*.tex appendix/*.tex tables/*.tex algorithms/*.tex images/*.png figure_sources/*.py figure_data/* docs/Figures.csv docs/Reference_Verification.csv')|fig
stem='thesis_revision5'
if 'final' not in sys.argv:bundle(stem+'_latex.zip',base)
else:
 core=paths(stem+'*.docx '+stem+'*.pdf')
 assert len(core)==4
 bundle(stem+'_blind.zip',{s for s in core if '_blind' in s},False)
 assert all(sha(p)==hashlib.sha256(zipfile.ZipFile(stem+'_latex.zip').read(p)).hexdigest() for p in base)
 pack=core|base|paths('docs/*.md docs/*.csv docs/*.json docs/metadata/*.json results/*.csv results/*.txt results/FontList.json results/*.jpg results/font_sample.pdf evidence/*.csv logs/evidence.txt scripts/register.json scripts/word.py scripts/pages_word.py scripts/wrun.sh scripts/pages.py scripts/check.py scripts/package.py scripts/refs.py scripts/evidence.py scripts/paired_trace.py README.md scripts/inputs.sh scripts/*_r5.py scripts/prompt_audit.py scripts/spacegroup_outputs.py scripts/check_bibliography.py logs/output_sg.log')
 pack.discard("results/pages_a0.csv")
 bundle(stem+'_complete.zip',pack)
 P('SHA256SUMS').write_text(''.join(sha(x)+'  '+x+'\n' for x in sorted(pack|paths(stem+'*.zip SourceHanSC_fonts.zip'))))

