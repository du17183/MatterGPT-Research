"""Build real-prefix reference corpus for the shared C++/CUDA ABI."""
from lab268 import *
from infra_pilots import row_walk,pack_int

d,_=dataset("val")
p={"atoms":1,"edge":2,"second":3,"image":4,"ended":5}
m=Masks(C2)
assert len(m.index_ids)==20 and len(TOKENS)==183
data=[]
for r,i,s,t in row_walk(d):
    if i%3 or s.phase not in p:continue
    rem=WINDOW-i
    mask=m.allowed_ids(s,rem)
    state=cloned(s); state.append(TOKENS[t])
    def vals(x):
        return [p[x.phase],x.n,x.u if x.u is not None else -1,x.v if x.v is not None else -1,x.coverage_bits]
    bits=pack_int(mask)
    data.append([*vals(s),rem,t,*vals(state),int(s.phase=="image"),*[(bits>>(j*32))&0xffffffff for j in range(6)]])
dest=STAGES[276]/"wire_fixtures.txt"
with dest.open("x") as f:
    for row in ([len(m.atom_ids),len(m.edge_ids),m.eos],m.atom_ids,m.edge_ids,m.index_ids,[len(data)],*data):
        f.write(" ".join(map(str,row))+"\n")
print("frozen native state examples",len(data),flush=True)
