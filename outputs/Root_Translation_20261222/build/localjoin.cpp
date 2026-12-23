// Multi-root queries on an actual ordered, finite graph. No periodic completion.
#define execute locked_execute
#include "../ref/enum.cpp"
#undef execute
using mask=uint32_t;
constexpr int B=27,W=32,L=64,C=(B-1)*W,N=(2*B-1)*W,H=2048;
struct Slot {uint64_t lanes;int delta,diff;};
struct Back {int prev,delta;mask loc;uint64_t flag;};
struct Row {Slot s[L];mask priority[L],eligible,special;int d;};
struct Cell{uint64_t key;mask seen;};
struct Result{ll compiled,events,paid,keys,delivered,expands,checked;};
#ifdef COUNT
#define PLUS(expr) stats.expr
#else
#define PLUS(expr) ((void)0)
#endif
struct Multi {
 int n,p,K,U,*buffer,anchor;
 const int*t;
 Row line[W];Back bk[W*L];int head[W],arcs;
 uint64_t slots[N];mask end[N];unsigned char age[N],inpath[N],gen[H];
 Cell tab[H];uint64_t own[B][128];unsigned char local_age[B][128];
 mask active; int ticks[B],filled[B],path[5],vertex[5];
 Result stats;
 const int* row(int i)const{return t+i*66;}
 static int degree(const int*b){return b[65]==1?0:b[65];}
 bool build(const int*input,int size,int k,int u){
  n=size;K=k;U=u;t=input;p=n/B;
  if(p==0||n%B||p>W||U<1||U>64||K<1)return false;
  arcs=0;fill(head,head+p,-1);
  for(int a=0;a<p;++a){
   Row &z=line[a];z.eligible=z.special=0;int pick=a;z.d=0;
   for(int j=a;j<n;j+=p){
    int d=degree(row(j));if(d>z.d){z.d=d;pick=j;}
   }
   if(!z.d)continue;
   if(z.d>63)return false;
   const int*b=row(pick);
   for(int i=0;i<z.d;i++){
    int w=b[i]-1;if(w<0||w>=n)return false;
    for(int j=0;j<i;j++)if(b[j]==b[i])return false;
    int q=w%p,delta=(w/p-pick/p)*W+q-a;
    z.s[i]={0,delta,w-pick};z.priority[i]=0;
    bk[arcs]={head[q],delta,0,1ULL<<i};head[q]=arcs++;
   }
   int base=arcs-z.d;
   for(int j=0,v=a;j<B;j++,v+=p){
    const int*y=row(v);int d=degree(y);if(!d)continue;
    mask bit=1u<<j;
    int i=0,f=-1;
    for(int l=0;l<d;l++){
     int diff=y[l]-1-v;
     while(i<z.d&&z.s[i].diff!=diff)i++;
     if(i==z.d)return false;
     z.s[i].lanes|=uint64_t(bit)<<(B-1);
     bk[base+i].loc|=bit;
     if(f<0&&y[l]!=1){
      f=l;
      if(l){z.priority[i]|=bit;z.special|=bit;}
     }
     ++i;
    }
    if(f>=0&&y[64]!=1)z.eligible|=bit;
   }
  }
  memset(local_age,0,sizeof local_age);memset(inpath,0,sizeof inpath);memset(gen,0,sizeof gen);
  memset(age,0,sizeof age);return true;
 }
 inline void start(int v){
  if(age[v]!=anchor){age[v]=anchor;slots[v]=0;end[v]=0;}
 }
 inline void reverse(int c){
  for(int i=head[c];i>=0;i=bk[i].prev){
   auto&e=bk[i];int src=C+c-e.delta;
   // Zero-displacement return and the exact block where the return exists.
   start(src);slots[src]|=e.flag;
   end[src]|=mask((uint64_t(e.loc)<<(B-1))>>(src/32));
   for(int j=head[src%W];j>=0;j=bk[j].prev){
    auto&h=bk[j];int prev=src-h.delta;
    if(unsigned(prev)<N){start(prev);slots[prev]|=h.flag;}
   }
  }
 }
 template<int l> inline mask first(mask m){
  // Exact relative vertex set, sorted using bounded insertion, no root in key.
  int a[5];
  for(int i=0;i<l-1;i++){
   int w=vertex[i]+1,j=i;while(j&&a[j-1]>w){a[j]=a[j-1];--j;}a[j]=w;
  }
  uint64_t key=0;
  for(int i=0;i<l-1;i++)key=(key<<11)|a[i];

  unsigned home=(key*11400714819323198485ull)>>(64-7);
  mask hit=0;
  while(m){
   int q=__builtin_ctz(m);m&=m-1;
   unsigned i=home;
   while(local_age[q][i]==anchor&&own[q][i]!=key)i=(i+1)&127;
   if(local_age[q][i]!=anchor){
    local_age[q][i]=anchor;own[q][i]=key;hit|=(1u<<q);
   }
  }
  return hit;
 }
 template<int l> inline void output(int j){
  int k=filled[j]++,v=anchor+j*p;
  int *o=buffer+(v-1)*(11*U);
  for(int i=0;i<l-1;i++)o[10*k+i]=v+path[i];
  o[10*k+l-1]=v;o[10*U+k]=l;
  if(k+1==U)active&=~(1u<<j);
  PLUS(delivered++);
 }
 template<int l,bool share> inline void emit(mask m){
  if(!m)return;
  PLUS(events++);PLUS(paid+=__builtin_popcount(m));
  if constexpr(share){
   mask fresh=first<l>(m);
   while(m){
    int j=__builtin_ctz(m);m&=m-1;
    if(++ticks[j]==K)active&=~(1u<<j);
    if(fresh&(1u<<j))output<l>(j);
   }
  }else{
   while(m){
    int j=__builtin_ctz(m);m&=m-1;
    if(++ticks[j]==K)active&=~(1u<<j);
    if(first<l>(1u<<j))output<l>(j);
   }
  }
 }
 template<int h,bool share> inline void take(int code,int delta,const Slot&e,mask m){
  PLUS(checked++);
  m &= mask(e.lanes>>(code/32)) & active;
  if(!m)return;
  int w=code+e.delta;
  if(w==C+anchor-1){
   if constexpr(h>=2)emit<h+1,share>(m);
  }else if(!inpath[w]){
   path[h]=delta+e.diff;vertex[h]=w;
   if constexpr(h==4){
    if(age[w]==anchor)emit<6,share>(m&end[w]);
   }else{
    inpath[w]=1;
    search<h+1,share>(w,delta+e.diff,m);
    inpath[w]=0;
   }
  }
 }
 template<int h,bool share> void search(int v,int delta,mask m){
  PLUS(expands++);Row& z=line[v%W];
  if constexpr(h==4){
   if(age[v]!=anchor)return;
   uint64_t list=slots[v];
   while(list){
    int i=__builtin_ctzll(list);list&=list-1;
    take<h,share>(v,delta,z.s[i],m);
   }
  }else{
   for(int i=0;i<z.d && (m&active);++i)take<h,share>(v,delta,z.s[i],m);
  }
 }
 template<bool share> void sweep(int*buf){
  buffer=buf;stats={};stats.compiled=1;
  memset(buffer,0,44*U*n);
  for(int c=0;c<p;++c){
   Row&z=line[c];active=z.eligible;
   if(!active)continue;
   memset(ticks,0,sizeof ticks);memset(filled,0,sizeof filled);
   anchor=c+1;reverse(c);
   if(z.special){
    for(int i=0;i<z.d;i++)if(z.priority[i])take<0,share>(C+c,0,z.s[i],z.priority[i]);
    for(int i=0;i<z.d&&active;i++)take<0,share>(C+c,0,z.s[i],~z.priority[i]);
   }else search<0,share>(C+c,0,active);
   for(int j=0;j<B;j++)buffer[(c+j*p+1)*11*U-1]=min(U-1,filled[j]);
  }
 }
};
extern "C" void execute(int arm,const int*in,int n,int k,int u,int*dst,int reps,ll*d){
 Meter met;Multi a;ll prep=0;ll t=now_ns();
 for(int j=0;j<reps;j++){
  ll q=now_ns();bool ok=a.build(in,n,k,u);
  if(ok){
   prep+=now_ns()-q;
   if(arm==0)a.sweep<true>(dst);else a.sweep<false>(dst);
  }else{
   Kernel<Join> g(n,in,k,u,met);prep+=now_ns()-q;g.sweep(dst);a.stats={};
  }
  asm volatile(""::"r"(dst):"memory");
 }
 d[0]=now_ns()-t;d[1]=prep;memcpy(d+2,&a.stats,sizeof a.stats);
}

