"""Generate human-readable data sheets from the independent receipt audit."""
from audit_results import *
import math
F=B/'report'
labels=dict(fixed='固定共享快版',six='原六候选',prior='无裁剪底座',ordinary='普通延迟加载',manual='原 I11',auto='自动版')
u=read(A/'summary.json');blocks=read(A/'blocks.json')
slt=list(csv.DictReader((A/'slots.csv').open()))
def rows(phase):
 return {z:d for z,d in blocks.items() if z.startswith(phase)}
def label(z):
 return z.split('-')[-1].upper().split(':')[0]+('/'+str(int(z[-1])+1) if z.startswith('dev') else '')
def table(titles,items):
 return '\n'+'| '+' | '.join(titles)+' |\n|'+('|'.join(['---']+['---:']*(len(titles)-1)))+'|\n'+''.join('| '+' | '.join(str(v) for v in r)+' |\n' for r in items)+'\n'
def byphase(phase):
 return table(['方法','组成次','提议','合理','合理唯一','三份满额','形成能命中','带隙命中','联合唯一','总秒','份/分'],
  [[labels[n],t['count']*8,t['proposals'],t['valid'],t['unique'],t['full'],t['eform'],t['gap'],t['joint'],f"{t['seconds']:.3f}",f"{t['rate']:.2f}"] for n,t in u[phase]['sums'].items()])
def contrast(phase):
 return table(['组']+[labels[n] for n in names],[[label(z)]+[f"{d[n]['unique']} / {d[n]['seconds']:.3f} / {d[n]['rate']:.2f}" for n in names] for z,d in rows(phase).items()])
def effect(phase):
 s=u[phase]['sums']
 return table(['比较','交付变化','合计节约秒','合并吞吐变化','逐块更快'],[[labels[n]+' 对 '+labels[b],s[n]['unique']-s[b]['unique'],f"{s[b]['seconds']-s[n]['seconds']:+.3f}",f"{frac(s[n]['rate'],s[b]['rate']):+.2f}%",str(sum(t[n]['rate']>t[b]['rate'] for t in rows(phase).values()))+'/'+str(s[n]['count'])] for n,b in [('prior','six'),('ordinary','prior'),('manual','prior'),('auto','prior'),('auto','ordinary'),('auto','manual'),('auto','six'),('auto','fixed')]])
def timings(phase):
 data=rows(phase)
 def time(n,key):
  a=[t[n][key] for t in data.values() if key in t[n]]
  return f'{st.mean(a):.3f}' if a else '—'
 return table(['方法','首批生成','几何就绪','末批生成','最后 B3','最后 P0','最后 ALIGNN','最后交付','B3 后余时'],[[labels[n]]+[time(n,k) for k in ['first_gpu_ready','ready','last_gpu_ready','last_b3','p0_last','alignn_last','seconds','after_b3']] for n in names])
def contributions(phase):
 r=rows(phase)
 vals=[]
 for z,t in r.items():
  a=t['auto'];b=t['fixed'];x=t['six']
  vals.append([label(z),f"{frac(a['unique'],b['unique']):+.2f}%",f"{frac(b['seconds'],a['seconds']):+.2f}%",f"{frac(a['rate'],b['rate']):+.2f}%",f"{frac(a['rate'],x['rate']):+.2f}%",f"{x['seconds']-a['seconds']:+.3f}",f"{x['last_b3']-a['last_b3']:+.3f}",f"{x['after_b3']-a['after_b3']:+.3f}"])
 return table(['组','对固定交付','对固定时间比贡献','对固定吞吐','对六吞吐','对六节约秒','其中到末 B3','其中 B3 后'],vals)
def safety(phase):
 part=[r for r in slt if r['block'].startswith(phase)]
 acc=[]
 for n in names:
  data=[r for r in part if r['arm']==n]
  count=lambda k:sum(int(r[k]) for r in data)
  acc.append([labels[n],len(data),sum(r['reached_b3']=='True' for r in data),count('stages'),count('recorded_traces'),count('physical'),sum(bool(r.get('file_sha')) for r in data),u[phase]['sums'][n]['guard_count'],f"{u[phase]['sums'][n]['rss']:.1f}"])
 return table(['方法','计费槽','有 B3 回执','求解阶段','非空轨迹','物理标量评价','落盘 CIF','保护触发','单进程峰值 MiB'],acc)
def intervals():
 return table(['自动版相对','合并吞吐','组中位数','配对 95% 区间','平均节约秒','胜组'],[[labels[n],f"{e['pooled']:+.2f}%",f"{e['med_gain']:+.2f}%",f"[{e['lo']:+.2f}%, {e['hi']:+.2f}%]",f"{e['mean_sec']:+.3f}",str(e['wins'])+'/6'] for n,e in u['formal']['effects'].items()])
def gates():
 out=[]
 for z,f in u['formal']['per_block'].items():
  t=blocks[z];a=t['auto'];b=t['fixed']
  out.append([label(z),f"{b['unique']} → {a['unique']}",f"{b['seconds']:.3f} → {a['seconds']:.3f}",f"{b['rate']:.2f}",f"{a['rate']:.2f}",f"{f['gain_fixed']:+.2f}%",f"{f['gain_six']:+.2f}%",f"{f['delta_to_limit']:+.3f}",'通过' if f['speed'] else '未过','通过' if f['quality'] else '未过'])
 return table(['组','合理唯一','秒','固定份/分','自动份/分','对固定','对原六','时间余量秒','>10%','质量'],out)
def guards():
 return table(['组','合理','形成能','带隙','联合唯一','合理唯一','满三组成'],[[label(z)]+[str(t['fixed'][q])+' → '+str(t['auto'][q]) for q in ['valid','eform','gap','joint','unique','full']] for z,t in rows('formal').items()])

