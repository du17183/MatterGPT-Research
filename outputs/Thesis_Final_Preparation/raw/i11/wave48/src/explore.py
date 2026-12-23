"""Portable report. CSS tabs only, no scripts or remote resources."""
from report48 import *
from html.parser import HTMLParser
def main():
 data=read(A/'transfer.json')['groups'];o=data['overall']
 pairs={r['block']:r for r in rows('pairs.csv')};bounds={r['block']:r for r in rows('conditional_limits.csv')}
 text=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>W48 · I11 迁移验证</title>
<style>
*{box-sizing:border-box}body{background:#f6f6f2;margin:0;color:#192c34;font:16px/1.55 system-ui,"Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums}main{max-width:1120px;margin:auto;padding:32px 22px}h1{font-size:clamp(24px,4.2vw,42px);line-height:1.2;margin:10px 0 12px;letter-spacing:-1px}h2{font-size:21px;margin:24px 0 10px}b{color:#184e56}p{max-width:910px;margin:12px 0}small,.note{font-size:14px;color:#45616a}.label{font:700 13px ui-monospace,monospace;letter-spacing:1.4px;color:#007867}.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));border-block:1px solid #bfcacb;padding:16px 0;gap:15px;margin:22px 0}.stats b{display:block;font-size:28px;line-height:1.3}input{position:absolute;opacity:0}label{display:inline-block;cursor:pointer;border:1px solid #aabcbf;border-radius:5px;margin:4px 6px 4px 0;padding:7px 12px}input:checked+label{background:#164954;color:white;border-color:#164954}input:focus-visible+label{outline:3px solid #4289b8}section{display:none}.scroll{overflow-x:auto}table{background:white;border-collapse:collapse;width:100%;white-space:nowrap;font-size:14px}td,th{padding:8px 11px;text-align:right}th{color:#486168;font-weight:600;background:#e6edeb}tr{border-bottom:1px solid #e3ebec}td:first-child,th:first-child{text-align:left}tr:hover{background:#e8f4f4}.break{border-top:2px solid #a4b7b9}.pos{color:#066f5c}.neg{color:#a04619}.bar{height:16px;min-width:175px;width:100%;background:#f0f3f3;position:relative;border-radius:2px;overflow:hidden}.bar i,.bar em,.bar span{position:absolute;top:0;bottom:0}.bar i{background:#1b8671}.bar i.bad{background:#ce7345}.bar em{width:1px;background:#14242e}.bar span{border-right:2px dotted #394d55}details{background:white;border:1px solid #dce2df;padding:14px;margin:16px 0}summary{cursor:pointer;color:#155758;font-weight:bold}
@media print{section{display:block!important;break-before:page}label{display:none}table{font-size:11px}td,th{padding:5px}.bar{min-width:100px}*{print-color-adjust:exact}}
''']
 for n in list(name)[:-1]:text.append(f'#{n}:checked~#tab-{n}'+'{display:block}')
 text+=['''</style><main><div class="label">W48　 /　 BATCH04-I11　 /　 RTX 4090</div><h1>同样的候选，能更快交付吗？</h1>
<p>每个区块从冷启动计到最后 D4 交付。选择对照，查看 I11 在不同任务规模、CPU 并发度和冻结权重下的表现。每行是一次配对，所有数据均在本页。</p>''',
 f"""<div class="stats"><div><small>同预算输出差异</small><b>0 / 18 块</b></div><div><small>相对原六候选合并吞吐</small><b>{o['effects']['six']['gain']:+.2f}%</b></div><div><small>相对通用优化合并吞吐</small><b>{o['effects']['jit']['gain']:+.2f}%</b></div><div><small>主基线速度及质量通过</small><b>{o['both']} / 18 块</b></div></div>
 <p class="note">3 个独立面板 · 48 个组成 · 3 个采样种子起点 · 90 次冷启动。不同负载共享输入，18 块不可当成独立样本。历史两轮正式验收单独记录。</p><h2>切换对照</h2>"""]
 for n in list(name)[:-1]:
  sel=' checked' if n=='fixed' else ''
  text.append(f'<input type="radio" name="arm" id="{n}"{sel}><label for="{n}">{name[n]}</label>')
 desc={'fixed':'原三候选与 I11 六选三的完整系统对照。实线为零，虚线为历史严格 +10% 速度线，质量单独检查。','six':'原六选三与 I11 使用同一候选和三槽，增幅来自执行时间变化。','plain':'固定 D4 派生、直接能量子网络及普通延迟加载。','jit':'固定 D4 派生、通用推理优化后的能量子网络及普通延迟加载。'}
 allgain=[float(r[n+'_gain']) for r in pairs.values() for n in list(name)[:-1]]
 lower=min(-10,math.floor(min(allgain)/5)*5);upper=max(20,math.ceil(max(allgain)/5)*5)
 scale=lambda x:(x-lower)*100/(upper-lower)
 for n in list(name)[:-1]:
  e=o['effects'][n]
  text.append(f"""<section id="tab-{n}"><h2>相对{name[n]}　{e['gain']:+.2f}%</h2><p>{desc[n]} I11 在 {e['better']}/18 块更快。每格先列对照，后列 I11。图轴从 {lower}% 到 +{upper}%。</p>
  <div class="scroll"><table><thead><tr><th>面板 · 负载</th><th>交付份数</th><th>冷启动到 D4 秒</th><th>份 / 分</th><th>增幅</th><th>配对吞吐变化</th><th>质量</th></tr></thead><tbody>""")
  for k,l in labels.items():
   for c in 'abc':
    r=pairs[c+'-'+k];a=float(r[n+'_gain']);ink='pos' if a>0 else 'neg'
    bar='bad' if a<0 else '';line=f'<span style="left:{scale(10)}%"></span>' if n=='fixed' else ''
    guard='同输出' if n!='fixed' else ('通过' if r['guard']=='True' else '下降')
    cn='break' if c=='a' else ''
    text.append(f"""<tr class="{cn}"><td>{c.upper()} · {l}</td><td>{r['fixed_U'] if n=='fixed' else r['auto_U']} / {r['auto_U']}</td>
     <td>{float(r[n+'_seconds']):.3f} / {float(r['auto_seconds']):.3f}</td>
     <td>{float(r[n+'_rate']):.2f} / {float(r['auto_rate']):.2f}</td><td class="{ink}"><strong>{a:+.2f}%</strong></td>
     <td><div class="bar"><i class="{bar}" style="left:{scale(min(0,a))}%;width:{abs(scale(a)-scale(0))}%"></i><em style="left:{scale(0)}%"></em>{line}</div></td><td>{guard}</td></tr>""")
  text.append('</tbody></table></div></section>')
 text.append('''<details open><summary>哪些配对只靠缩短交付尾部也无法过线？</summary><p class="note">保持实际产出和最后一个交付池所需的最晚槽返回时刻。假设之后的等待全部清零，余量仍非正则需要上游更早返回。只列主基线速度未过的块。</p>
 <div class="scroll"><table><tr><th>区块</th><th>允许时间上界</th><th>I11 实际秒</th><th>最晚槽秒</th><th>尾部清零后余量秒</th></tr>''')
 for k in sorted(bounds):
  r=bounds[k]
  if float(r['margin'])<=0:
   ink='pos' if float(r['margin_if_zero_tail'])>0 else 'neg'
   text.append(f"""<tr><td>{k}</td><td>{float(r['T_max']):.4f}</td><td>{float(r['T_auto']):.4f}</td><td>{float(r['B_auto']):.4f}</td><td class="{ink}">{float(r['margin_if_zero_tail']):+.4f}</td></tr>""")
 text.append('''</table></div></details><p class="note">标准组使用 8 个组成、6 个 B3 通道和权重 9301。每次只改变一项。质量检查合理数、形成能和带隙命中、联合唯一命中。所有六候选组均选 3 槽，单组成内去重。合并吞吐为总交付数除以总分钟。</p></main></html>''')
 html='\n'.join(text)
 assert html.count('class="bar"')==72 and '<script' not in html
 HTMLParser().feed(html)
 (R/'W48_Overview.html').write_text(html)
if __name__=='__main__':main()
