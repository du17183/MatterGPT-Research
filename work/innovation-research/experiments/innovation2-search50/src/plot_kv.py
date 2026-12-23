"""Plot the practical speed and memory tradeoff with an elastic baseline."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


ap=argparse.ArgumentParser()
ap.add_argument('summary',type=Path)
ap.add_argument('output',type=Path)
args=ap.parse_args()
results=json.loads(args.summary.read_bytes())["gpu_budget"]
rows=[r for r in results if
      (r["run"]=="007-reserve-elastic-inference" and r["arm"]=="elastic_compact_prefix") or
      (r["run"]=="007-reserve-natural-inference" and r["baseline"]=="branch")]
labels=[f'Late continuation, {r["budget_mib"]} MiB' if r["run"]=="007-reserve-elastic-inference"
        else 'Composition start, 512 MiB' for r in rows]
pos=np.arange(len(rows))
med=np.asarray([r['median_wall_speedup'] for r in rows])
ci=np.asarray([r['bootstrap_95'] for r in rows])
saved=[r['median_saved_KV']*100 for r in rows]
colors=['#186B8E' if r['run']=="007-reserve-elastic-inference" else '#767C86' for r in rows]
fig,(ax,mem)=plt.subplots(1,2,figsize=(9.3,3.1),gridspec_kw={'width_ratios':[1.15,1.0]},sharey=True)
for y,x,ints,color in zip(pos,med,ci,colors,strict=True):
    ax.errorbar(x,y,xerr=[[x-ints[0]],[ints[1]-x]],fmt='o',color=color,capsize=4,linewidth=1.4)
ax.axvline(1,color='#595959',linestyle='--',linewidth=1)
ax.set_yticks(pos,labels)
ax.set_ylim(len(rows)-.55,-.55)
ax.set_xlabel('Wall-clock speedup, median and 95% CI')
ax.grid(axis='x',alpha=.2)
mem.barh(pos,saved,color=colors,height=.36)
for y,x in zip(pos,saved,strict=True):
    mem.text(x+.8,y,f'{x:.1f}%',va='center',fontsize=9)
mem.set_xlim(0,max(saved)+12)
mem.set_xlabel('Median reduction in KV bytes')
mem.grid(axis='x',alpha=.2)
for axes in (ax,mem):
    for spine in ('top','right','left'):
        axes.spines[spine].set_visible(False)
    axes.tick_params(axis='y',length=0)
fig.suptitle('Two-stream KV cache sharing on RTX 4090',fontsize=13,x=.08,ha='left')
fig.tight_layout(pad=1.1,rect=[0,0,1,.92])
fig.savefig(args.output,dpi=180,bbox_inches='tight')
