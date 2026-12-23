// Second, intentionally separate implementation. No transposed graph, no hash,
// no early termination at U. Fully collect the first K valid events across rounds.
// This reference is not used in the performance comparison.
#include <array>
#include <vector>
#include <algorithm>
#include <cstring>
#include <set>
using namespace std;
using Path=array<int,6>;
struct Literal{
 int n,r,cap;
 const int*t;
 vector<unsigned char> active;
 vector<Path> stream;
 Path current{};
 inline const int* at(int v){return t+(v-1)*66;}
 void dfs(int v,int depth){
  if(depth>0&&v==r){
   if(depth>=3){
    Path p={};copy_n(current.begin(),depth,p.begin());stream.push_back(p);
   }
   return;
  }
  if(depth==6||active[v])return;
  const int*b=at(v);
  if(b[65]==1)return;
  active[v]=1;
  for(int i=0;i<b[65]&&int(stream.size())<cap;i++){
   current[depth]=b[i];dfs(b[i],depth+1);
  }
  active[v]=0;
 }
 void find(int root){
  stream.clear();r=root;const int*b=at(root);
  if(n<=2||b[64]==1||b[65]<2)return;
  for(int q=0;q<b[65]&&int(stream.size())<cap;q++)if(b[q]!=1){
   current[0]=b[q];dfs(b[q],1);
   for(int j=0;j<b[65]&&int(stream.size())<cap;j++)if(j!=q){
    current[0]=b[j];dfs(b[j],1);
   }
  }
 }
 void project(int k,int u,int*o){
  std::set<Path> keys;
  int m=0;memset(o,0,sizeof(int)*11*u);
  for(auto p:stream){
   if(!k--||m==u)break;
   auto a=p;sort(a.begin(),a.end());
   if(!keys.insert(a).second)continue;
   int l=find_if(p.begin(),p.end(),[](int v){return v==0;})-p.begin();
   copy_n(p.begin(),l,o+10*m);o[10*u+m++]=l;
  }
  o[11*u-1]=min(m,u-1);
 }
};
extern "C" void oracle(const int*t,int n,int count,int*ku,int*out){
 int k=0;for(int j=0;j<count;j++)k=max(k,ku[2*j]);
 Literal d{n,0,k,t,vector<unsigned char>(n+1),{}};
 for(int r=1;r<=n;r++){
  d.find(r);int*o=out;
  for(int j=0;j<count;j++){
   int k=ku[2*j],u=ku[2*j+1];
   d.project(k,u,o+(r-1)*11*u);o+=11*u*n;
  }
 }
}

