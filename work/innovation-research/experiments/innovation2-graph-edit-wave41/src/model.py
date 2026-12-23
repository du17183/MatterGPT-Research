"""A compact bidirectional graph editor, separate from all frozen checkpoints."""
from math import sqrt

import torch
from torch import nn
from torch.nn import functional as F

from periodic import MAX_N, STOI, features


def pack(examples):
    count = len(examples)
    length = max(len(entry[0][1]) for entry in examples)
    atoms = torch.zeros((count, MAX_N), dtype=torch.long)
    edges = torch.zeros((count,length,3),dtype=torch.long)
    use = torch.zeros((count,length),dtype=torch.bool)
    values = []
    labels = []
    for i,(encoded,target) in enumerate(examples):
        nodes,visible,energy,phase,task=encoded
        atoms[i,:len(nodes)]=torch.tensor(nodes)
        edges[i,:len(visible)]=torch.tensor(visible)
        use[i,:len(visible)]=True
        values.append((energy,phase,task))
        labels.append(target)
    return atoms,edges,use,torch.tensor(values,dtype=torch.float32),torch.tensor(labels)


class Editor(nn.Module):
    def __init__(self,width=128,layers=2,heads=4):
        super().__init__()
        self.atom=nn.Embedding(len(STOI)+1,width,padding_idx=0)
        self.site=nn.Embedding(MAX_N+1,width,padding_idx=0)
        self.shift=nn.Embedding(28,width,padding_idx=0)
        self.kind=nn.Embedding(4,width)
        self.phase=nn.Embedding(7,width)
        self.task=nn.Embedding(4,width)
        self.energy=nn.Linear(1,width)
        self.edge_input=nn.Linear(3*width,width)
        block=nn.TransformerEncoderLayer(width,heads,3*width,dropout=.05,activation="gelu",batch_first=True,norm_first=True)
        self.transformer=nn.TransformerEncoder(block,layers,nn.LayerNorm(width),enable_nested_tensor=False)
        self.start=nn.Linear(width,width,bias=False)
        self.end=nn.Linear(width,width,bias=False)
        self.query_a=nn.Linear(width,width,bias=False)
        self.query_b=nn.Linear(width,width,bias=False)
        self.compatibility=nn.Linear(width,32,bias=False)
        self.translation_query=nn.Linear(width,48)
        self.translation_a=nn.Linear(width,48)
        self.translation_b=nn.Linear(width,48)
        self.translation_head=nn.Linear(48,27)
        a,b=torch.triu_indices(MAX_N,MAX_N)
        self.register_buffer("pair_a",a)
        self.register_buffer("pair_b",b)

    def forward(self,atoms,edges,use,values):
        active=atoms.ne(0)
        ids=torch.arange(1,MAX_N+1,device=atoms.device)
        node=self.atom(atoms)+self.site(ids)[None]+self.kind.weight[0]
        view=torch.cat((node.new_zeros((node.size(0),1,node.size(2))),node),dim=1)
        seq=torch.arange(atoms.size(0),device=atoms.device)[:,None]
        a,b,shift=edges.unbind(-1)
        edge=self.edge_input(torch.cat((view[seq,a],view[seq,b],self.shift(shift)),dim=-1))+self.kind.weight[1]
        query_pos=use.sum(-1)-1
        query_edge=edge[seq[:,0],query_pos]
        cond=self.energy(values[:,:1])+self.phase(values[:,1].long())+self.task(values[:,2].long())+self.kind.weight[2]
        tokens=torch.cat(((cond+query_edge)[:,None],node,edge),dim=1)
        visible=torch.cat((torch.ones_like(active[:,:1]),active,use),dim=1)
        state=self.transformer(tokens,src_key_padding_mask=~visible)
        q=state[:,0]
        nodes=state[:,1:MAX_N+1]
        scale=sqrt(q.size(-1))
        first=torch.einsum("bd,bnd->bn",self.query_a(q),self.start(nodes))/scale
        second=torch.einsum("bd,bnd->bn",self.query_b(q),self.end(nodes))/scale
        compat=self.compatibility(nodes)
        pair_logits=first[:,self.pair_a]+second[:,self.pair_b]
        pair_logits=pair_logits+(compat[:,self.pair_a]*compat[:,self.pair_b]).sum(-1)/sqrt(compat.size(-1))
        pair_logits=pair_logits.float().masked_fill(~active[:,self.pair_b],-1e9)
        shifts=self.translation_head(F.gelu(self.translation_query(q)[:,None]+
                   self.translation_a(nodes)[:,self.pair_a]+self.translation_b(nodes)[:,self.pair_b])).float()
        invalid_shift=(self.pair_a==self.pair_b)[:,None] & (torch.arange(27,device=atoms.device)[None]>=13)
        shifts=shifts.masked_fill(invalid_shift[None],-1e9)
        return pair_logits,shifts

    def loss(self,pair_logits,shifts,labels):
        target=(self.pair_a[None]==labels[:,:1]) & (self.pair_b[None]==labels[:,1:2])
        pair=target.long().argmax(-1)
        index=torch.arange(len(labels),device=labels.device)
        endpoint=F.cross_entropy(pair_logits,pair)
        translation=F.cross_entropy(shifts[index,pair],labels[:,2])
        return endpoint+translation, torch.stack((endpoint.detach(),translation.detach()))

    def ranked(self,pair_logits,shifts,k=1,forbidden=None):
        combined=pair_logits.log_softmax(-1)[:,:,None]+shifts.log_softmax(-1)
        if forbidden is not None:
            for row,edges in enumerate(forbidden):
                for a,b,t in edges:
                    p=a*MAX_N-a*(a-1)//2+b-a
                    combined[row,p,t]=-1e9
        value,index=combined.flatten(1).topk(k)
        return torch.stack((self.pair_a[index//27],self.pair_b[index//27],index%27),dim=-1),value


def encode(row,graph,example):
    return features(graph,example["position"],row["energy"],row["phase"],example["task"],example.get("observed")),tuple(example["target"])
