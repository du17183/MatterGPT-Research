"""Interactive standalone report. Native HTML inputs, local CSS, no network calls."""
from report49 import *
from html.parser import HTMLParser
def main():
 z=read(A/'effects.json')
 panels=rows('panels.csv');info=z['descriptive'];fx=z['contrasts']
 opts={'pct':('组合吞吐增幅','以强基线 S0 为分母。正值代表 S3 的合理唯一 CIF/min 更高。'),
 'G':('组合节时','S0 减 S3。正值代表每个冷启动批次完成得更早。'),
 'P':('P0 推理贡献','同一导入策略下，将通用推理优化换为 freeze。两种导入条件等权。'),
 'C':('导入策略贡献','同一推理方式下，将普通延迟换为原自动方案。包含绘图能力开关。')}
 text=['''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>W49-A · 两因素归因</title><style>
body{font:16px/1.55 system-ui,sans-serif;font-variant-numeric:tabular-nums;color:#203944;background:#f5f6f2;margin:0}main{max-width:1020px;padding:28px 3%;margin:auto}
h1{font-size:clamp(25px,4vw,42px);line-height:1.3;margin:12px 0}h2{font-size:20px}.stripe{font:700 13px monospace;letter-spacing:.1em;color:#206358}.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));border-block:1px solid #c2ceca;padding:14px 0;gap:12px}
b{display:block;font-size:27px;color:#065e59}.warn{color:#99401b}.note{color:#54656d;font-size:14px;max-width:890px}input{position:absolute;opacity:0}label{display:inline-block;background:white;border:1px solid #98aeac;margin:3px 4px 2px 0;padding:7px 14px;border-radius:4px;cursor:pointer}
input:checked+label{background:#174d53;color:white}input:focus-visible+label{outline:3px solid #2c687a}
section{display:none}.scroll{overflow-x:auto}table{width:100%;background:white;white-space:nowrap;border-collapse:collapse}th,td{text-align:right;padding:7px 10px;font-size:14px;border-bottom:1px solid #e7ece8}
th{color:#384f58;background:#e5ece8}tr:hover{background:#eff6f0}td:first-child,th:first-child{text-align:left}
.big{border-top:2px solid #a8b7b9}.bar{height:12px;background:#eef1f1;position:relative;min-width:180px}.bar i,.bar span{position:absolute;top:0;bottom:0}.bar span{width:1px;background:#4f6061;left:50%}.bar i{background:#1e8174}.bar i.rev{background:#bd6137}.pos{color:#106453}.neg{color:#a6451c}details{margin-top:18px}summary{font-weight:bold;cursor:pointer}
@media print{section{display:block!important;break-inside:avoid}label{display:none}*{print-color-adjust:exact}}
''']
 for key in opts:text.append(f'#{key}:checked~#tab{key}'+'{display:block}')
 text.append('''</style></head><body><main><div class="stripe">W49-A / 4090 / 2 × 2</div><h1>同一条生成轨迹，哪一步省了时间？</h1><p>固定 D4 共享、六候选和三个 B3 槽。12 个独立面板，144 个不同组成。正反各跑一次，共 96 次冷启动。四臂输出核对一致。</p><div class="stats">''')
 for name,q in [('8 组成档','n08'),('16 组成档','n16'),('合并吞吐变化','overall')]:
  v=info[q]['gain'];s='warn' if v<0 else 'pos';text.append(f'<div>{name}<b class="{s}">{v:+.2f}%</b></div>')
 text.append(f"""<div>每遍合理唯一 CIF<b>{int(rows('totals.csv')[0]['unique'])//2} 份</b></div></div>
 <p class="note">S0 通用优化和普通延迟　·　S1 仅换成 freeze　·　S2 仅切换导入策略　·　S3 两项同时切换。负值表示变慢，正值表示加速。重复测量保持同一条随机带。</p>""")
 for key,(label,desc) in opts.items():
  tag='checked' if key=='pct' else ''
  text.append(f'<input id="{key}" type="radio" name="mode" {tag}><label for="{key}">{label}</label>')
 for key,(label,desc) in opts.items():
  unit='%' if key=='pct' else ' 秒';mx=max(abs(float(r[key])) for r in panels)*1.06
  text.append(f"""<section id="tab{key}"><h2>{label}</h2><p class="note">{desc} 图形以零为中线，左右等比例。星号标出发生过控制进程中断的面板。</p><div class="scroll"><table><tr><th>面板</th><th>交付份数</th><th>首遍吞吐变化</th><th>反序吞吐变化</th><th>两遍{label}</th><th>慢 ← 0 → 快</th></tr>""")
  for r in panels:
   k=r['block'];cls='big' if k=='n16-a' else '';tag='*' if k in ('n16-a','n16-c') else ''
   val=float(r[key]);start=50+min(0,val)*50/mx;w=abs(val)*50/mx
   color='neg' if val<0 else 'pos';bc='rev' if val<0 else ''
   text.append(f"""<tr class="{cls}"><td>{k}{tag}</td><td>{r['U']}</td><td>{float(r['pct1']):+.2f}%</td><td>{float(r['pct2']):+.2f}%</td><td class="{color}"><strong>{val:+.3f}{unit}</strong></td><td><div class="bar"><i class="{bc}" style="left:{start:.3f}%;width:{w:.3f}%"></i><span></span></div></td></tr>""")
  text.append('</table></div></section>')
 text.append('''<details open><summary>证据强度与边界</summary><div class="scroll"><table><tr><th>效应</th><th>均秒</th><th>分层 95% 描述区间</th><th>正向面板</th><th>达到预注册条件</th></tr>''')
 for k in ('G','P','C'):
  v=fx[k]
  text.append(f"""<tr><td>{opts[k][0]}</td><td>{v['mean']:+.4f}</td><td>{v['lo']:+.4f} 至 {v['hi']:+.4f}</td><td>{v['positive']}/12</td><td>{'是' if v['criterion'] else '否'}</td></tr>""")
 text.append('''</table></div><p class="note">条件包括两种规模和两遍均为正、分层区间下界大于零，且经三项 Holm 校正的双侧翻转比例小于 0.05。该条件只用于后续研究决策。导入对照还包含绘图能力探测的差异，无法独立证明自动搜索带来的收益。历史正式六组门槛保持原样。</p></details></main></body></html>''')
 html='\n'.join(text)
 assert html.count('class="bar"')==48 and html.count('type="radio"')==4 and '<script' not in html
 HTMLParser().feed(html)
 (R/'W49A_Overview.html').write_text(html)
if __name__=='__main__':main()
