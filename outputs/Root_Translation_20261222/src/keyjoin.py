from pathlib import Path
import subprocess
# Scalar variants differ from prior Join only in how the first representative is keyed.
s=Path('ref/enum.cpp').read_text()
i=s.index(' inline bool event(');j=s.index(' inline void setup(',i)
s=s[:i]+"""
 int mark[128];uint64_t packed[128];
 inline bool event(int l,int count){
  paid+=min(K-paid,count);path[l-1]=root;
  unsigned int x[5];
  for(int i=0;i<l-1;i++){
   unsigned w=path[i];int j=i;
   while(j&&x[j-1]>w){x[j]=x[j-1];--j;}x[j]=w;
  }
  uint64_t key=0;
  for(int j=0;j<l-1;j++)key=(key<<11)|x[j];
  unsigned h=(key*11400714819323198485ull)>>(64-7);
  while(mark[h]==root&&packed[h]!=key)h=(h+1)&127;
  if(mark[h]!=root){
   mark[h]=root;packed[h]=key;size[used]=l;
   memcpy(out+10*used,path,4*l);++used;
  }
  return paid>=K||used>=U;
 }
"""+s[j:]
s=s.replace('void sweep(int* buffer){','void sweep(int* buffer){ assert(n<=2047);memset(mark,0,sizeof mark);')
Path('build/key.cpp').write_text(s)
subprocess.run('g++ -std=c++17 -O3 -mpopcnt -fPIC -shared -Wl,-Bsymbolic -Wall build/key.cpp -o build/key.so'.split(),check=True)

