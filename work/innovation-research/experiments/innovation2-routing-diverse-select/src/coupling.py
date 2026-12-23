"""Stratify current draws only while their token prefixes remain identical."""
import ast
import inspect
from textwrap import dedent

import torch


def stratified(uniform,same,ranks):
    group_size=same.sum(1).clamp_min(1)
    first=torch.where(same,ranks[None,:],len(ranks)).amin(1).clamp_max(len(ranks)-1)
    index=(same & (ranks[None,:]<ranks[:,None])).sum(1)
    proposal=uniform.gather(0,first)+index.to(torch.float64)/group_size
    return proposal-proposal.floor()


def couple(base):
    source=base.step.__code__.co_filename
    tree=ast.parse(dedent(inspect.getsource(base.step)))
    routine=tree.body[0]
    i,=[n for n,statement in enumerate(routine.body)
        if isinstance(statement,ast.Assign) and ast.unparse(statement.targets[0])=="t"]
    routine.body[i:i+1]=ast.parse(
        "t=self.d.draw(probability,_stratified(uniform,self.same_prefix,self.lane_ids))\n"
        "self.same_prefix.logical_and_(t[:,None]==t[None,:])").body
    scope=dict(base.step.__globals__,_stratified=stratified)
    exec(compile(ast.fix_missing_locations(tree),source,"exec"),scope)

    class CoupledDevice(base):
        def __init__(self,*args):
            super().__init__(*args)
            self.same_prefix=torch.ones((self.size,self.size),device="cuda",dtype=torch.bool)
            self.lane_ids=torch.arange(self.size,device="cuda")

        step=scope["step"]

        @torch.inference_mode()
        def run(self,*args):
            self.same_prefix.fill_(True)
            return super().run(*args)

    return CoupledDevice
