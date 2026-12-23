#include "../ref/key.cpp"
#include "fold.hpp"
#include "../build/variation.hpp"
template<class Graph,bool tag>void variant(const int*t,int n,const int*ord,int p,int b,int*dst,int reps,ll*d){
 Meter met;ll st=now_ns(),prep=0;
 for(int i=0;i<reps;i++){
  ll q=now_ns();
  Graph g;g.n=n;g.t=t;bool ok;
  if constexpr(tag){
   int xy[2048];
   for(int u=0;u<n;u++){xy[2*u]=ord[u]/p;xy[2*u+1]=ord[u]%p;}
   ok=g.tag(xy,p,b);
  }else ok=g.blind();
  if(ok){prep+=now_ns()-q;g.template sweep<true>(dst);d[2]=g.p;d[3]=g.b;}
  else{Kernel<Join> k(n,t,500,20,met);prep+=now_ns()-q;k.sweep(dst);}
  asm volatile(""::"r"(dst):"memory");
 }
 d[0]=now_ns()-st;d[1]=prep;
}
extern "C" void measure(int m,const int*t,int n,const int*ord,int p,int b,int*dst,int reps,ll*d){
 assert(n<=1024);memset(d,0,8*sizeof(ll));
 #define TRIAL(i,T,tag) case i:variant<T,tag>(t,n,ord,p,b,dst,reps,d);break
 switch(m){
  TRIAL(0,Fold,false);TRIAL(1,Variation<true>,false);TRIAL(2,Variation<false>,false);
  TRIAL(3,Fold,true);TRIAL(4,Variation<true>,true);TRIAL(5,Variation<false>,true);
  default:abort();
 }
}
