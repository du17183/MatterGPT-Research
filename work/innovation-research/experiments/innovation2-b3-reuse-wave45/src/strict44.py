"""Relocate the frozen compiled library only, leaving legacy installed files alone."""
from runtime44 import HOME,sha
import derivatives
if __import__('os').environ.get('W44_KERNEL','strict')=='strict':
    derivatives.R=HOME/'env/strict'
LIB=derivatives.R/'build/batch_reduce.so'
print('reducer',LIB,sha(LIB.read_bytes()),flush=True)
