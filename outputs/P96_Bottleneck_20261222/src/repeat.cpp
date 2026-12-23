// Outside P96, integer-kernel crosscheck only. No per-root clock or observable counters.
#include <cstdint>
#include <cstring>
static uint64_t counters[14];
#include "rings.h"
extern "C" int sweep(int mode,int n,int w,int *nb,int *out,int count){
 for(int rep=0;rep<count;rep++){
  fresh();
  for(int r=1;r<=n;r++){
   int *v=out+220*(r-1);
   if(!compute(n,w,nb,r,v,v+200,mode))return -1;
  }
 }
 return 0;
}
