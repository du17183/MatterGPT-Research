"""Standalone scientific figure for W46 research reports."""
from pathlib import Path
import json,csv
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter
from matplotlib.font_manager import FontProperties
import numpy as np
home=Path(__file__).resolve().parents[1]
root=home/'raw/stats'
summary=json.loads((root/'summary.json').read_bytes())
cases=list(csv.DictReader((root/'by-case.csv').open()))
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
ink='#1d3343'
muted='#536779'
colors=['#0b7285','#7646a8']
names=['原生停止','严格预算']
plt.rcParams.update({'font.size':11,'axes.labelcolor':ink,'xtick.color':muted,'ytick.color':ink,'text.color':ink})
fig=plt.figure(figsize=(11.3,6.6),dpi=155)
def label(x,y,msg,size=11,**opts):fig.text(x,y,msg,fontproperties=font,fontsize=size,**opts)
label(.064,.919,'W46    B3 复用版相对 SciPy workers 的完整重构收益',18)
label(.064,.86,'84 个独立组成   /   每个组成取三轮中位数后汇总   /   误差线为分层配对 95% 置信区间',11,color=muted)
for j,(metric,g,title) in enumerate([('wall_s',5,'墙钟降时'),('core_s',10,'CPU 核秒减少')]):
    left=.135+.476*j
    label(left-.07,.77,title+'    ·    点估计门槛 '+str(g)+'%',13)
    ax=fig.add_axes([left,.565,.343,.176])
    for spine in ax.spines.values():spine.set_visible(False)
    ax.tick_params(length=0,pad=6)
    ax.set_yticks([1,0],names,fontproperties=font)
    data=[summary[k]['comparison']['A1'][metric] for k in ('native','hard')]
    low=min(-g*.15,min(v['lo'] for v in data)*100-g*.15)
    high=max(g,max(v['hi'] for v in data)*100)
    ax.set(xlim=(low,high+.23*(high-low)),ylim=(-.49,1.56))
    ax.axvline(0,color=muted,lw=.9,zorder=-1)
    ax.axvline(g,color='#bd6519',ls='--',lw=1.3,zorder=-1)
    ax.xaxis.set_major_formatter(PercentFormatter(100,decimals=0))
    for t,v in enumerate(data):
        a,b,c=(100*v[k] for k in ('lo','effect','hi'))
        ax.errorbar(b,1-t,xerr=[[b-a],[c-b]],color=colors[t],fmt=['o','D'][t],capsize=4,markersize=6,lw=2)
        ax.annotate(f'{b:.2f}%',(c,1-t),xytext=(9,0),textcoords='offset points',va='center')
label(.064,.405,'逐组成节省的墙钟时间（毫秒）',13)
label(.944,.405,'正值表示复用版较快',11,color=muted,ha='right')
ax=fig.add_axes([.109,.134,.837,.229])
for spine in ax.spines.values():spine.set_visible(False)
ax.tick_params(length=0,pad=6)
ax.set_xlim(-1,84)
ax.set_xticks([13.5,41.5,69.5],['S    3–5 个站点','M    7–10 个站点','L    12–18 个站点'],fontproperties=font)
ax.axhline(0,lw=1,color=ink)
for b in (27.5,55.5):ax.axvline(b,lw=.8,color='#bccad3')
ax.grid(axis='y',color='#dde4e8',lw=.7);ax.set_axisbelow(True)
for j,pr in enumerate(('native','hard')):
    vs=[r for r in cases if r['protocol']==pr]
    vals=np.array([float(r['wall_s_saved'])*1000 for r in vs])
    assert len(vals)==84
    ax.scatter(np.arange(84)+(j-.5)*.36,vals,marker=['o','D'][j],s=19,color=colors[j],label=names[j],zorder=4,linewidths=0)
ax.legend(loc='lower right',bbox_to_anchor=(.78,1.08),prop=font,ncol=2,frameon=False,handletextpad=.25,columnspacing=1)
label(.064,.031,'同一横坐标代表同一组成，按预注册入组顺序排列。上图虚线为独立确认的点估计门槛。',10,color=muted)
fig.savefig(home/'reports/W46_effects.png')
