#include "../ref/key.cpp"
#include "fold.hpp"
#include "shared.hpp"
template<int mode> void timed(const int*t,int n,const int*x,int p,int b,int*dst,int rep,ll*d){
 Meter met;ll prep=0,begin=now_ns();
 for(int i=0;i<rep;i++){
  ll q=now_ns();
  if constexpr(mode<3){
   Batch<mode> g(t,n,met);prep+=now_ns()-q;g.sweep(dst);
  }else if constexpr(mode==7){
   Kernel<Join> g(n,t,500,20,met);prep+=now_ns()-q;g.sweep(dst);
  }else{
   Fold g;g.n=n;g.t=t;
   bool ok=(mode==3||mode==4)?g.blind():g.tag(x,p,b);
   if(ok){
    prep+=now_ns()-q;g.sweep<(mode==3||mode==5)>(dst);
    d[2]=g.p;d[3]=g.b;d[4]=g.visits;d[5]=g.events;d[6]=g.rootEvents;d[7]=g.approved;
   }else{
    Kernel<Join> r(n,t,500,20,met);prep+=now_ns()-q;r.sweep(dst);
   }
  }
  asm volatile(""::"r"(dst):"memory");
 }
 d[0]=now_ns()-begin;d[1]=prep;
}
extern "C" void measure(int m,const int*t,int n,const int*x,int p,int b,int*dst,int rep,ll*d){
 assert(n>=3&&n<=2047);memset(d,0,8*sizeof(ll));
 #define CALL(i) case i:timed<i>(t,n,x,p,b,dst,rep,d);break
 switch(m){CALL(0);CALL(1);CALL(2);CALL(3);CALL(4);CALL(5);CALL(6);CALL(7);default:abort();}
}
