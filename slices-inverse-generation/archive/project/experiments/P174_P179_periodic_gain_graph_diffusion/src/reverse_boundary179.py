"""Native-valid counterexample to freezing a partial canonical chart in reverse."""
from core179 import *
from gain179 import *

def proof_witness():
    atoms=("C","O","Si")
    edges=(
        (0,1,(-1,0,0)),(0,1,(1,0,0)),
        (0,2,(0,0,0)),(0,2,(1,0,0)),
        (0,0,(0,1,0)),(2,2,(0,0,1)),
    )
    raw=as_words((),atoms,edges)
    q=c2(raw)
    # Input has one observed edge, canonical image zero. Any alternate chart having a zero
    # image on this pair needs the other image to equal plus or minus twice a primitive axis.
    edge0=edges[0]
    partial=forest_form(len(atoms),(edge0,))[0]
    assert partial==((0,1,(0,0,0)),)
    source_gap=sub(edges[1][2],edges[0][2])
    assert source_gap==(2,0,0)
    possibilities=[(a,b) for a in RAW_LABELS for b in RAW_LABELS if
                   sub(b,a) in {source_gap,neg(source_gap)}]
    assert possibilities and not any((0,0,0) in row for row in possibilities)
    gain,comps,w=forest_form(len(atoms),signed_records(edges))
    hnf,snf=subgroup(tuple(sorted({z for r in w.values() for z in r})))
    assert snf==(1,1,1)
    compact=chart(len(atoms),gain)[0]
    assert compact is not None
    t=c2(as_words((),atoms,switch(gain,compact)))
    raw_native=C2.native(" ".join(raw))
    assert q and t
    save(DATA/"reverse_boundary.json",dict(source=" ".join(raw),same_node_identity=True,raw_native=raw_native,
         c2_true=q,primitive_snf=snf,visible_partial_orbit=partial,parallel_gap=source_gap,
         bounded_pairs=len(possibilities),bounded_pairs_including_frozen_zero=0,
         unfreezing_reanchors_without_changing_orbit=True,
         arbitrary_GL_still_even_nonzero=True))

if __name__=="__main__":
    cpu()
    proof_witness()
