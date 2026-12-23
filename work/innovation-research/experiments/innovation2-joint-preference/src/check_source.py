from base import *
for n in ['input_hashes','external_sources']:
 h=read(C/(n+'.json'))
 for path,k in h.items():
  assert sha(E/path)==k,path
 print(n,len(h),'source digests verified')
