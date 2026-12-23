"""Single-panel measured P96 time budget and the solver's place in it."""
import argparse
import csv
from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
from audit_panel_alignment import require_matplotlib_panel_alignment

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 7,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.linewidth": .55,
    "xtick.major.width": .55,
    "legend.frameon": False,
})


def render(source, folder):
    with source.open() as f:
        data = {r['phase']:float(r['share_pct']) for r in csv.DictReader(f)}
    full_stage2 = data['stage2_solver']
    outside_solver = data['outer_solver_residual_not_attributed']
    groups = [
        ('GFN-FF helper and targets', data['GFN_FF_helper_init_execution']+data['GFN_FF_target_assembly']),
        ('NequIP refinement', data['nequip_refinement']),
        ('Stage 2 outer overhead', outside_solver),
        ('Stage 2 solver', full_stage2-outside_solver),
    ]
    groups.append(('All other phases',100-sum(v for _,v in groups)))
    assert all(0<=v<=100 for _,v in groups)
    with (folder/'P438_Profile_Figure_Source.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('phase','instrumented_share_percent'))
        w.writerows(groups)
    fig, ax = plt.subplots(figsize=(3.504,2.402))
    fig.subplots_adjust(left=.42,right=.96,bottom=.25,top=.83)
    labels, sizes = zip(*groups)
    colors=['#7E8B94','#A5AFB6','#C4CDD2','#146E80','#D4DBDE']
    ax.barh(labels,sizes,color=colors,height=.51)
    ax.invert_yaxis()
    ax.set_xlim(0,68)
    ax.set_xticks([0,15,30,45,60])
    ax.set_xlabel('Share of profiled P96 wall time (%)',labelpad=4)
    ax.tick_params(axis='y',length=0,pad=5)
    for i,v in enumerate(sizes):
        ax.text(v+1.1,i,f'{v:.1f}%',va='center',color='#263239',fontsize=7)
    fig.text(.045,.95,'Where P96 spends its time',fontsize=9,weight='bold',va='top')
    fig.text(.045,.885,'12 crystal compositions, one physical CPU core per request',fontsize=6.4,va='top',color='#455762')
    fig.text(.045,.035,'Uninstrumented B3 solver share: '+f"{data['frozen_B3_timed_solver']:.1f}%",fontsize=6.5,color='#146E80')
    fig.canvas.draw()
    require_matplotlib_panel_alignment(fig,json_out=folder/'qa/P438_alignment.json',strict=True)
    fig.savefig(folder/'P438_P96_Time_Profile.pdf')
    fig.savefig(folder/'P438_P96_Time_Profile.svg')
    fig.savefig(folder/'P438_P96_Time_Profile.png',dpi=450)
    plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('folder',type=Path)
    args=p.parse_args()
    render(args.source,args.folder)
