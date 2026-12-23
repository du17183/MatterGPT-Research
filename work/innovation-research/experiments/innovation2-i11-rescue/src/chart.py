"""Portable HTML figure with no external requests or executable scripts."""
from tables import *
from html import escape
def render():
 f=u['formal'];r=rows('formal')
 def count(k):return sum(d[k] for d in f['per_block'].values())
 s=f['sums']['auto']
 fig='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>I11 正式六组 · 配对复核</title>
<style>*{box-sizing:border-box}body{background:#f2f4f6;color:#132c40;margin:auto;font:16px/1.65 system-ui,sans-serif;max-width:1080px;padding:4vw 2vw}main{background:white;border:1px solid #dae4e7;padding:3vw;border-radius:16px}h1{line-height:1.25;font-size:clamp(24px,4vw,36px);margin:6px 0}h2{font-size:20px}p{color:#475c69}small{color:#216759;font-weight:700}.tops{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:14px;margin:23px 0 30px}.tops div{background:#eef6f4;border-radius:10px;padding:12px}strong{display:block;font-size:26px}details{border-top:1px solid #dee7e7;padding:12px 0}summary{cursor:pointer;font-weight:650}section{overflow:auto}table{width:100%;border-spacing:0;font-size:14px;font-variant-numeric:tabular-nums;min-width:690px}th,td{text-align:right;white-space:nowrap;border-bottom:1px solid #e8eeee;padding:9px 6px}.bar{width:26%}.range{position:relative;background:#edf2f3;height:15px;border-radius:3px}.line{position:absolute;height:25px;top:-5px;border-left:1px solid #445864}.perf{position:absolute;height:15px}.good{color:#006550}.bad{color:#ab4326}.mid{color:#245683}th:first-child,td:first-child{text-align:left}footer{font-size:13px;color:#40556e;margin:16px 0}summary::marker{color:#216759}</style><main>
<small>BATCH 04　/　I11　·　RTX 4090　·　48 个独立组成</small><h1>自动依赖选择的完整交付表现</h1><p>每组 8 个组成，每个组成 3 个 B3 槽。计时从流水线冷启动到最后 D4 交付。主基线为固定共享快版。</p>'''
 fig+='<div class="tops">'+''.join(f'<div>{k}<strong>{v}</strong></div>' for k,v in [('对固定严格过 10%',str(count('speed'))+'/6'),('质量护栏通过',str(count('quality'))+'/6'),('合理唯一 CIF',str(s['unique'])+'/144'),('合并 CIF/min',f"{s['rate']:.2f}")])+'</div><h2>逐组吞吐差值</h2><p>点击展开各对照。交付量与耗时均按“对照 → 自动版”显示。柱从零开始，主基线图另标出 10% 门槛。其余面板用于解释收益来源。</p>'
 for n in ['fixed','six','prior','ordinary','manual']:
  e=f['effects'][n];g=e['gains'];low=min(-2,math.floor(min(g))-1);high=max(5,math.ceil(max(g))+1,12 if n=='fixed' else 0)
  def x(a):return (a-low)*100/(high-low)
  fig+=f'<details{" open" if n in ["fixed","six"] else ""}><summary>相对{labels[n]}　合并 {e["pooled"]:+.2f}%　·　胜 {e["wins"]}/6 组</summary><section><table><thead><tr><th>组</th><th>交付</th><th>耗时（秒）</th><th>CIF/min</th><th class="bar">增量</th><th>变化</th></tr></thead><tbody>'
  for (z,t),y in zip(r.items(),g,strict=True):
   a=t[n];b=t['auto'];c='good' if y>(10 if n=='fixed' else 0) else 'bad'
   fig+=f'<tr><td>{label(z)}</td><td>{a["unique"]} → {b["unique"]}</td><td>{a["seconds"]:.2f} → {b["seconds"]:.2f}</td><td>{a["rate"]:.1f} → {b["rate"]:.1f}</td><td><div class="range"><div class="perf" style="left:{min(x(0),x(y))}%;width:{abs(x(y)-x(0))}%;background:{"#1b8876" if c=="good" else "#ce6638"}"></div><div class="line" style="left:{x(0)}%"></div>'
   if n=='fixed':fig+=f'<div class="line" style="left:{x(10)}%;border-style:dashed;border-width:0 0 0 2px"></div>'
   fig+=f'</div></td><td class="{c}">{y:+.2f}%</td></tr>'
  fig+=f'</tbody></table></section><footer>组间配对重抽样 95% 描述区间 [{e["lo"]:+.2f}%, {e["hi"]:+.2f}%]。每臂每组只测一次。</footer></details>'
 fig+='<h2>固定共享快版 → 自动版的质量检查</h2><section><table><tr><th>组</th><th>合理 CIF</th><th>形成能</th><th>带隙</th><th>联合唯一</th><th>质量护栏</th></tr>'
 for z,t in r.items():
  fig+='<tr><td>'+label(z)+'</td>'+''.join(f'<td>{t["fixed"][k]} → {t["auto"][k]}</td>' for k in ['valid','eform','gap','joint'])+'<td>'+('通过' if f['per_block'][z]['quality'] else '未通过')+'</td></tr>'
 fig+='</table></section><footer>固定共享快版使用原 3 候选。其余 5 个版本固定 6 候选，候选与物理输出按同一随机带核验。跨组汇总不替代单组达标。依赖选择只用 CPU 校准，正式组不参与调参。</footer></main></html>'
 return fig
if __name__=='__main__':(F/'Paired.html').write_text(render())
