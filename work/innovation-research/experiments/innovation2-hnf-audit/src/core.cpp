// Same precomputed inverse rows and scalar tests in all compiled arms.
#include <cmath>
#include <algorithm>
#include <cstdint>
using std::abs;
constexpr double eps0=2e-7;
template<bool count> inline void inc(int64_t*stat,int j){if(count)++stat[j];}
template<bool count> static inline int check(int mode,const double*fc,int n,const int* lens,int ng,int g,
 const double* box,const double* H,const int* jump,int size,int64_t* stat){
 double tol[3]={.25/box[0],.25/box[1],.25/box[2]};
 int idx[256];
 // D/T require only the smallest orbit of equal species. No site is filtered using a target label.
 int m=lens[0]; for(int i=0;i<m;i++)idx[i]=i;
 if(mode==0){
  // Version-pinned signed PBC intersection at the pre-pass, just as in pymatgen 2025.6.14.
  int base=0;
  for(int t=0;t<ng;t++){
   int end=base+lens[t];
   for(int b=base;b<end;b++){
    int kept=1;
    // Zero displacement has the trivial self witness.
    for(int r=1;r<m;r++){
     int v=3*idx[r];
     bool found=false;
     for(int u=base;u<end;u++){
      inc<count>(stat,0);
      bool ok=true;
      for(int k=0;k<3;k++){
       double w=(fc[v+k]-fc[k])-(fc[3*u+k]-fc[3*b+k]);
       w-=std::nearbyint(w);
       // Native pre-pass is signed. Preserve any ambiguous half-box round-off cases.
       if(w>2*tol[k]+eps0 && abs(abs(w)-.5)>eps0){ok=false;break;}
      }
      if(ok){found=true;break;}
     }
     if(found)idx[kept++]=idx[r];
    }
    m=kept;
    if(m==1 && std::max({tol[0],tol[1],tol[2]})+eps0 < 1./g)return 0;
   }
   base=end;
  }
 }
 auto exists=[&](const double* x){
  if(x[0]==0 && x[1]==0 && x[2]==0)return true;
  inc<count>(stat,1);
  for(int i=0;i<m;i++){
   inc<count>(stat,2);
   int v=3*idx[i];bool ok=true;
   for(int k=0;k<3;k++){
    double diff=x[k]-(fc[v+k]-fc[k]);diff-=std::nearbyint(diff);
    if(abs(diff)>tol[k]+eps0){ok=false;break;}
   }
   if(ok)return true;
  }
  return false;
 };
 if(mode<2){
  for(int i=0;i<size;i++){
   const double*h=H+9*i;
   inc<count>(stat,3);
   if(exists(h)&&exists(h+3)&&exists(h+6))return 1;
  }
 } else {
  // Factorize identical suffixes (rows of H^-1 read from last to first).
  for(int i=0;i<size;){
   int end=jump[2*i];inc<count>(stat,4);
   if(!exists(H+9*i)){i=end;continue;}
   while(i<end){
    int stop=jump[2*i+1];inc<count>(stat,5);
    if(!exists(H+9*i+3)){i=stop;continue;}
    for(;i<stop;i++){inc<count>(stat,3);if(exists(H+9*i+6))return 1;}
   }
  }
 }
 return 0;
}
extern "C" int solve(int mode,const double*fc,int n,const int*lens,int ng,int g,const double*box,const double*H,const int*jump,int size,int64_t*stat){
 if(ng<1 || n<1 || n>256 || g<2 || g>12 || size<1)return 1;
 if(stat)return check<true>(mode,fc,n,lens,ng,g,box,H,jump,size,stat);
 return check<false>(mode,fc,n,lens,ng,g,box,H,jump,size,nullptr);
}
extern "C" int repeat_solve(int repeat,int mode,const double*fc,int n,const int*lens,int ng,int g,const double*box,const double*H,const int*jump,int size){
 int z=0;for(int i=0;i<repeat;i++)z+=solve(mode,fc,n,lens,ng,g,box,H,jump,size,nullptr);return z;
}
