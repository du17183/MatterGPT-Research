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
enum {Plain,Stop,One,Index,Join,Lazy,Dist,BS};
struct Edge{int v,j;};
struct Meter{ll visits=0, reverse=0, passes=0, emitted=0, classes=0, budget=0, filled=0,terminal=0,filter=0;};
#ifdef MEASURE
#define ADD(expr) met.expr
#else
#define ADD(expr) ((void)0)
#endif
template<int A> struct Kernel{
 static constexpr bool close=A>=Stop && A<=Lazy, eager=A==Index || A==Join, barrier=A==BS || A==Dist;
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

 int mark[128];uint64_t packed[128];
 inline bool event(int l,int count){
  paid+=min(K-paid,count);path[l-1]=root;
  unsigned int x[5];
  for(int i=0;i<l-1;i++){
   unsigned w=path[i];int j=i;
   while(j&&x[j-1]>w){x[j]=x[j-1];--j;}x[j]=w;
  }
  uint64_t key=0;
  for(int j=0;j<l-1;j++)key=(key<<11)|x[j];
  unsigned h=(key*11400714819323198485ull)>>(64-7);
  while(mark[h]==root&&packed[h]!=key)h=(h+1)&127;
  if(mark[h]!=root){
   mark[h]=root;packed[h]=key;size[used]=l;
   memcpy(out+10*used,path,4*l);++used;
  }
  return paid>=K||used>=U;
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
 void sweep(int* buffer){ assert(n<=2047);memset(mark,0,sizeof mark);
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
 switch(arm){R(Plain);R(Stop);R(One);R(Index);R(Join);R(Lazy);R(Dist);R(BS);default:assert(false);}
}

