import csv,collections
from pathlib import Path as P
f='05_Mismatch_93_Analysis.csv'
def rows(fn):return list(csv.DictReader(open(fn,encoding='utf-8-sig')))
a=[v for v in rows('results/Cross_391.csv') if v['fit']=='False']
assert len(a)==93
for v in a:
 assert all(v[k]=='True' for k in ['same_comp','site_order_equal','same_graph','same_input']) and v['old_sites']==v['new_sites']
 d=v['changed_calls']=='True' or v['changed_nit']=='True'
 v.update(A='字节不同，结构对象亦未匹配，纯格式不足解释',B='双向未过，关闭原胞亦未恢复' if v['no_primitive']=='False' else '需核原胞',C='宽容差恢复' if v['combined']=='True' else '试验容差仍不通过',D='求解计数变化，首次差异未知' if d else '计数同，路径未知',E='宽容差后仍不等价' if v['combined']=='False' else '依赖阈值',F='旧轨迹、两端目标终值及首次分歧缺记录',same_stop=v['old_stop']==v['new_stop'],same_primitive_size=v['old_primitive_size']==v['new_primitive_size'])
 for field in ['old_relaxed','new_relaxed','old_stop','new_stop']:
  if not v[field]:v[field]='UNKNOWN'
with open(f,'w',encoding='utf-8-sig') as fp:
 w=csv.DictWriter(fp,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
print(collections.Counter(v['D'] for v in a))
print(collections.Counter((v['old_relaxed'],v['new_relaxed']) for v in a))
