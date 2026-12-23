"""Offline paired timing view with no network requests."""
from assess import *
import html
def main():
 av=read(A/'blocks.json')
 title="I11 · 冷启动至 D4"
 tags={'dev':'开发','confirm':'独立确认','formal':'正式已完成组'}
 data=[]
 for key,arms in av.items():
  if not all(m in arms for m in ('I11','ancestor','fixed','six','mle')):continue
  phase=key.split('-')[0]
  d=arms['I11']
  data.append(dict(key=key,stage=tags[phase],phase=phase,arms={n:{k:v[k] for k in ['seconds','rate','unique','valid','gap','eform','joint']} for n,v in arms.items()}))
 body="""<!doctype html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
 <title>Batch03 · 交付效率</title>
 <style>
 body{font:16px/1.6 system-ui,sans-serif;margin:auto;max-width:1090px;background:#faf9f5;color:#182d39;padding:4vw}
 h1{font-size:clamp(26px,3.4vw,40px);margin:8px 0}h2{font-size:23px}small{color:#466475;letter-spacing:.08em}
 button{background:transparent;color:#294453;border:1px solid #9faeb0;border-radius:7px;padding:9px 14px;margin:3px;font-size:15px}
 button:hover{cursor:pointer;background:#e6f1ed}button[aria-pressed=true]{color:white;background:#184b51}
 .card{margin:28px 0;background:white;border:1px solid #e3e1d7;padding:10px 24px 24px;border-radius:12px;overflow:auto}
 .bar{height:12px;background:#14786a;border-radius:0 4px 4px 0;min-width:1px}.line{display:grid;grid-template-columns:95px minmax(160px,1fr) 94px;gap:10px;align-items:center;min-width:420px;margin:10px 0}
 .line>span:last-child{text-align:right}.ref{background:#92a5b2}p{max-width:850px}table{border-collapse:collapse;min-width:780px;width:100%;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:9px;border-bottom:1px solid #eee}td:first-child,th:first-child{text-align:left}th{font-size:14px;color:#455764}a{color:#00685d}
 .gain{color:#016854;font-weight:650}.loss{color:#a5412f;font-weight:650}
 </style></head>
 <body><small>MATTERGPT / SLICES　 ·　 BATCH 04　 ·　 I11</small>
 <h1>从冷启动到结构交付</h1>
 <p>切换参照可分离原六候选的效率变化与相对固定共享快版的系统变化。所有对照保留每组成三个重构槽。仅延迟导入的单项对照在开发阶段运行。第三批 I11 在所有纳入联合执行的阶段均运行。</p><p>A 组原六候选超时，正式验收未通过。B 组原六候选冷启动异常，保留实测值，不能据此推断通常加速幅度。逐组验收以固定共享快版为准。每组吞吐须严格提高 10% 以上，质量护栏也须逐项满足。<a href="Batch04_Final_Review.md">逐项核查</a></p>
 <div id="buttons"></div><div id="view"></div>
 <p>合理唯一产出按每个组成的 E3 类别统计，跨随机带不做合并去重。交付速率为交付总量除以完整总时长。表内“联合”为两项属性同时命中的合理唯一类。正式验收按逐组相对固定共享快版严格超过 10% 及质量护栏判断。</p>
 <a href="Batch03_GO_STOP_Decision.md">阶段判定</a>　<a href="Batch03_Factorial.md">消融数据</a>　<a href="raw/blocks.json">原始统计</a>
 <script>
 const panels=DATA;
 const references={six:'原六候选',fixed:'固定共享快版',mle:'读出 MLE',energy:'仅延迟导入',ancestor:'第三批 I11'};
 const el=id=>document.getElementById(id),fmt=(n,d=2)=>n.toFixed(d);
 function paint(ref){
 el('buttons').innerHTML=Object.entries(references).map(([k,t])=>'<button aria-pressed="'+(k==ref)+'" onclick="paint(\''+k+'\')">'+t+'</button>').join('');
 let out='';
 for(const stage of ['开发','独立确认','正式已完成组']){
 let p=panels.filter(d=>d.stage==stage&&d.arms[ref]); if(!p.length)continue;
 let sum=(m,k)=>p.reduce((s,t)=>s+t.arms[m][k],0), rate=m=>60*sum(m,'unique')/sum(m,'seconds');
 let gain=(n,b)=>'<span class="'+(n>b?'gain':'loss')+'">'+(n>b?'+':'')+fmt(100*(n/b-1))+'%</span>';
 let line=(m,label)=>'<div class="line"><span>'+label+'</span><div class="bar '+(m==='I11'?'':'ref')+'" style="width:'+rate(m)/Math.max(rate('I11'),rate(ref))*100+'%"></div><span>'+fmt(rate(m))+'</span></div>';
 out+='<section class="card"><h2>'+stage+' · '+p.length+' 块　'+gain(rate('I11'),rate(ref))+'</h2><small>合理唯一 CIF / 分钟</small>'+line(ref,references[ref])+line('I11','联合执行');
 out+='<table><thead><tr><th>组成块 / 种子</th><th>参照秒</th><th>I11 秒</th><th>参照产出</th><th>I11 产出</th><th>参照联合</th><th>I11 联合</th><th>吞吐变化</th></tr></thead><tbody>';
 for(const d of p){const b=d.arms[ref],a=d.arms.I11;out+='<tr>'+[d.key,fmt(b.seconds,3),fmt(a.seconds,3),b.unique,a.unique,b.joint,a.joint,gain(a.rate,b.rate)].map(x=>'<td>'+x+'</td>').join('')+'</tr>'}
 out+='</tbody></table></section>'
 }
 el('view').innerHTML=out
 }
 paint('six');
 </script></body></html>"""
 body=body.replace('onclick="paint(\'\'+k+\'\')"','data-key="'+chr(39)+'+k+'+chr(39)+'" onclick="paint(this.dataset.key)"')
 if not (A/'timeout.json').exists():
  body=body.replace('A 组原六候选超时，正式验收未通过。B 组原六候选冷启动异常，保留实测值，不能据此推断通常加速幅度。','')
 (B/'Batch04_Paired_Explorer.html').write_text(body.replace('=DATA;','='+json.dumps(data,ensure_ascii=False)+';'))
if __name__=='__main__':main()
