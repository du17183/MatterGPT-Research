"""Compute the frozen C2 legal mask in one device kernel without changing sampling."""
import torch
import triton
import triton.language as tl


@triton.jit
def legal_mask(out, cover, first, second, phase, atoms, count, token_kind, token_node,
               num_nodes:tl.constexpr, vocab:tl.constexpr, node_tile:tl.constexpr, vocab_tile:tl.constexpr):
    row = tl.program_id(0)
    nodes = tl.arange(0,node_tile)
    covered = tl.load(cover + row*num_nodes + nodes, nodes<num_nodes, other=False)
    atom_count = tl.load(atoms).to(tl.int32)
    missing = atom_count - tl.sum(covered.to(tl.int32), axis=0)
    fst = tl.load(first + row).to(tl.int32)
    snd = tl.load(second + row).to(tl.int32)
    first_new = (~tl.load(cover + row*num_nodes + fst)).to(tl.int32)
    second_new = (~tl.load(cover + row*num_nodes + snd)).to(tl.int32)
    role = tl.load(phase + row).to(tl.int32)
    left = 416 - tl.load(count).to(tl.int32)

    idx = tl.arange(0,vocab_tile)
    kind = tl.load(token_kind + idx, idx<vocab, other=0)
    node = tl.load(token_node + idx, idx<vocab, other=0)
    new = (~tl.load(cover + row*num_nodes + node)).to(tl.int32)
    need0 = 3 + 3 * ((tl.maximum(missing - new - 1,0)+1)//2)
    need1 = 2 + 3 * ((tl.maximum(missing - new - first_new*(node!=fst),0)+1)//2)
    need2 = 1 + 3 * ((tl.maximum(missing - first_new - second_new*(fst!=snd),0)+1)//2)
    end = (kind==1) & (node<atom_count) & (role<2) & (left>=tl.where(role==1,need1,need0))
    image = (kind==2) & (role==2) & (left>=need2)
    eos = (kind==3) & (role==0) & (missing==0)
    tl.store(out + row*vocab + idx, end | image | eos, idx<vocab)


def fuse(base):
    class FusedLoop(base):
        def __init__(self,*args):
            super().__init__(*args)
            g=self.d.g
            tokens=len(g.stoi)
            kinds=[0]*tokens
            ids=[0]*tokens
            for node in range(len(g.indices)):
                token=g.stoi[str(node)]
                kinds[token]=1
                ids[token]=node
            for image in g.labels:
                kinds[g.stoi[image]]=2
            kinds[self.eos]=3
            self.token_kind=torch.tensor(kinds,device="cuda",dtype=torch.int32)
            self.token_node=torch.tensor(ids,device="cuda",dtype=torch.int32)
            self.legal_mask()

        def legal_mask(self):
            b,n=self.cover.shape
            vocab=self.token_kind.numel()
            legal_mask[(b,)](self.mask_register,self.cover,self.fst,self.snd,self.phase,
                self.atom_count,self.count,self.token_kind,self.token_node,n,vocab,
                triton.next_power_of_2(n),triton.next_power_of_2(vocab),num_warps=4)
            return self.mask_register

    return FusedLoop
