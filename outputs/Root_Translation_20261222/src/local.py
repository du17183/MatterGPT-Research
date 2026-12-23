from pathlib import Path
import subprocess
s=Path('src/lift.cpp').read_text()
s=s.replace('Cell tab[H];','Cell tab[H];uint64_t own[B][128];unsigned char local_age[B][128];')
s=s.replace('memset(inpath,0,sizeof inpath);','memset(local_age,0,sizeof local_age);memset(inpath,0,sizeof inpath);')
start=s.index('  unsigned h=(key')
end=s.index(' template<int l> inline void output',start)
s=s[:start]+"""
  unsigned home=(key*11400714819323198485ull)>>(64-7);
  mask hit=0;
  while(m){
   int q=__builtin_ctz(m);m&=m-1;
   unsigned i=home;
   while(local_age[q][i]==anchor&&own[q][i]!=key)i=(i+1)&127;
   if(local_age[q][i]!=anchor){
    local_age[q][i]=anchor;own[q][i]=key;hit|=(1u<<q);
   }
  }
  return hit;
 }
"""+s[end:]
# use the same exact packed key for the scalar fallback
s=s.replace('#include "../ref/enum.cpp"','#include "key.cpp"')
Path('build/local.cpp').write_text(s)
subprocess.run('g++ -std=c++17 -O3 -mpopcnt -fPIC -shared -Wl,-Bsymbolic -Wall build/local.cpp -o build/local.so'.split(),check=True)

