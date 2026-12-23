// Supplemental audit after protocol lock, not pooled with the primary timing.
#define execute unrelated
// All timings start with the same read-only ordered table of slots, degree at column 65.
// A reverse CSR, when used, lives for exactly one all-roots sweep.
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <vector>
#include <chrono>
#include <cassert>
using namespace std;
using ll=long long;
static inline ll now_ns(){return chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now().time_since_epoch()).count();}
enum {Plain,Stop,One,Index,Join,Lazy,Dist,BS,OnlyK,OnlyU};
struct Edge{int v,j;};
struct Meter{ll visits=0, reverse=0, passes=0, emitted=0, classes=0, budget=0, filled=0,terminal=0,filter=0;};
#ifdef MEASURE
#define ADD(expr) met.expr
#else
#define ADD(expr) ((void)0)
#endif
template<int A> struct Kernel{
 static constexpr bool close=(A>=Stop && A<=Lazy)||A==OnlyU||A==OnlyK, eager=A==Index || A==Join||A==OnlyK||A==OnlyU, barrier=A==BS || A==Dist;
 int n,K,U;
 const int* table;
 vector<int> off,cnt,deg;
 vector<Edge> edge;
 vector<unsigned char> on,ends;
 vector<uint64_t> bits;
 vector<int> epoch;
 vector<int> bound,changed,queue;
 Meter& met;
 inline const int* row(int v)const{return table+66*(v-1);}
 Kernel(int n,const int* tab,int K,int U,Meter& met):n(n),K(K),U(U),table(tab),deg(n+1),on(n+1,0),met(met){
  int m=0;
  for(int i=1;i<=n;++i){int d=row(i)[65];deg[i]=d==1?0:d;m+=deg[i];}
  if constexpr(A!=Plain){
   off.resize(n+2);edge.resize(m);
   for(int i=1;i<=n;++i)for(int j=0;j<deg[i];++j)off[row(i)[j]+1]++;
   for(int i=1;i<=n+1;++i)off[i]+=off[i-1];
   cnt=off;
   for(int i=1;i<=n;++i)for(int j=0;j<deg[i];++j)edge[cnt[row(i)[j]]++]={i,j};
  }
  if constexpr(close)ends.resize(n+1);
  if constexpr(eager||A==Lazy)bits.resize(n+1);
  if constexpr(A==Lazy)epoch.resize(n+1);
  if constexpr(barrier){bound.assign(n+1,6);changed.reserve(n);queue.reserve(n);}
 }
 int root,used,paid,*out,*size;
 int path[6],keys[64][6];uint32_t fp[64];
 inline bool event(int l,int count){
  if constexpr(A!=OnlyU) paid+=min(K-paid,count); if constexpr(A==OnlyK){if(used>=U)return paid>=K;}
  path[l-1]=root;
  int x[6];uint32_t h=0;
  for(int i=0;i<l;i++){
   int v=path[i];h+=uint32_t(v)*uint32_t(v+3);
   int j=i;while(j>0&&v<x[j-1]){x[j]=x[j-1];--j;}x[j]=v;
  }
  int j=0;
  for(;j<used;j++)if(fp[j]==h && size[j]==l && memcmp(keys[j],x,4*l)==0)break;
  if(j==used){
   memcpy(out+10*j,path,4*l); memcpy(keys[j],x,4*l);size[j]=l;fp[j]=h;++used;
  }
  if constexpr(A==OnlyU)return used>=U; if constexpr(A==OnlyK)return paid>=K; return paid>=K||used>=U;
 }
 inline void setup(int r){
  for(int i=off[r];i<off[r+1];i++){
   auto [w,j]=edge[i]; ++ends[w];ADD(reverse++);
   if constexpr(eager){
    bits[w]|=1ULL<<j;
    for(int p=off[w];p<off[w+1];p++){auto e=edge[p];bits[e.v]|=1ULL<<e.j;ADD(reverse++);}
   }
  }
 }
 inline void finish(int r){
  for(int i=off[r];i<off[r+1];i++){
   auto w=edge[i].v;ends[w]=0;ADD(reverse++);
   if constexpr(eager){
    bits[w]=0;
    for(int p=off[w];p<off[w+1];p++){bits[edge[p].v]=0;ADD(reverse++);}
   }
  }
 }
 // Static reverse BFS (Dist), and tight cascading barriers (BS).
 inline void cascade(int x,bool first){
  queue.clear();queue.push_back(x);
  for(size_t h=0;h<queue.size();h++){
   int u=queue[h],d=bound[u]+1;
   if(d>=6)break;
   for(int j=off[u];j<off[u+1];j++){
    int p=edge[j].v;ADD(reverse++);
    if(bound[p]>d&&!on[p]){
     if(first)changed.push_back(p);
     bound[p]=d;queue.push_back(p);
    }
   }
  }
 }
 // Return -1 to indicate output prefix already complete. In BS, return the
 // minimum distance to a fruitful leaf (7 if none); short returns aid barriers
 // even when not eligible to be charged to the output stream.
 template<int h> inline int step(int w,int& sd){
  ADD(visits++);
  if constexpr(barrier)if(bound[w]+h>=6)return 0;
  if(w==root){
   if constexpr(A==BS)sd=1;
   if constexpr(h>=2)if(event(h+1,1))return -1;
  }else if constexpr(h<5){
   if(!on[w]){
    path[h]=w;on[w]=1;int v=walk<h+1>(w);on[w]=0;
    if(v<0)return -1;
    if constexpr(A==BS)sd=min(sd,1+v);
   }
  }
  return 0;
 }
 template<int h> int walk(int v){
  if constexpr(close && h==5){
   ADD(terminal++);
   return ends[v]&&event(6,ends[v])?-1:0;
  }else{
   int sd=7,d=deg[v];const int*b=row(v);
   if constexpr((eager || A==Lazy) && h==4){
    if constexpr(A==Lazy){
     if(epoch[v]!=root){
      uint64_t mask=0;
      for(int i=0;i<d;++i){int w=b[i];if(w==root||ends[w])mask|=1ULL<<i;ADD(filter++);}
      epoch[v]=root;bits[v]=mask;
     }
    }
    uint64_t slots=bits[v];
    while(slots){int i=__builtin_ctzll(slots);slots&=slots-1;if(step<h>(b[i],sd)<0)return -1;}
   }else{
    for(int j=0;j<d;++j)if(step<h>(b[j],sd)<0)return -1;
   }
   if constexpr(A==BS){
    if(sd<=6){bound[v]=sd;cascade(v,false);}else bound[v]=7-h;
   }
   return sd;
  }
 }
 void sweep(int* buffer){
  for(int r=1;r<=n;++r){
   root=r;paid=used=0;
   out=buffer+(r-1)*(11*U);size=out+10*U;memset(out,0,44*U);
   const int*b=row(r);int d=deg[r];if(n<=2||b[64]==1||d==0)continue;
   int f=0;while(f<d&&b[f]==1)f++;if(f==d)continue;
   if constexpr(close)setup(r);
   if constexpr(barrier){changed.clear();changed.push_back(r);bound[r]=0;cascade(r,true);}
   on[r]=1;
   for(int first=f;first<d;first++){
    if(b[first]==1)continue;
    ADD(passes++);
    bool done=false;int sd=7;
    for(int i=0;i<d;i++){
     int w=b[i==0?first:(i<=first?i-1:i)];
     if(step<0>(w,sd)<0){done=true;break;}
    }
    if(done||!(A==Stop||A==Index))break;
   }
   on[r]=0;
   if constexpr(close)finish(r);
   if constexpr(barrier){for(int x:changed)bound[x]=6;}
   size[U-1]=min(U-1,used);
   ADD(emitted+=paid);ADD(classes+=used);ADD(budget+=(paid==K));ADD(filled+=(used==U));
  }
 }
};
template<int A> void run(const int*nbr,int n,int K,int U,int*buf,int repeat,ll *delta){
 Meter m;
 ll t=now_ns(),prep=0;
 for(int j=0;j<repeat;j++){
  ll a=now_ns();
  Kernel<A> g(n,nbr,K,U,m);
  prep+=now_ns()-a;
  g.sweep(buf);
  asm volatile(""::"r"(buf):"memory");
 }
 delta[0]=now_ns()-t;delta[1]=prep;memcpy(delta+2,&m,sizeof m);
}
extern "C" void execute(int arm,const int*nb,int n,int K,int U,int*buf,int repeat,ll *delta){
 assert(U>=1&&U<=64&&K>=1&&sizeof(int)==4&&sizeof(Meter)==72);
 #define R(x) case x:run<x>(nb,n,K,U,buf,repeat,delta);break
 switch(arm){R(Plain);R(Stop);R(One);R(Index);R(Join);R(Lazy);R(Dist);R(BS);R(OnlyK);R(OnlyU);default:assert(false);}
}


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
 if(arm==4 || arm==8 || arm==9)unrelated(arm,nb,n,K,U,buf,rep,d); if(arm==0)challenge<StaticTail>(nb,n,K,U,buf,rep,d);
 if(arm==1)challenge<NXBound>(nb,n,K,U,buf,rep,d);
}

