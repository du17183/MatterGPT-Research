"""Test actual PyG Batch and endpoint coalescing on the lossless CPU batch."""
import numpy as np
import torch
import torch_geometric
from torch_geometric.data import Batch,Data
from torch_geometric.utils import coalesce

from edges123 import ROOT, save

def main():
    torch.set_num_threads(1)
    p=np.load(ROOT/"data/B4_edges_cpu.npz",allow_pickle=False)
    nodes=p["ptr"];edge=p["edge_index"];attr=p["edge_attr"]
    parts=[]
    for lo,hi in zip(nodes[:-1],nodes[1:],strict=True):
        mask=(edge[0]>=lo)&(edge[0]<hi)
        parts.append(Data(edge_index=torch.from_numpy(edge[:,mask]-lo),
                          edge_attr=torch.from_numpy(attr[mask]),num_nodes=int(hi-lo)))
    b=Batch.from_data_list(parts)
    assert torch.equal(b.ptr,torch.from_numpy(nodes))
    assert torch.equal(b.edge_index,torch.from_numpy(edge))
    assert torch.equal(b.edge_attr,torch.from_numpy(attr))
    orig=b.to_data_list()
    for a,z in zip(parts,orig,strict=True):
        assert torch.equal(a.edge_index,z.edge_index)
        assert torch.equal(a.edge_attr,z.edge_attr)
    index_merged,attrs_merged=coalesce(b.edge_index,b.edge_attr,num_nodes=int(nodes[-1]),reduce="sum")
    # A cancellative toy falsifies any interpretation of sum as the original offset.
    t,values=coalesce(torch.tensor([[0,0],[1,1]]),torch.tensor([[1,0,0],[-1,0,0]]),num_nodes=2,reduce="sum")
    assert t.shape==(2,1) and values.tolist()==[[0,0,0]]
    save(ROOT/"data/pyg_batch.json",dict(version=str(torch_geometric.__version__),orig_edges=int(edge.shape[1]),
        match_roundtrip=True,data_parts=len(orig),coalesce_rows=int(index_merged.shape[1]),toy_coalesce_sums=values.tolist(),
        gpu_h=0))
if __name__=="__main__":main()
