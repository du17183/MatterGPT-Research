"""Plot held-out NLL and separately show development-panel generation checkpoints."""
from collections import defaultdict
import matplotlib.pyplot as plt
from p146 import *

def main():
    c=SEC["C"]
    a=[r for r in csv_rows(c/"P146C_MLE_Learning_Curves.csv") if r["condition"] in ("correct","ablate_both")]
    z={int(r["step"]):float(r["tokens_total"])/1e6 for r in a}
    e=list(csv_rows(c/"P146C_MLE_Checkpoint_Comparison.csv"))
    t0=next(r for r in csv_rows(DATA/"validation/all_arm_summary.csv") if r["selection"]=="D4" and r["arm"]=="T0__C2__center")
    raw=next(r for r in csv_rows(DATA/"validation/all_arm_summary.csv") if r["selection"]=="RAW" and r["arm"]=="T0__C2__center")
    fig,axes=plt.subplots(1,3,figsize=(13,4.1))
    for name in ("correct","ablate_both"):
        r=[x for x in a if x["condition"]==name]
        axes[0].plot([z[int(x["step"])] for x in r],[float(x["token_nll"]) for x in r],".-",label=name)
    def draw(ax,keys):
        for nice,key,start in keys:
            qq=sorted(e,key=lambda r:int(r["step"]))
            ax.plot([0]+[z[int(x["step"])] for x in qq],[float(start)]+[float(x[key]) for x in qq],".-",label=nice)
    draw(axes[1],[("Raw reasonable","raw_reasonable",raw["valid"]),("D4 joint hit","D4_joint",t0["joint"]),("D4 uniqueness","d4_unique",t0["unique_ratio"])])
    draw(axes[2],[("D4 mean distance","D4_geometry",t0["geometry"]),("D4 energy MAE","D4_energy_MAE",t0["eform_error_MAE"]),
            ("D4 gap MAE","D4_gap_MAE",t0["gap_error_MAE"])])
    axes[0].set_title("128 sequence targets")
    axes[1].set_title("12 development compositions")
    axes[2].set_title("12 development compositions")
    axes[0].set_ylabel("Token NLL (nat)")
    axes[1].set_ylabel("Fraction")
    axes[2].set_ylabel("Distance or native error unit")
    for ax in axes:
        ax.set_xlabel("Training non-padding tokens (million)")
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(c/"P146C_MLE_NLL_and_generation_curves.png",dpi=180)
if __name__=="__main__":main()
