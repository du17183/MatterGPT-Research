// Fresh implementation of an ordered rooted short-cycle query for the local
// legacy86 NBF interface. Reindex graph only inside one explicit helper call.
// 1=Walk (simple DFS + streaming keys, emits up to 500 occurrences)
// 2=Stop (also terminates at the twentieth distinct vertex set)
// 3=One  (first eligible ordering suffices)
// 4=Join (One with last-two-slot feasibility index)
// 5=Index (Stop with the same last-two-slot index)
#include <algorithm>
#include <vector>
#include <array>
struct Link {int src,slot;};
struct Graph {
 int n=0,w=0;const int *ptr=nullptr;
 std::vector<std::vector<Link>> incoming;
 std::vector<int> deg;
 std::vector<unsigned char> visit,closes;
 std::vector<uint64_t> mask;
 bool setup(int N,int W,const int *a){
  ptr=nullptr;if(N<1||N>100000||W<2||W>64)return false;
  n=N;w=W;deg.resize(n+1);
  incoming.resize(n+1);for(auto &v:incoming)v.clear();
  visit.assign(n+1,0);mask.assign(n+1,0);closes.assign(n+1,0);
  for(int i=1;i<=n;i++){
   const int*b=a+(i-1)*w;int d=b[w-1];
   if(d<0||d>=w || d>n)return false;
   deg[i]=d==1?0:d;
   for(int j=0;j<deg[i];j++){
    if(b[j]<1||b[j]>n)return false;
    incoming[b[j]].push_back({i,j});
   }
  }
  ptr=a;return true;
 }
};
static thread_local Graph g;
static int last=0;
static void fresh(){last=0;g.ptr=nullptr;}
struct Query{
 int root,*out,*sizes,used=0,events=0;
 int path[6],sets[20][6];
 uint32_t key[20];
 uint64_t scan=0,back=0,pruned=0;
 bool emit(int len,int multiplicity,bool stop20){
  // multiplicity consecutive closures via duplicate last edges.
  events+=std::min(multiplicity,500-events);
  if(used<20){
   path[len-1]=root;
   int a[6];uint32_t h=0;
   for(int i=0;i<len;i++){
    int v=path[i];h+=uint32_t(v)*uint32_t(v+3);
    int j=i;while(j>0 && v<a[j-1]){a[j]=a[j-1];j--;}a[j]=v;
   }
   int t=0;
   for(;t<used;t++) if(key[t]==h && sizes[t]==len && !memcmp(sets[t],a,sizeof(int)*len))break;
   if(t==used){
    key[t]=h;sizes[t]=len;memcpy(sets[t],a,sizeof(int)*len);
    memcpy(out+t*10,path,sizeof(int)*len);used++;
   }
  }
  return events==500||(stop20&&used==20);
 }
 template<int L,bool join,bool early>
 bool explore(int v){
  if constexpr(L==5){
   if(g.closes[v])return emit(6,g.closes[v],early);
   return false;
  }else{
   const int *b=g.ptr+(v-1)*g.w;
   int d=g.deg[v];
   uint64_t slots=0;
   if constexpr(join&&L==4){
    slots=g.mask[v];pruned+=d-__builtin_popcountll(slots);
   }else slots=(uint64_t(1)<<d)-1;
   while(slots){
    int j=__builtin_ctzll(slots);slots&=slots-1;
    int t=b[j];scan++;
    if(t==root){
     if(L>=2&&emit(L+1,1,early))return true;
    }else if(!g.visit[t]){
     path[L]=t;g.visit[t]=1;
     bool done=explore<L+1,join,early>(t);
     g.visit[t]=0;
     if(done)return true;
    }else back++;
   }
   return false;
  }
 }
 template<bool join,bool early,bool one>
 void visit_root(){
  int d=g.deg[root];const int *b=g.ptr+(root-1)*g.w;
  if(g.n<=2||b[g.w-2]==1||!d)return;
  for(auto a:g.incoming[root]){
   g.closes[a.src]++;
   if constexpr(join){
    g.mask[a.src]|=1ull<<a.slot;
    for(auto h:g.incoming[a.src])g.mask[h.src]|=1ull<<h.slot;
   }
  }
  bool done=false;
  for(int first=0;first<d;first++){
   if(b[first]==1)continue;
   counters[6]++;
   for(int ix=0;ix<d;ix++){
    int j=ix==0?first:(ix<=first?ix-1:ix);
    int t=b[j];if(t==root)continue;
    path[0]=t;g.visit[t]=1;
    done=explore<1,join,early>(t);g.visit[t]=0;
    if(done)break;
   }
   if(one||done)break;
  }
  for(auto a:g.incoming[root]){
   g.closes[a.src]=0;
   if constexpr(join){
    g.mask[a.src]=0;
    for(auto h:g.incoming[a.src])g.mask[h.src]=0;
   }
  }
  sizes[19]=std::min(19,used);
  counters[3]+=events;counters[4]+=used;counters[5]+=scan;
  counters[7]+=(used==20);counters[8]+=(events==500);
  counters[9]+=pruned;counters[10]+=back;
 }
};
static bool compute(int n,int w,const int*nb,int r,int*out,int*s,int mode){
 if(r<1||r>n||mode<1||mode>5)return false;
 if(g.ptr!=nb||g.n!=n||g.w!=w||r!=last+1||r==1){
  if(!g.setup(n,w,nb))return false;
  counters[11]++;
 }else counters[12]++;
 last=r;
 memset(out,0,200*sizeof(int));memset(s,0,20*sizeof(int));
 Query q{r,out,s};
 switch(mode){
 case 1:q.visit_root<false,false,false>();break;
 case 2:q.visit_root<false,true,false>();break;
 case 3:q.visit_root<false,true,true>();break;
 case 4:q.visit_root<true,true,true>();break;
 case 5:q.visit_root<true,true,false>();break;
 }
 return true;
}
