from common import *
def make():
 out=[]
 for co in ['P115','P116']:
  out+=[f'### {co} C2','', '|方法|均距|最短对均值|簇覆盖 %|E3 覆盖 %|合理 / 唯一|形成能 %|带隙 %|联合 %|零联合目标|微秒/池|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
  for r in csvs(R/'summary.csv'):
   if r['cohort']!=co or r['decode']!='C2':continue
   pct=lambda k:f"{100*float(r[k]):.2f}"
   out.append('|'+ '|'.join([r['method'],f"{float(r['geometry']):.6f}",f"{float(r['minimum']):.6f}",pct('cluster_coverage'),pct('e3_coverage'),r['valid_count']+' / '+r['unique_ratio_count'],pct('eform_hit'),pct('gap_hit'),pct('joint'),r['targets_zero'],f"{float(r['us_p50']):.2f}"])+'|')
  out.append('')
 return '\n'.join(out)
if __name__=='__main__':
 doc=B/'Batch16_Algorithm_Comparison.md'
 before,mid,after=doc.read_text().split('<!-- tables -->')
 doc.write_text(before+'<!-- tables -->\n'+make()+'\n<!-- tables -->'+after)
