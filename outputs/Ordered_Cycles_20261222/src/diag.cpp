// Supplemental audit after protocol lock, not pooled with the primary timing.
#define execute unrelated
#include "enum.cpp"
#undef execute
// The one-order rooted enumerators share the output projector and initial graph format.
struct StaticTail:Kernel<One>{
 vector<uint64_t> keep;
 vector<int> stamp;
 StaticTail(int n,const int*t,int k,int u,Meter&m):Kernel<One>(n,t,k,u,m),keep(n+1),stamp(n+1){}
 void add(int w){
  for(int i=off[w];i<off[w+1];++i){
   auto [v,j]=edge[i];
   if(stamp[v]!=root){stamp[v]=root;keep[v]=0;}
   keep[v]|=(1ULL<<j);
  }
 }
 template<int h> bool enumerate(int v){
  if constexpr(h==5){
   return ends[v] && event(6,ends[v]);
  }else{
   const int*a=row(v);
   if constexpr(h==4){
    if(stamp[v]!=root)return false;
    for(uint64_t z=keep[v];z;z&=z-1){
     int w=a[__builtin_ctzll(z)];
     if(w==root){if(event(5,1))return true;}
     else if(!on[w]){
      path[4]=w;
      if(ends[w]&&event(6,ends[w]))return true;
     }
    }
   }else{
    for(int j=0;j<deg[v];j++){
     int w=a[j];
     if(w==root){
      if constexpr(h>=2)if(event(h+1,1))return true;
     }else if(!on[w]){
      path[h]=w;on[w]=1;
      bool cut=enumerate<h+1>(w);
      on[w]=0;if(cut)return true;
     }
    }
   }
   return false;
  }
 }
 void sweep(int*buffer){
  for(int r=1;r<=n;r++){
   root=r;paid=used=0;
   out=buffer+(r-1)*(11*U);size=out+10*U;memset(out,0,44*U);
   auto b=row(r);int d=deg[r];if(n<=2||b[64]==1||d==0)continue;
   int f=0;while(f<d&&b[f]==1)f++;if(f==d)continue;
   // Inverted lists for all w at distance 0 or 1; root id as generation stamp.
   add(r);
   for(int i=off[r];i<off[r+1];i++){
    int w=edge[i].v;if(!ends[w]++ && w!=r)add(w);
   }
   for(int i=0;i<d;i++){
    int w=b[i==0?f:(i<=f?i-1:i)];
    if(w==r)continue;
    on[w]=1;path[0]=w;bool cut=enumerate<1>(w);on[w]=0;
    if(cut)break;
   }
   size[U-1]=min(U-1,used);
   for(int i=off[r];i<off[r+1];i++)ends[edge[i].v]=0;
  }
 }
};
// NetworkX 3.4.2 bounded root search, using recursion for frames,
// dense locks and sparse lists for the blocker sets. An interrupted generator
// discards all root-local data. The graph wrapper preserves repeated slots.
struct NXBound:Kernel<Plain>{
 vector<int> lock,touched;
 vector<vector<int>> blockers;
 vector<pair<int,int>> work;
 NXBound(int n,const int*t,int k,int u,Meter&m):Kernel<Plain>(n,t,k,u,m),lock(n+1,6),blockers(n+1){touched.reserve(n);}
 void relax(int v,int b){
  work.clear();work.emplace_back(v,b);
  while(!work.empty()){
   auto [w,l]=work.back();work.pop_back();
   if(lock[w]>=7-l)continue;
   lock[w]=7-l;
   for(int p:blockers[w])if(!on[p])work.emplace_back(p,l+1);
  }
 }
 int runframe(int v,int h,int f){
  auto a=row(v);int ret=6;
  for(int i=0;i<deg[v];++i){
   int w=a[h?i:(i==0?f:(i<=f?i-1:i))];
   if(w==root){
    if(h>=2&&event(h+1,1))return -1;
    ret=1;
   }else if(h+1<lock[w]){
    path[h]=w;on[w]=1;lock[w]=h+2;touched.push_back(w);
    int got=runframe(w,h+1,0);
    if(got<0)return -1;
    ret=min(ret,got);
   }
  }
  on[v]=0;
  if(ret<6)relax(v,ret);
  else for(int i=0;i<deg[v];++i){
   int w=a[i];auto &xs=blockers[w];if(xs.empty())touched.push_back(w);
   if(find(xs.begin(),xs.end(),v)==xs.end())xs.push_back(v);
  }
  return ret;
 }
 void sweep(int*buf){
  for(int r=1;r<=n;++r){
   root=r;paid=used=0;
   out=buf+(r-1)*(11*U);size=out+10*U;memset(out,0,44*U);
   const int*b=row(r);int d=deg[r];if(n<=2||b[64]==1||d==0)continue;
   int f=0;while(f<d&&b[f]==1)f++;if(f==d)continue;
   touched.clear();touched.push_back(r);on[r]=1;lock[r]=0;
   runframe(r,0,f);
   size[U-1]=min(U-1,used);
   for(int w:touched){on[w]=0;lock[w]=6;blockers[w].clear();}
  }
 }
};
template<class C> void challenge(const int*nb,int n,int K,int U,int*buf,int rep,ll *delta){
 Meter m;ll t=now_ns(),prep=0;
 for(int j=0;j<rep;j++){
  ll a=now_ns();C g(n,nb,K,U,m);prep+=now_ns()-a;
  g.sweep(buf);
  asm volatile(""::"r"(buf):"memory");
 }
 delta[0]=now_ns()-t;delta[1]=prep;
}
extern "C" void execute(int arm,const int*nb,int n,int K,int U,int*buf,int rep,ll*d){
 if(arm==0)challenge<StaticTail>(nb,n,K,U,buf,rep,d);
 if(arm==1)challenge<NXBound>(nb,n,K,U,buf,rep,d);
}

