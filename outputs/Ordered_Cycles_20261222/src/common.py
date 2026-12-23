import numpy as np, csv, json, ctypes as ct, hashlib, os, sys, time
from pathlib import Path
cases=[(8,4),(8,20),(64,4),(64,20),(500,4),(500,20),(2000,64)]
arms=['Plain','Stop','One','Index','Join','Lazy','Dist','BS']
fields='total_ns prepare_ns visits reverse passes emitted classes budget filled terminal filter'.split()
ci,cp=ct.c_int,ct.c_void_p
def load(name):
 f=ct.CDLL('./build/'+name+'.so').execute;f.argtypes=[ci,cp,ci,ci,ci,cp,ci,cp];f.restype=None
 return f
ex=load('elapsed');count=load('measure')
ref=ct.CDLL('./build/ref.so').oracle;ref.argtypes=[cp,ci,ci,cp,cp];ref.restype=None
def reference(t,tests=cases):
 k=np.array(tests,np.int32);n=len(t);outs={}
 z=np.zeros(11*n*sum(u for _,u in tests),np.int32);i=0
 ref(t.ctypes.data,n,len(tests),k.ctypes.data,z.ctypes.data)
 for q in tests:
  l=11*n*q[1];outs[q]=z[i:i+l].reshape(n,-1);i+=l
 return outs
def execute(x,case,a,out,rep=1,fn=ex):
 d=np.empty(11,dtype=np.int64)
 fn(a,x.ctypes.data,len(x),*case,out.ctypes.data,rep,d.ctypes.data)
 return d
def table(rows,flags=None):
 t=np.zeros((len(rows),66),np.int32)
 if flags is not None:t[:,64]=flags
 for j,r in enumerate(rows):
  assert len(r)<=63
  t[j,:len(r)]=r;t[j,65]=len(r)
 return t
def panels():return list(csv.DictReader(open('config/panels.csv')))
def matrix(row):
 x=np.fromfile('data/g/'+row['id']+'.bin',np.int32).reshape(-1,66)
 assert len(x)==int(row['n']) and row['sha']==hashlib.sha256(x.tobytes()).hexdigest()
 return x
def compare(x,case,a,y,gold,label):
 if not np.array_equal(y,gold):
  m=tuple(np.argwhere(y!=gold)[0])
  np.savez('raw/error_'+label+'_'+arms[a]+'.npz',x=x,case=case,y=y,gold=gold)
  raise RuntimeError([label,case,a,m,y[m],gold[m]])
def write(file,r):
 w=csv.DictWriter(file,list(r))
 if not file.tell():w.writeheader()
 w.writerow(r)

