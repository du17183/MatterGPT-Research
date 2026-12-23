// CPU-only instrumentation. No numerical outputs or branch decisions changed.
#include <cstdio>
#include <cstdint>
#include <ctime>
#include <cassert>
#include <cstring>
#include <vector>
using I=int;using D=double;using T=long long;
T now(){timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return T(t.tv_sec)*1000000000+t.tv_nsec;}
struct rec{I n,m;T wall,fac,sol; std::vector<D>a,b,x;};
std::vector<rec> logs;bool active=false;
extern "C" {
void dsytrf_(char*u,I*n,D*a,I*ld,I*p,D*w,I*k,I*info,size_t L);
void dsytrs_(char*u,I*n,I*r,D*a,I*ld,I*p,D*b,I*ldb,I*info,size_t L);
void __gfnff_ini2_MOD_goedeckera(I*n,void*,void*,D*q,void*,void*,void*,void*);
decltype(&dsytrf_) tf;
decltype(&dsytrs_) ts;
decltype(&__gfnff_ini2_MOD_goedeckera) charge;
void origins(decltype(tf) f,decltype(ts) s,decltype(charge) c){tf=f;ts=s;charge=c;}
void dump_log(const char*path){
 FILE *out=fopen(path,"wb");assert(out);
 for(auto& z:logs){
 fwrite(&z.n,4,1,out);fwrite(&z.m,4,1,out);fwrite(&z.wall,8,1,out);fwrite(&z.fac,8,1,out);fwrite(&z.sol,8,1,out);
 for(auto*v:{&z.a,&z.b,&z.x})fwrite(v->data(),8,v->size(),out);}
 fclose(out);logs.clear();
}
void dsytrf_(char*u,I*n,D*a,I*ld,I*p,D*w,I*k,I*info,size_t L){
 if(!active||*k==-1){tf(u,n,a,ld,p,w,k,info,L);return;}
 rec&z=logs.back(); assert(*n==*ld);z.m=*n;z.a.assign(a,a+*n**n);
 T t=now();tf(u,n,a,ld,p,w,k,info,L);z.fac=now()-t;assert(!*info);
}
void dsytrs_(char*u,I*n,I*r,D*a,I*ld,I*p,D*b,I*ldb,I*info,size_t L){
 if(!active){ts(u,n,r,a,ld,p,b,ldb,info,L);return;}
 rec&z=logs.back();assert(*n==z.m&&*r==1);z.b.assign(b,b+*n);
 T t=now();ts(u,n,r,a,ld,p,b,ldb,info,L);z.sol=now()-t;assert(!*info);z.x.assign(b,b+*n);
}
void __gfnff_ini2_MOD_goedeckera(I*n,void*at,void*pair,D*q,void*en,void*top,void*pl,void*pu){
 assert(!active);active=true;logs.emplace_back();rec&z=logs.back();z.n=*n;
 T t=now();charge(n,at,pair,q,en,top,pl,pu);z.wall=now()-t;active=false;
 assert(z.x.size()>=size_t(*n)&&!memcmp(q,z.x.data(),*n*8));
}
}
