"""Create a visual-review sheet with the same Python plotting backend."""
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

def pages(path,output):
    imgs=sorted(Path(path).glob("Fig*.png"))
    if not imgs:
        raise RuntimeError("No rendered figures")
    rows=(len(imgs)+2)//3
    fig,axes=plt.subplots(rows,3,figsize=(15,rows*3.45),layout="constrained",squeeze=False)
    for ax,p in zip(axes.flatten(),imgs):
        ax.imshow(plt.imread(p))
        ax.set_title(p.stem,fontsize=8)
    for ax in axes.flatten():
        ax.axis("off")
    fig.savefig(output,dpi=100)
    plt.close(fig)

if __name__=="__main__":
    pages("figures","figures/qa/review.png")
