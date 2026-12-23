"""Render descriptive tables directly from W46 outputs; no membership or gate changes."""
from pathlib import Path
import json,csv
w=Path(__file__).resolve().parents[1]
root=w/'raw/stats'
stats=json.loads((root/'summary.json').read_bytes())
qa=json.loads((root/'crosscheck.json').read_bytes())
dec=json.loads((root/'diagnostics.json').read_bytes())
effects=list(csv.DictReader((root/'effects.csv').open()))
names={'native':'原生','hard':'严格'}
arms={'A1':'A1 workers','A2':'A2 NumPy','A3':'A3 冻结 B3','A5':'A5 复用 B3'}
fmt=lambda v:f'{v:.2%}'
def conf(q):
    return f"{float(q['effect']):.2%} [{float(q['lo']):.2%}, {float(q['hi']):.2%}]"
def md(title,headers,rows):
    def tr(x):return '|'+'|'.join(map(str,x))+'|'
    return '## '+title+'\n\n'+tr(headers.split('/'))+'\n'+tr(['---']*len(headers.split('/')))+'\n'+'\n'.join(tr(x) for x in rows)+'\n\n'
msg='# W46　完整重构统计附表\n\n相同组成内各臂做三轮，先取各指标的中位数，再对 84 项求和。每列分别汇总，分项中位数不可相加。降幅为正表示复用版消耗更少。方括号为分档配对 95% 区间，A1 是唯一主对照。\n\n'
msg+=md('同一负载的绝对成本','协议/实现/墙钟 s/CPU 核秒/求解 s/逐组成墙钟中位 ms/P95 ms/变异系数中位数',[
    [names[p],arms[a],*[f"{r['med_sum'][k]:.3f}" for k in ('wall_s','core_s','solver_s')],f"{r['quartiles'][1]*1e3:.1f}",f"{r['quartiles'][3]*1e3:.1f}",fmt(r['cv'])] for p,z in stats.items() for a,r in z['arm'].items()])
msg+=md('A5 的配对降幅','协议/对照/完整重构/CPU 核秒/求解器/较快组成数',[
    [names[p],arms[a],*[conf(r[k]) for k in ['wall_s','core_s','solver_s']],r['wall_s']['wins']] for p,z in stats.items() for a,r in z['comparison'].items()])
msg+=md('逐轮按 84 个请求求和','协议/轮/对照/对照 s/A5 s/降时/对照核秒/A5 核秒/核秒减少',[
    [names[p],j+1,arms[a],f"{z['arm'][a]['reps'][j]:.3f}",f"{z['arm']['A5']['reps'][j]:.3f}",fmt(r['round_effects'][j]),f"{z['arm'][a]['core_reps'][j]:.3f}",f"{z['arm']['A5']['core_reps'][j]:.3f}",fmt(r['cpu_rounds'][j])] for p,z in stats.items() for j in range(3) for a,r in z['comparison'].items()])
msg+=md('A5 对 A1 分档表现','协议/档/站点/完整重构/CPU 核秒/降时组成数/净节约 s',[
    [names[p],band,sites,conf(v[0]),conf(v[1]),str(v[0]['wins'])+'/28',f"{qa[p]['savings'][band]:.3f}"]
    for p in names for band,sites in zip('SML',['3–5','7–10','12–18']) for v in [[next(r for r in effects if r['band']==band and r['protocol']==p and r['base']=='A1' and r['field']==k) for k in ['wall_s','core_s']]]])
msg+=md('A5 对 A1 墙钟敏感性','协议/全 252 次/加专属构造费/L 通道/R 通道/删任一组成/删 JVASP-12551/仅 P96 吞吐换算',[
    [names[p],fmt(r['pooled']),fmt(r['with_setup']),fmt(r['lanes']['L']),fmt(r['lanes']['R']),' 至 '.join(map(fmt,r['loo'])),fmt(dec[p]['witness_out']),fmt(r['throughput'])] for p,z in stats.items() for r in [z['comparison']['A1']]])
msg+='各通道有 126 项。专属构造费按两服务各一次加到该协议三轮合计，workers 为 %.3f 秒，复用版为 %.3f 秒。该列是成本敏感性计算，未测独立冷启动到 D4。仅 P96 吞吐按主估计的时间比取倒数。\n\n'%(dec['pools'],dec['objects'])
msg+=md('求解器内 GC 计时','协议/实现/252 次合计 s/超过 50 ms 的回收事件数',[
    [names[p],arms[a],f"{r['total']['gc_s']:.4f}",r['gc_slow']] for p,z in stats.items() for a,r in z['arm'].items()])
msg+='GC 只计回调包围的求解阶段。包含其他阶段的完整请求比较见首表。各子组及敏感性表仅作解释，不新增验收项。\n'
(w/'reports/W46_Tables.md').write_text(msg)
