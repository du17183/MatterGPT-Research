// Only called by the one-thread experiment. Original code & data files are read-only.
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <time.h>
using fn=void(*)(int*,int*,int*,int*,int*,int*,int*,int*);
static fn reference;
static int variant;
static FILE *sink;
static uint64_t counters[14];
static uint64_t now(){timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return static_cast<uint64_t>(t.tv_sec)*1000000000ull+t.tv_nsec;}
#ifdef EXPERIMENT
#include "rings.h"
#endif
extern "C" void bind_reference(fn f){reference=f;}
extern "C" void begin_case(int m,const char*filename){
 variant=m;memset(counters,0,sizeof(counters));sink=filename?fopen(filename,"wb"):nullptr;
#ifdef EXPERIMENT
 fresh();
#endif
}
extern "C" void finish_case(uint64_t *out){if(sink){fclose(sink);sink=nullptr;}memcpy(out,counters,sizeof(counters));variant=0;}
extern "C" void __gfnff_ini2_MOD_getring36(int*n,int*at,int*w,int*q,int*nb,int*r,int*c,int*s){
 uint64_t t=now();bool use=false;
#ifdef EXPERIMENT
 if(variant>0)use=compute(*n,*w,nb,*r,c,s,variant);
#endif
 if(!use){reference(n,at,w,q,nb,r,c,s);if(variant>0)counters[2]++;}
 counters[0]+=now()-t;counters[1]++;
 if(sink){
  if(counters[1]==1){
   int shape[]={*n,*w,*q};fwrite(shape,4,3,sink);fwrite(at,4,*n,sink);fwrite(nb,4,*n**w,sink);
  }
  fwrite(r,4,1,sink);fwrite(c,4,200,sink);fwrite(s,4,20,sink);
 }
}
