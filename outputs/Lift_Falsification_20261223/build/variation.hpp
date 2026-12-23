
struct VSet{
 struct Entry{M key,context;};
 Entry entries[2048];unsigned char valid[2048];
 void clear(){memset(valid,0,sizeof valid);}
 M add(M k,M ctx,int epoch){
  unsigned i=(k*11400714819323198485ull)>>53;
  for(;;){
   if(valid[i]!=epoch){valid[i]=epoch;entries[i]={k,ctx};return ctx;}
   auto&cell=entries[i];
   if(cell.key==k){
    M before=cell.context;
    cell.context=before|ctx;
    return before^cell.context;
   }
   i=(i+1)%2048;
  }
 }
};
template<bool cache> struct Variation {
 const int*t;int n,p,b,root,*out;
 int name[MAXB*W],index[MAXB*W+1];
 Row rows[W];Back back[64*W];int head[W],arc;
 M keep[N],finish[N];unsigned char age[N],mark[N];
 M live;int paid[64],filled[64],path[5];
 VSet dictionary;
 unsigned char made[N];
 M conditions[cache?N:1][64];
 inline void materialize(int v){
  if constexpr(cache){
   if(made[v])return;
   Row &z=rows[v%W];
   for(int j=0;j<z.len;j++)conditions[v][j]=project(z.slots[j].sources,v/W-63);
   made[v]=1;
  }
 }
 ll visits=0,events=0,rootEvents=0,approved=0;
 const int* row(int u)const{return t+66*(u-1);}
 int degree(int u)const{int d=u?row(u)[65]:0;return d==1?0:d;}
 // Cheap blind period test. Rejecting a real opportunity only costs speed.
 bool probe(int q,int B,bool trans){
  int hit=0,tryN=0;
  for(int j=0;j<6;j++){
   int i=(j*7+q/2)%q,l=(B-1)/2;
   int a=(trans?i*B+l:l*q+i)+1;
   int y=a+(trans?1:q);
   int da=degree(a),db=degree(y);
   if(!da||!db)continue;
   tryN++;int same=0;
   for(int f=0;f<min(da,3);f++){
    int z=row(a)[f]+y-a;
    for(int g=0;g<db;g++)if(row(y)[g]==z){same++;break;}
   }
   if(same)hit++;
   if(hit>=2)return true;
   if(tryN-hit>=3)return false;
  }
  return hit>=1;
 }
 bool blind(){
  if(n>MAXB*W)return false;
  for(int tr=0;tr<2;tr++)for(int q=2;q<=W;q++){
   if(n%q||n/q>MAXB||n/q<4||!probe(q,n/q,tr))continue;
   p=q;b=n/q;
   for(int j=0;j<b;j++)for(int k=0;k<p;k++){
    int u=(tr?k*b+j:j*p+k)+1;
    index[u]=j*W+k;name[j*W+k]=u;
   }
   if(build())return true;
  }
  return false;
 }
 bool tag(const int*x,int width,int blocks){
  p=width;b=blocks;
  if(p<1||p>W||b<1||b>MAXB||n>p*b)return false;
  memset(name,0,b*W*sizeof(int));
  for(int u=1;u<=n;u++){
   int j=x[2*u-2],k=x[2*u-1];
   if(unsigned(j)>=unsigned(b)||unsigned(k)>=unsigned(p)||name[j*W+k])return false;
   name[j*W+k]=u;index[u]=j*W+k;
  }
  return build();
 }
 bool build(){
  arc=0;fill(head,head+p,-1);
  for(int a=0;a<p;a++){
   Row&z=rows[a];z.eligible=z.special=0;z.len=0;int pick=0;
   for(int j=0;j<b;j++){
    int u=name[W*j+a],d=degree(u);
    if(d>z.len){z.len=d;pick=u;}
   }
   if(!z.len)continue;
   if(z.len>63)return false;
   for(int i=0;i<z.len;i++){
    int v=index[row(pick)[i]]-index[pick];
    for(int k=0;k<i;k++)if(z.slots[k].delta==v)return false;
    z.slots[i]={v,0,0};
   }
   for(int j=0;j<b;j++){
    int u=name[W*j+a],d=degree(u);if(!d)continue;
    const int*r=row(u); M bit=1ull<<j;
    int k=0,f=-1;
    for(int l=0;l<d;l++){
     int diff=index[r[l]]-index[u];
     while(k<z.len&&z.slots[k].delta!=diff)k++;
     if(k==z.len)return false;
     auto&e=z.slots[k++];
     e.sources|=bit;
     if(f<0&&r[l]!=1){f=l;if(l){e.priority|=bit;z.special|=bit;}}
    }
    if(f>=0&&r[64]!=1)z.eligible|=bit;
   }
   for(int i=0;i<z.len;i++){
    auto&e=z.slots[i];int v=(C+a+e.delta)%W;
    back[arc]={head[v],e.delta,e.sources,1ull<<i};head[v]=arc++;
   }
  }
  return true;
 }
 void touch(int s){if(age[s]!=root+1){age[s]=root+1;keep[s]=finish[s]=0;}}
 void reverse(){
  for(int i=head[root];i>=0;i=back[i].prev){
   auto&e=back[i];int v=C+root-e.delta;
   touch(v);keep[v]|=e.flag;
   finish[v]|=project(e.sources,v/W-63);
   for(int j=head[v%W];j>=0;j=back[j].prev){
    auto&f=back[j];int x=v-f.delta;
    if(unsigned(x)<N){touch(x);keep[x]|=f.flag;}
   }
  }
 }
 template<int l,bool share> inline M first(M m){
  int a[5];
  for(int i=0;i<l-1;i++){
   int w=path[i]+1,j=i;while(j&&a[j-1]>w){a[j]=a[j-1];--j;}a[j]=w;
  }
  M key=0;for(int i=0;i<l-1;i++)key=(key<<11)|a[i];
  return dictionary.add(key,m,root+1);
 }
 template<int l,bool share> inline void emit(M m){
  if(!m)return;
#ifdef COUNT
  ++events;rootEvents+=__builtin_popcountll(m);
#endif
  M fresh=first<l,share>(m);
  while(m){
   int j=__builtin_ctzll(m);m&=m-1;M bit=1ull<<j;
   if(++paid[j]==500)live&=~bit;
   if(fresh&bit){
    int v=name[W*j+root],*o=out+(v-1)*220,pos=filled[j]++;
    for(int i=0;i<l-1;i++)o[10*pos+i]=name[path[i]+W*j-C];
    o[10*pos+l-1]=v;o[200+pos]=l;
    if(pos==19)live&=~bit;
#ifdef COUNT
    ++approved;
#endif
   }
  }
 }
 template<int h,bool share> inline void take(int v,const Slot&e,M m){
#ifdef COUNT
  visits++;
#endif
  if constexpr(cache) m&=conditions[v][&e-rows[v%W].slots]&live;
  else m&=project(e.sources,v/W-63)&live;
  if(!m)return;
  int w=v+e.delta;
  if(w==C+root){
   if constexpr(h>=2)emit<h+1,share>(m);
  }else if(!mark[w]){
   path[h]=w;
   if constexpr(h==4){
    if(age[w]==root+1)emit<6,share>(m&finish[w]);
   }else{
    mark[w]=1;search<h+1,share>(w,m);mark[w]=0;
   }
  }
 }
 template<int h,bool share> inline void search(int v,M m){
  Row &z=rows[v%W];
  if constexpr(h==4){
   if(age[v]!=root+1)return;
   materialize(v);
   for(M list=keep[v];list;list&=list-1)take<h,share>(v,z.slots[__builtin_ctzll(list)],m);
  }else{
   materialize(v);for(int i=0;i<z.len&&(m&live);i++)take<h,share>(v,z.slots[i],m);
  }
 }
 template<bool share> void sweep(int*dst){
  out=dst;memset(dst,0,n*880);
  memset(age,0,sizeof(age));memset(mark,0,sizeof(mark));
  dictionary.clear(); if constexpr(cache)memset(made,0,sizeof(made));
  for(root=0;root<p;root++){
   Row &z=rows[root];live=z.eligible;
   if(!live)continue;
   memset(paid,0,b*4);memset(filled,0,b*4);reverse();
   if(z.special){materialize(C+root);
    for(int i=0;i<z.len;i++)if(z.slots[i].priority)take<0,share>(C+root,z.slots[i],z.slots[i].priority);
    for(int i=0;i<z.len&&live;i++)take<0,share>(C+root,z.slots[i],~z.slots[i].priority);
   }else search<0,share>(C+root,live);
   for(int j=0;j<b;j++){int r=name[j*W+root];if(r)dst[r*220-1]=min(19,filled[j]);}
  }
 }
};
