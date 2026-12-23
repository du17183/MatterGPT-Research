// Only for a single-thread NBF computation, one context per helper invocation.
// Critical fact: in this upstream version, qheavy begins the fixed neutralisation
// loop and the only modification in it is qfrag(ifrag) -> +0 -> restore.
#include <cassert>
#include <cmath>
#include <cstdint>
#include <ctime>
#include <cstring>
#include <vector>
#include <algorithm>
using I=int;using D=double;using T=long long;
T now(){timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return T(t.tv_sec)*1000000000+t.tv_nsec;}
struct Ctx{
 I mode,n,m;bool active,zero,saved,pi,hit,hitA;char u;
 void*topo;void*pair;D es;
 std::vector<D>q,h,oldA,fact,b,x;
 std::vector<I>piv;
 T stat[11];
}c;
extern "C" {
void dsytrf_(char*u,I*n,D*a,I*ld,I*p,D*w,I*k,I*info,size_t L);
void dsytrs_(char*u,I*n,I*r,D*a,I*ld,I*p,D*b,I*ldb,I*info,size_t L);
void __gfnff_ini2_MOD_goedeckera(I*n,void*,void*,D*q,D*en,void*,void*,void*);
void __gfnff_ini2_MOD_qheavy(I*n,I*at,I*w,I*h,I*nb,D*q);
decltype(&dsytrf_) tf;
decltype(&dsytrs_) ts;
decltype(&__gfnff_ini2_MOD_goedeckera) charge;
decltype(&__gfnff_ini2_MOD_qheavy) cond;
void origins(decltype(tf) f,decltype(ts) s,decltype(charge) g,decltype(cond) h){tf=f;ts=s;charge=g;cond=h;}
void begin(int mode){c=Ctx{};c.mode=mode;}
void finish(T*out){memcpy(out,c.stat,sizeof(c.stat));c=Ctx{};}
void dsytrf_(char*u,I*n,D*a,I*ld,I*p,D*w,I*k,I*info,size_t L){
 if(!c.active||*k==-1){tf(u,n,a,ld,p,w,k,info,L);return;}
 assert(*ld==*n);auto sz=size_t(*n)*(*n);
 if(c.mode==1){
  c.hitA=(c.oldA.size()==sz&&c.u==*u&&!memcmp(c.oldA.data(),a,sz*8));
  if(c.hitA){*info=0;c.stat[5]++;return;} // DSYTRS will consume the retained factors
  c.oldA.assign(a,a+sz);c.u=*u;
 }
 tf(u,n,a,ld,p,w,k,info,L);assert(!*info);c.stat[6]++;
 if(c.mode==1){c.fact.assign(a,a+sz);c.piv.assign(p,p+*n);c.b.clear();}
}
void dsytrs_(char*u,I*n,I*r,D*a,I*ld,I*p,D*b,I*ldb,I*info,size_t L){
 if(!c.active){ts(u,n,r,a,ld,p,b,ldb,info,L);return;}
 assert(*ld==*n&&*r==1&&*n>c.n);c.m=*n;
 c.zero=true;
 for(int i=c.n;i<*n;i++)if(b[i]!=0.0||std::signbit(b[i]))c.zero=false;
 if(c.mode==1){
  if(c.hitA&&c.b.size()==size_t(*n)&&!memcmp(c.b.data(),b,8**n)){
   *info=0;memcpy(b,c.x.data(),8**n);c.stat[7]++;return;
  }
  c.b.assign(b,b+*n);
  if(c.hitA){a=c.fact.data();p=c.piv.data();assert(*u==c.u);}
 }
 ts(u,n,r,a,ld,p,b,ldb,info,L);assert(!*info);c.stat[8]++;
 if(c.mode==1)c.x.assign(b,b+*n);
}
void __gfnff_ini2_MOD_goedeckera(I*n,void*at,void*pair,D*q,D*en,void*top,void*pl,void*pu){
 auto start=now();c.stat[0]++;c.hit=false;
 if(c.pi)c.stat[1]++;
 if(c.mode>=2&&c.pi&&c.saved&&c.n==*n&&top==c.topo&&c.pair==pair){
  c.hit=true;memcpy(q,c.q.data(),8**n);*en=c.es;c.stat[2]++;
 }else{
  if(c.mode>=2&&c.pi)c.stat[3]++;
  c.n=*n;c.zero=false;c.active=true;
  charge(n,at,pair,q,en,top,pl,pu);c.active=false;
  if(c.mode>=2&&!c.pi){
   c.saved=c.zero&&std::isfinite(*en)&&std::all_of(q,q+*n,[](D x){return std::isfinite(x);});
   if(c.saved){c.pair=pair;c.topo=top;c.q.assign(q,q+*n);c.es=*en;}
  }
 }
 c.stat[9]+=now()-start;
}
void __gfnff_ini2_MOD_qheavy(I*n,I*at,I*w,I*h,I*nb,D*q){
 T start=now();
 if(!c.pi){
  if(c.mode>=2)c.saved=c.saved&&c.n==*n&&!memcmp(q,c.q.data(),8**n);
  c.pi=true;cond(n,at,w,h,nb,q);
  if(c.mode==3&&c.saved){
   if(std::all_of(q,q+*n,[](D x){return std::isfinite(x);}))c.h.assign(q,q+*n);else c.saved=false;
  }
 }else if(c.hit&&c.mode==3){memcpy(q,c.h.data(),8**n);c.stat[4]++;}
 else cond(n,at,w,h,nb,q);
 c.stat[10]+=now()-start;
}
}
