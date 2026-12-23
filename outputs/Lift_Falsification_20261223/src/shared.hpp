// Complete all-root batch. A query is a root with the last edge returning to it.
// Mode 0: MS-BFS propagation in reverse, in 64-query tiles, with witness slots.
// Mode 1: shared HC(v,2) results compressed by target and first slot.
// Mode 2: ordered 3+3 join using shared HC(v,3) results by physical vertex.
struct Tail {int a,b,next;};
template<int mode> struct Batch: Kernel<Plain>{
 int stride;
 vector<int> prev,rev,revslot,heads,last;
 vector<unsigned char> ways;
 vector<M> firstSlot,reach;
 vector<Tail> tails;
 Batch(const int*t,int nn,Meter&m):Kernel<Plain>(nn,t,500,20,m),stride(nn+1){
  memset(mark,0,sizeof(mark));
  if constexpr(mode==0){
   prev.assign(stride,-1);reach.resize(stride);firstSlot.resize(64*stride);ways.resize(64*stride);
   int total=0;for(int i=1;i<=nn;i++)total+=deg[i];
   rev.reserve(2*total);revslot.reserve(total);
   for(int i=1;i<=nn;i++)for(int j=0;j<deg[i];j++){
    int w=row(i)[j];rev.push_back(prev[w]);rev.push_back(i);
    prev[w]=revslot.size();revslot.push_back(j);
   }
  }else if constexpr(mode==1){
   ways.resize(stride*stride);firstSlot.resize(stride*stride);
   for(int v=1;v<=n;v++){
    auto a=firstSlot.data()+stride*v;auto b=ways.data()+stride*v;
    for(int j=0;j<deg[v];j++){
     int w=row(v)[j];M bit=1ull<<j;
     ++b[w];a[w]|=bit;
     for(int k=0;k<deg[w];k++)a[row(w)[k]]|=bit;
    }
   }
  }else{
   heads.assign(stride*stride,-1);last.resize(stride);tails.reserve(24*n);
   for(int v=1;v<=n;v++){
    auto add=[&](int r,int a,int b){
     if(r==v)return;
     int&top=heads[v*stride+r];int pos=tails.size();
     if(top<0)top=pos;else tails[last[r]].next=pos;
     last[r]=pos;tails.push_back({a,b,-1});
    };
    for(int i=0;i<deg[v];i++){
     int a=row(v)[i];if(a==v)continue;add(a,0,0);
     for(int j=0;j<deg[a];j++){
      int b=row(a)[j];if(b==a||b==v)continue;add(b,a,0);
      for(int k=0;k<deg[b];k++){
       int r=row(b)[k];if(r!=b&&r!=a)add(r,a,b);
      }
     }
    }
   }
  }
 }
 void tile(int start){
  fill(reach.begin(),reach.end(),0);
  int stop=min(n+1,start+64);
  fill_n(firstSlot.data(),(stop-start)*stride,M{0});
  fill_n(ways.data(),(stop-start)*stride,0);
  // Visit depth one. Retain all witnesses (including repeated slots).
  for(int r=start;r<stop;r++){
   int off=(r-start)*stride;M bit=1ull<<(r-start);
   for(int i=prev[r];i>=0;i=rev[2*i]){
    int w=rev[2*i+1];reach[w]|=bit;
    ++ways[off+w];firstSlot[off+w]|=1ull<<revslot[i];
   }
  }
  // Visit depth two once per active intermediate vertex for the whole tile.
  for(int v=1;v<=n;v++)if(reach[v])
   for(int i=prev[v];i>=0;i=rev[2*i]){
    int w=rev[2*i+1];M flag=1ull<<revslot[i];
    for(M m=reach[v];m;m&=m-1)firstSlot[__builtin_ctzll(m)*stride+w]|=flag;
   }
 }
 int addr(int v)const{if constexpr(mode==0)return ((root-1)&63)*stride+v;else return stride*v+root;}
 template<int h> inline bool go(int v){
  if constexpr(h==3&&mode==2){
   for(int k=heads[v*stride+root];k>=0;k=tails[k].next){
    auto z=tails[k];
    if(z.a&&on[z.a])continue;
    if(z.b&&on[z.b])continue;
    path[3]=z.a;path[4]=z.b;
    if(event(z.b?6:(z.a?5:4),1))return true;
   }
  }else if constexpr(h==4){
   auto t=row(v);
   for(M slots=firstSlot[addr(v)];slots;slots&=slots-1){
    int w=t[__builtin_ctzll(slots)];
    if(w==root){if(event(5,1))return true;}
    else if(!on[w]){
     path[4]=w;int cnt=ways[addr(w)];
     if(cnt&&event(6,cnt))return true;
    }
   }
  }else{
   const int*t=row(v);
   for(int j=0;j<deg[v];j++){
    int w=t[j];
    if(w==root){if constexpr(h>=2){if(event(h+1,1))return true;}}
    else if(!on[w]){
     path[h]=w;on[w]=1;bool cut=go<h+1>(w);on[w]=0;if(cut)return true;
    }
   }
  }
  return false;
 }
 void sweep(int*dst){
  memset(dst,0,n*880);
  for(root=1;root<=n;root++){
   if constexpr(mode==0)if((root-1)%64==0)tile(root);
   int d=deg[root];auto t=row(root);if(!d||t[64]==1)continue;
   int f=0;while(f<d&&t[f]==1)f++;if(f==d)continue;
   out=dst+220*(root-1);size=out+200;paid=used=0;on[root]=1;
   for(int i=0;i<d;i++){
    int w=t[i==0?f:(i<=f?i-1:i)];
    if(w==root)continue;
    path[0]=w;on[w]=1;bool cut=go<1>(w);on[w]=0;if(cut)break;
   }
   size[19]=min(used,19);on[root]=0;
  }
 }
};
