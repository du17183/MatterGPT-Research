// Conservative rejection only. No floating point "fast math" flags.
#include <algorithm>
#include <cmath>
#include <array>
#include <vector>
using std::abs;
constexpr double guard=2e-7;
struct Vec { double x[3],r; int h,k,l; };
inline double dot(const double*x,const double*y){return x[0]*y[0]+x[1]*y[1]+x[2]*y[2];}
inline double dual(const double*b,const double*c,double vol){
 double u=b[1]*c[2]-b[2]*c[1],v=b[2]*c[0]-b[0]*c[2],w=b[0]*c[1]-b[1]*c[0];
 return std::sqrt(u*u+v*v+w*w)/vol;
}
// source metadata: 9 matrix entries, 3 reciprocal lengths (no 2pi), volume, 3 target lengths, 3 angle degrees, fractional envelope, angular envelope
extern "C" int info(const double*A,double*out){
 double v=0;
 for(int j=0;j<3;j++)v+=A[j]*(A[3+(j+1)%3]*A[6+(j+2)%3]-A[3+(j+2)%3]*A[6+(j+1)%3]);
 v=abs(v);if(!(v>1e-4&&v<1e8))return 0;
 out[12]=v;
 for(int j=0;j<3;j++){
  out[9+j]=dual(A+(j+1)%3*3,A+(j+2)%3*3,v);
  out[13+j]=std::sqrt(dot(A+3*j,A+3*j));
  if(!(out[9+j]<10 && out[13+j]<1000))return 0;
 }
 for(int j=0;j<3;j++){
  int a=(j+1)%3,b=(j+2)%3;double c=dot(A+3*a,A+3*b)/(out[13+a]*out[13+b]);
  if(!(abs(c)<0.99999))return 0;
  out[16+j]=std::acos(c)*(180.0/M_PI);
 }
 return 1;
}
// 1 = compatible or unresolved, 0 = proved absent, 2 = outside supported search budget.
extern "C" int lattice(const double*A,const double*B){
 double scale=std::cbrt(A[12]/B[12]), mult=1.2*(1+B[19])+guard,r=0;
 double lo[3],hi[3],cl[3],ch[3];int m[3];
 for(int j=0;j<3;j++){
  double len=B[13+j]*scale;lo[j]=len/mult-guard;hi[j]=len*mult+guard;r=std::max(r,hi[j]);
  double ang=B[16+j],tol=5+B[20]+guard;
  cl[j]=std::cos(std::min(180.,ang+tol)*M_PI/180.)-guard;
  ch[j]=std::cos(std::max(0.,ang-tol)*M_PI/180.)+guard;
 }
 int budget=1;
 for(int j=0;j<3;j++){
  double bd=r*A[9+j]+guard;
  if(!(bd>=0&&bd<32))return 2;
  m[j]=int(std::floor(bd));budget*=2*m[j]+1;
 }
 if(budget>12000)return 2;
 Vec V[3][128];int n[3]={0,0,0};
 for(int h=-m[0];h<=m[0];h++)for(int k=-m[1];k<=m[1];k++)for(int l=-m[2];l<=m[2];l++){
  if(!(h||k||l))continue;
  Vec v;v.h=h;v.k=k;v.l=l;
  for(int j=0;j<3;j++)v.x[j]=h*A[j]+k*A[j+3]+l*A[j+6];
  v.r=std::sqrt(dot(v.x,v.x));
  for(int j=0;j<3;j++)if(v.r>=lo[j] && v.r<=hi[j]){
   if(n[j]>=128)return 2;V[j][n[j]++]=v;
  }
 }
 if(!n[0]||!n[1]||!n[2])return 0;
 auto pass=[&](const Vec &a,const Vec &b,int j){
  double u=dot(a.x,b.x);return u>=cl[j]*a.r*b.r&&u<=ch[j]*a.r*b.r;};
 for(int i=0;i<n[0];i++){
  auto &x=V[0][i];
  for(int j=0;j<n[1];j++){
   auto &y=V[1][j];if(!pass(x,y,2))continue;
   int c0=x.k*y.l-x.l*y.k, c1=x.l*y.h-x.h*y.l, c2=x.h*y.k-x.k*y.h;
   for(int k=0;k<n[2];k++){
    auto &z=V[2][k];
    if(abs(z.h*c0+z.k*c1+z.l*c2)!=1)continue;
    if(pass(x,z,1)&&pass(y,z,0))return 1;
   }
  }
 }
 return 0;
}
// Test necessary displacement for any proper HNF with index dividing g. Basis-free upper radius 3 * 0.25.
extern "C" int order_possible(const double*A,const double*fc,int n,int g){
 for(int i=0;i<n;i++){
  bool grid=true,noninteger=false;
  for(int j=0;j<3;j++){
   double t=(fc[3*i+j]-fc[j])*g;
   double delta=(.75+guard)*A[j+9]*g+guard;
   int lo=(int)std::ceil(t-delta),hi=(int)std::floor(t+delta);
   if(lo>hi){grid=false;break;}
   noninteger|=lo<hi || lo%g!=0;
  }
  if(grid&&noninteger)return 1;
 }
 return 0;
}
// Strong control: explicit HNF rows on the recovered Niggli basis. All rows must occur.
extern "C" int hnf_possible(const double*A,const double*fc,int n,int g){
 auto exists=[&](double x,double y,double z){
  double a[3]={x,y,z};
  for(int i=0;i<n;i++){
   bool ok=true;
   for(int j=0;j<3;j++){
    double dx=a[j]-fc[3*i+j]+fc[j];dx-=std::nearbyint(dx);
    if(abs(dx)>.25/A[13+j]+guard){ok=false;break;}
   }
   if(ok)return true;
  }return false;
 };
 for(int size=2;size<=g;size++)if(g%size==0)
 for(int a=1;a<=size;a++)if(size%a==0)
 for(int e=1;e<=size/a;e++)if(size%(a*e)==0){
  int k=size/(a*e);if(!exists(0.,0.,1./k))continue;
  for(int f=0;f<e;f++){
   if(!exists(0.,1./e,-double(f)/(e*k)))continue;
   for(int b=0;b<a;b++)for(int c=0;c<a;c++)
    if(exists(1./a,-double(b)/(a*e),double(b*f-c*e)/size))return 1;
  }
 }
 return 0;
}
