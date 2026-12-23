from pathlib import Path
import re,csv,html,base64
from markdown_it import MarkdownIt
here=Path(__file__).resolve().parent
base=here/'Full_Progress_20261223'
md=base.with_suffix('.md').read_text()
data=list(csv.DictReader((here/'../Innovation2_Progress.csv').open(encoding='utf-8-sig')))
assert len(data)==len({r['编号'] for r in data})==220
body=MarkdownIt("commonmark",{"html":False}).enable("table").render(md)
body=re.sub(r'<h2>(\d{2})',r'<h2 id="s\1">\1',body)
body=body.replace('<table>','<div class="scroll"><table>').replace('</table>','</table></div>')
img=base64.b64encode((here/'../Inversion_Audit_20261223/results/overview.png').read_bytes()).decode()
body=body.replace('<h2 id="s07">','<figure><img alt="三维反演预判的对数损失和跨拓扑泛化" src="data:image/png;base64,'+img+'"><figcaption>历史输出回放 · 三维反演预测的增量及泛化边界</figcaption></figure><h2 id="s07">')
head="""<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>材料逆向生成研究 | 2026.12.23 完整进度</title>
<style>
*{box-sizing:border-box}html{scroll-padding-top:76px}body{font:16px/1.85 system-ui,"Microsoft YaHei",sans-serif;color:#142e42;margin:auto;background:#f4f7f8}
nav{position:sticky;top:0;background:#123247;white-space:nowrap;overflow-x:auto;padding:12px;text-align:center;z-index:3}nav a{color:#f4f7f8;margin:0 10px;border:0;font-size:14px}
main{max-width:1060px;margin:auto;padding:3% 5%;background:white}h1{font-size:clamp(24px,3vw,37px);line-height:1.35;margin:14px 0}h1+p{color:#517182;font-size:14px}h1+p+p{border-left:5px solid #168677;background:#eef8f6;padding:18px 22px}h2{margin:2em 0 .8em;border-top:1px solid #d8e1e7;padding-top:1.4em;color:#006661;line-height:1.5;font-size:23px}h3{font-size:18px;margin-top:2em}a{color:#026788;text-decoration:none;border-bottom:1px solid #b5d1da}a:hover{color:#d48733}
.scroll{overflow:auto;margin:18px 0}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums;line-height:1.65}
th,td{padding:10px 12px;border-bottom:1px solid #d8e1e7;vertical-align:top}th{text-align:left;background:#1b465a;color:white;white-space:nowrap}tr:nth-child(even){background:#f4f8fa}
td:first-child{min-width:128px;font-weight:600}td{min-width:88px}li{margin-bottom:12px}ul{padding-left:1.5em}img{width:100%;height:auto}figure{margin:20px 0}figcaption,small{display:block;color:#557080;font-size:13px}figcaption{text-align:center}input,select{font:inherit;border-radius:5px;border:1px solid #a7b9c4;padding:6px 10px;background:white;color:#142e42;max-width:100%}input{width:50%}#rows td:nth-child(2){min-width:255px}#rows td:nth-child(3){min-width:220px;overflow-wrap:anywhere}summary{cursor:pointer;color:#065f67}details p{margin:6px 0}.search{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
@media(max-width:640px){body{font-size:15px}nav{text-align:left}main{padding:18px}th,td{padding:8px}input{width:100%}h2{font-size:20px}}
@media print{nav,.search{display:none}main{padding:0;max-width:none}body{font-size:10pt;background:white}table{font-size:8.5pt}td,th{min-width:0!important;padding:5px;white-space:normal;color:black}h2,h3{break-after:avoid}tr,figure{break-inside:avoid}.scroll{overflow:visible}#s08{break-before:page}}
</style><body><nav>"""
head+=''.join(f'<a href="#s{i:02d}">{s}</a>' for i,s in enumerate(['决策','C2','B3','D4 与 I11','历史探索','最新反证','论文资产','220 项台账'],1))+'</nav><main>'
appendix="""<h2 id="s08">08　Batch01–11 原型台账</h2>
<p>记录只涵盖前 11 批。点击原型名称可查看边界、来源和实现位置。早期批次判定与复核分列保留，计数包括未进开发和原诊断作废的项目。<a href="../Innovation2_Progress.csv">完整数据表</a></p>
<div class="search"><input aria-label="搜索原型" id="query" placeholder="搜索编号、机制或结论"><select id="filter" aria-label="进度筛选"><option value="">全部进度</option>"""
esc=html.escape
appendix+=''.join('<option>'+esc(s)+'</option>' for s in sorted({x['进度'] for x in data}))
appendix+='</select><span id="count">220 / 220</span></div><div class="scroll"><table><thead><tr><th>编号与进度</th><th>原型和实现机制</th><th>复核记录</th></tr></thead><tbody id="rows">'
for row in data:
    r={k:esc(v) for k,v in row.items()}
    extra=''.join(f'<p><b>{k}</b>　{r[k]}</p>' for k in ['批次主题','边界与风险','来源','论文','源码相对experiments'] if r[k])
    appendix+=f"""<tr data-state="{r['进度']}"><td>{r['编号']}<br>{r['进度']}<small>原批 {r['原批判定']}</small></td>
<td><details><summary>{r['名称']}</summary>{extra}</details>{r['实现机制']}</td><td>{r['原因与复核']}</td></tr>"""
appendix+="""</tbody></table></div></main>
<script>
const field=document.getElementById('query'),filter=document.getElementById('filter'),rows=Array.from(document.querySelectorAll('#rows tr'));
function update(){let q=field.value.trim().toLowerCase(),n=0; for(const row of rows){row.hidden=!!((filter.value && filter.value!==row.dataset.state)||!row.textContent.toLowerCase().includes(q)); if(!row.hidden)n++}document.getElementById('count').textContent=n+' / '+rows.length}
field.oninput=filter.onchange=update;
</script></body></html>"""
page=head+body+appendix
for uri in re.findall(r'href="([^"]+)"',page):
    if uri.startswith('#'): assert 'id="'+uri[1:]+'"' in page,uri
    else: assert (here/uri).exists(),uri
base.with_suffix('.html').write_text(page)
print(len(data),'prototypes,',len(re.findall('href="',page)), 'links verified')
