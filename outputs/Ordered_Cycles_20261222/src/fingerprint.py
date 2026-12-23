import hashlib
import numpy as np
def color(x):
 # Conservative fingerprint. A relabelling that preserves effective directed
 # adjacency/multiplicity has the same signature at every refinement round.
 a=[row[:row[-1]].astype(int).tolist() if row[-1]!=1 else [] for row in x];n=len(a)
 inv=[[] for _ in a]
 for u,ws in enumerate(a):
  for v in ws:inv[v-1].append(u+1)
 def h(t):return hashlib.sha256(t).digest()
 z=[b'-']*n
 for _ in range(5):
  def key(ws):return len(ws).to_bytes(2,'little')+b''.join(sorted(z[j-1] for j in ws))
  z=[h(z[i]+key(a[i])+key(inv[i])) for i in range(n)]
 return h(b''.join(sorted(z))).hex()

