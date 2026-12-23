"""Interactive offline data sheet. Native details, no javascript or remote assets."""
from publish import *
def grid(head,lines):
 return '<section><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in lines)+'</tbody></table></section>'
def bar(v,lo,hi,line=None):
 x=lambda a:(a-lo)/(hi-lo)*100
 z=min(x(v),x(0))
 c='#158270' if v>(line or 0) else '#cb592b'
 marks=[0] if not line else [0,line]
 return f'<div class="range"><div style="left:{z}%;width:{abs(x(v)-x(0))}%;background:{c}"></div>'+''.join(f'<i style="left:{x(q)}%"></i>' for q in marks)+'</div>'
def panel():
 passes=sum(gate(r)['performance'] and gate(r)['quality'] for r in f.values())
 gmetric=[('速度与质量通过',f'{passes}/12'),('相对固定版',pct1(h['fixed']['net'])),('相对同预算',pct1(h['six']['net'])),('相对普通延迟',pct1(h['ordinary']['net']))]
 a='<div class="metrics">'+''.join(f'<div>{k}<b>{v}</b></div>' for k,v in gmetric)+'</div>'
 a+='<h2>三项机制分别节约了多少时间？</h2><p>单位为秒/组。固定另外两项后计算开关差值，四种背景等权平均。正值表示更快，负值表示更慢。</p>'
 leg={'D':'D4 共享预加载','P':'P0 专用计算','C':'自动依赖裁剪'}
 data={j:eff[j+'_average'] for j in 'DPC'}
 ar=[x for a1 in data.values() for x in a1['by_load'].values()]
 lo=min(0,min(ar))-.07;hi=max(ar)+.07
 a+=grid(['方法','轻负载','中负载','重负载','总均值','95% 区间'],[[leg[j]]+[bar(v,lo,hi)+sgn(v) for v in d['by_load'].values()]+[sgn(d['mean']),ci(d['lohi'])] for j,d in data.items()])
 a+='<h2>每个组成组单独验收</h2><p>虚线标出相对固定版必须严格超过的 10%。组号后的 1、2 表示两套种子，重复测量另列。点击下方对照可展开消融。</p>'
 hi=max(gate(g)['gain_fixed'] for g in f.values())+4;lo=min(0,min(gate(g)['gain_fixed'] for g in f.values()))-2
 lines=[]
 for z in sorted(f):
  g=f[z];x=g['auto'];a1=gate(g);p=a1['gain_fixed']
  lines.append([tag(z),loads[x['load']],pair(g,'unique'),f"{g['fixed']['seconds']:.2f} → {x['seconds']:.2f}",bar(p,lo,hi,10),pct1(p),pct1(a1['gain_six']),'通过' if a1['quality'] else '未过'])
 a+=grid(['组轮','负载','合理唯一','秒','对固定版','对固定版','对原六','质量'],lines)
 a+='<h2>与同预算方法逐项比较</h2>'
 for n in ['ordinary','dp','dc','pc','d','p','c','six']:
  a+=f'<details{" open" if n=="ordinary" else ""}><summary>完整方案对 {labels[n]}　{pct1(h[n]["net"])}　·　胜 {h[n]["wins"]}/12</summary><p>合并吞吐差的配对区间为 {ci(h[n]["lohi"],"%")}。</p>'
  a+=grid(['组轮','对照秒','完整秒','节省秒','对照份/分','完整份/分','吞吐增益'],[[tag(z),sec(g[n]['seconds']),sec(g['auto']['seconds']),sgn(g[n]['seconds']-g['auto']['seconds']),f"{g[n]['rate']:.2f}",f"{g['auto']['rate']:.2f}",pct1(pct(g['auto']['rate'],g[n]['rate']))] for z,g in sorted(f.items())])+'</details>'
 a+='<details><summary>同一随机带重复冷启动</summary>'+grid(['组','版本','初次秒','复测秒','差秒','复测对固定版'],[[q['block'].split(':')[0][-1].upper(),labels[q['arm']],sec(q['first']),sec(q['repeat']),sgn(q['delta']),pct1(q['vs_fixed'])] for q in s['repeat']])+'</details>'
 return a
style="""body{font:15px/1.6 system-ui,sans-serif;max-width:1100px;padding:3vw;margin:auto;background:#eef3f7;color:#19334a}main{padding:3vw;background:white;border-radius:18px}header{letter-spacing:1.8px;font-size:12px;font-weight:800;color:#126858}h1{font-size:clamp(24px,3vw,36px);margin:9px 0 0}h2{font-size:20px;margin:30px 0 6px}p,footer{color:#526576}p{margin:7px 0 17px}summary{cursor:pointer;font-weight:600;color:#185749;padding:11px 0}section{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums;text-align:right}td,th{padding:9px;white-space:nowrap;border-bottom:1px solid #dee8ef}th{background:#f2f5f9}td:first-child,th:first-child{text-align:left}tr:hover td{background:#f7fafb}.range{position:relative;min-width:91px;background:#edf1f5;height:12px}.range div{height:12px;position:absolute}.range i{position:absolute;height:17px;top:-2px;border-left:1px solid #9cafbc}.range i+i{border-left:2px dashed #2f4b67}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:12px}.metrics div{background:#edf6f3;color:#12564d;padding:14px;border-radius:10px}b{display:block;font-size:25px}details{border-top:1px solid #dee8ef;padding:3px}footer{font-size:13px;margin-top:20px}"""
html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>I11 三因素配对复验</title><style>'+style+'</style><main><header>BATCH04 I11　/　RTX 4090　/　48 个新组成</header><h1>冷启动到 D4 的两轮独立复验</h1><p>6 组 × 2 套种子 · 10 种方法 · 每组成 3 个 B3 槽。固定版保留原 3 候选，其余各臂 6 候选。</p>'+panel()+'<footer>两轮重复使用相同的 48 个组成。按原组配对重抽样，95% 描述性区间。不同输入负载均来自同一台主机。正式验收只按每组结果执行，跨组汇总用于解释差异。</footer></main></html>'
(R/'Explore.html').write_text(html)
