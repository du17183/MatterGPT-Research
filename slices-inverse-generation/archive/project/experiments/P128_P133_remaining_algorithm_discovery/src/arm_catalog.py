"""Frozen initial variants. Keys distinguish measured controls from reused arms."""
from network import Spec

FULL = {
"I05": dict(Local=Spec(route="local"),Global=Spec(route="global"),Hierarchy=Spec(route="hier")),
"I06": dict(Scalar=Spec(route="scalar"),EquivGNN=Spec(route="equiv_gnn"),Dual=Spec(route="equiv_dual")),
"I07": dict(Shared2=Spec(repeat=2),Shared4=Spec(repeat=4),Separate2=Spec(repeat=2,separate=True),
            SingleDepth4=Spec(depth=4),Deep2=Spec(repeat=2,loss_mode="deep"),
            Monotonic2=Spec(repeat=2,loss_mode="monotonic")),
"I08": dict(LongDirect=Spec(update_limit=7000),RandomMask=Spec(pretext="random",pre_steps=2000),
            TopologyMask=Spec(pretext="topo",pre_steps=2000),MultiMask=Spec(pretext="multi",pre_steps=2000)),
"I09": dict(Length=Spec(loss_mode="length"),Angle=Spec(loss_mode="angle"),Vector=Spec(loss_mode="vector"),
            Joint=Spec(loss_mode="multitask")),
"I10": dict(UniformVQ=Spec(loss_mode="quant",pretext="uniform"),LocalVQ=Spec(loss_mode="quant",pretext="local"),
            VAE=Spec(loss_mode="quant",pretext="vae"),
            HierarchicalVQ=Spec(loss_mode="quant",pretext="hierarchical")),
"I11": dict(Gaussian=Spec(loss_mode="gauss"),Circular=Spec(loss_mode="vonmises")),
"I12": dict(Topology=Spec(loss_mode="topo"),Voltage=Spec(loss_mode="labels"),GeometryGuard=Spec(loss_mode="topoguard")),
"I13": dict(Origin=Spec(loss_mode="align"),Quotient=Spec(loss_mode="quotient")),
"I14": dict(EdgeAux=Spec(loss_mode="edgehead"),CycleAux=Spec(loss_mode="edgecycle")),
"I16": dict(LearnedGate=Spec(loss_mode="gate")),
}
PRIMARY = {
"I05":("Hierarchy","Transformer"),"I06":("Dual","EquivGNN"),"I07":("Shared2","Transformer"),
"I08":("TopologyMask","RandomMask"),"I09":("Joint","Transformer"),"I10":("LocalVQ","Transformer"),
"I11":("Gaussian","Transformer"),"I12":("Voltage","Transformer"),"I13":("Quotient","Origin"),
"I14":("CycleAux","EdgeAux"),"I16":("LearnedGate","Transformer"),
}
HIST = {f"I{k:02}":f"I{k:02}" for k in range(1,21)}
