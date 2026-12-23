from pathlib import Path
import csv,json
w=Path(__file__).resolve().parents[1];out=w/'raw/stats'
def read(name):
    with (out/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def tt(name):return json.loads((out/(name+'.json')).read_bytes())
def md(title,headers,rows):
    def tr(r):return '|'+'|'.join(map(str,r))+'|'
    return '## '+title+'\n\n'+tr(headers.split('/'))+'\n'+tr(['---']*len(headers.split('/')))+'\n'+'\n'.join(tr(r) for r in rows)+'\n\n'
def fmt(x):return f'{float(x):.2%}'
def fl(x):return f'{float(x):.3f}'
def ci(r):
    return f"{fmt(r['effect'])} [{fmt(r['lo'])}, {fmt(r['hi'])}]"
def ky(t,k):return {tuple(r[f] for f in k.split()):r for r in t}
def choose(rows,**kw):return [r for r in rows if all(r[k]==v for k,v in kw.items())]
head='# W47　全量消融统计表\n\n先看[方法与臂定义](W47_Protocol.md)。表中降幅均按 1−试验臂总量/对照总量，正值代表试验臂耗时或核秒较低。方括号为以 84 个组成为单位的分档配对 95% bootstrap 区间。比较用于机制检查，未做多重检验校正。\n\n'
full=read('full-totals')
eff=ky(read('full-effects'),'protocol field base test')
pairs=[('W','B'),('N','B'),('T','B'),('G','B'),('GR','R'),('GR','G'),('R','B'),('M','B'),('N','T'),('N','M'),('B','D'),('D','X'),('D','Y'),('X','Z'),('Y','Z'),('B','X'),('B','Y'),('B','Z'),('Y','X'),('W','X'),('N','X'),('T','X'),('W','Y'),('N','Y'),('W','Z'),('N','Z')]
for p,pr in [('native','原生'),('hard','严格')]:
    rows=choose(full,protocol=p)
    head+=md(pr+'协议，每臂一次完整重构 × 84','臂/墙钟 s/核秒/求解 s/目标构造 s/物理行/轨迹/与 D01 全项相同/CIF 字节/双向结构/拒绝组数',[[r['arm'],*[fl(r[k]) for k in ('wall_s','core_s','solver_s','gfn_s')],*[r[k] for k in ('physical','trajectory_match','solver_exact','cif_exact','structure_match','denied')]] for r in rows])
    head+=md(pr+'协议，完整重构配对降幅','对照→试验/完整墙钟/CPU 核秒/求解器/墙钟较快数',[[a+'→'+b,*[ci(eff[p,k,a,b]) for k in ['wall_s','core_s','solver_s']],eff[p,'wall_s',a,b]['wins']] for a,b in pairs])
head+='轨迹、全项及 CIF 列均为满足的组成数，分母 84。D01 只提供串行求解参考，CIF 字节与双向结构参考为本轮 W。原生与严格分别比较。求解器时间属于全程的一部分。\n\n'
head+=md('固定同点梯度重放，每臂三轮','臂/墙钟 s/核秒/整组数/目标及梯度逐位一致组数/全部一致组成数/最大梯度绝对差',[[r['arm'],fl(r['wall_s']),fl(r['core_s']),r['fg'],r['both_ok'],r['nexact'],f"{float(r['max_abs']):.3g}"] for r in read('fixed-totals')])
fe=ky(read('fixed-effects'),'field base test')
head+=md('同点重放的配对降幅','对照→试验/墙钟/核秒/各轮墙钟降幅/较快组成数',[[a+'→'+b,ci(fe['wall_s',a,b]),ci(fe['core_s',a,b]),'、'.join(fmt(fe['wall_s',a,b]['round'+str(j)]) for j in (1,2,3)),fe['wall_s',a,b]['wins']] for a,b in pairs])
head+=md('同点重放的加性交互，正值表示前一组的节约更多','计算口径/指标/秒差/95% 区间',[[('正序比反序多省的几何批量时间' if r['diff'].startswith('row') else '标量比向量化多省的度量共享时间'),r['field'],fl(r['difference_s']),f"[{fl(r['lo'])}, {fl(r['hi'])}]"] for r in read('fixed-interactions')])
head+=md('预算控制，单独计时完整求解','对照→试验/组成数/指标/对照总量/试验总量/降幅',[[r['base']+'→'+r['test'],r['n'],r['field'],fl(r['base_sum']),fl(r['test_sum']),ci(r)] for r in read('budget-effects')])
head+='full 保留完整事件，lite 仅保留运行计数。native 使用原生停止，hard 按整组准入。83 例剔除唯一改变物理工作量的例子，仅用于分离开销。\n\n'
head+=md('边界检查','方法/口径/场景数/超支次数/最大超支行/与 B 全项一致/与 B 端点一致/拒绝组数',[[r['arm'],r['level'],r['n'],r['over_n'],r['max_over'],r['equal'],r['same_output'],r['denied']] for r in read('boundary-totals') if r['level'] in ('all','distinct')])
head+='all 按 84×5 个预设压力位置。distinct 按组成与实际容量去重。soft 为指定名义 maxfun 的软停止，未执行硬上限。初次预算不足时端点指统一的未启动返回记录。\n\n'
head+=md('历史控制，单独三轮重放','方法/墙钟 s/核秒/总组数/逐位一致组数/全部一致组成数',[[r['arm'],fl(r['wall_s']),fl(r['core_s']),r['fg'],r['same'],r['nexact']] for r in read('prior-totals')])
pe=ky(read('prior-effects'),'field base test')
head+=md('相对 P432 B16 与 P441 的同点重放降幅','对照→试验/墙钟/CPU 核秒',[[a+'→'+b,ci(pe['wall_s',a,b]),ci(pe['core_s',a,b])] for a in ('B16','P441') for b in ('B','X','Y','Z')])
head+='补充对照与前表分别计时，只作组内配对。优先参照[同点原始表](../raw/stats/fixed-times.csv)、[主试验收据表](../raw/stats/requests.csv)、[完整效应量](../raw/stats/full-effects.csv)和[逐组成差值](../raw/stats/pairs.csv)。\n'
(w/'reports/W47_Tables.md').write_text(head)
extra=read('matched-effects')
head+=md('同一快速几何下的补充对照，只计 Stage 2','协议/对照→试验/对照 s/试验 s/求解器降时/第一轮/第二轮/第三轮',[[r['protocol'],r['base']+'→'+r['test'],fl(r['base_sum']),fl(r['test_sum']),ci(r),fmt(r['rep1']),fmt(r['rep2']),fmt(r['rep3'])] for r in extra if r['field']=='wall_s'])
head+='第一字母 B、T 分别指 B3 驱动、SciPy 通用接口。第二字母 C、N 分别指严格 C、NumPy 项。所有臂都使用 Y 的度量向量化，专门检查弱对照的影响。补充臂未执行完整重构。\n\n'
head+=md('主试验通道与去一敏感性','协议/对照→试验/左通道/右通道/去一最低/去一最高/双通道同时活跃/共同活跃样本数',[[r['protocol'],r['base']+'→'+r['test'],*[fmt(r[k]) for k in ['L','R','drop1min','drop1max','both_active']],r['n_both_lanes_active']] for r in read('sensitivity') if r['field']=='wall_s' and r['base']+r['test'] in ('WB','WX','WY','NY','BY','YZ')])
head+='通道各 42 例。双通道同时活跃列仅取两个比较请求都在较早结束的服务完成前返回的组成，属于计时敏感性分析，不替换 84 个组成的主分母。\n'
(w/'reports/W47_Tables.md').write_text(head)
