"""Add the translation-only control using the same frozen 192 known views."""
from common121 import *
from structure121 import arrays

def translation_residual(delta):
    before=np.asarray(delta)%1
    winner=[]
    for axis in before.T:
        c=np.unique(axis)
        next_=np.r_[c[1:],c[:1]+1.]
        centers=(c+next_)/2
        proposals=[]
        for t in centers:
            lifted=t+wrap(axis-t)
            a=lifted.mean()
            rv=wrap(axis-a)
            proposals.append((float(np.dot(rv,rv)),rv))
        winner.append(min(proposals,key=lambda p:p[0])[1])
    return np.array(winner).T

def main():
    rows=sorted((r for r in aligned() if r["fold"]=="test"),key=lambda r:digest("F121|"+r["id"]))[:192]
    rng=np.random.default_rng(12106)
    out=[]
    for r in rows:
        f,h=arrays(r)
        f2,h2,g2,order,k,U,a=view(f,h,graph(r),rng)
        z=f2[np.argsort(order)]
        v0=wrap(f2-f)
        v1=wrap(z-f)
        v2=translation_residual(z-f)
        v3=wrap((z+k)@U-a-f)
        out.append(dict(id=r["id"],raw_RMS=float(np.sqrt(np.mean(v0*v0))),
                     permutation_RMS=float(np.sqrt(np.mean(v1*v1))),
                     permutation_and_translation_RMS=float(np.sqrt(np.mean(v2*v2))),
                     full_quotient_known_RMS=float(np.sqrt(np.mean(v3*v3)))))
    emit(H/"data/F_alignment_losses.csv",out)
    save(H/"data/F_alignment_losses.json",{key:float(np.mean([r[key] for r in out])) for key in out[0] if key!="id"})
if __name__=="__main__":main()
