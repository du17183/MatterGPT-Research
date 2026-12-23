import os
import torch
from decoder159 import NullGuard
from training159 import profiler

assert os.environ["CUDA_VISIBLE_DEVICES"]==""
torch.set_num_threads(4)
profiler("cpu",NullGuard())
