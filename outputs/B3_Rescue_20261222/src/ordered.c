/* Only factor the stencil. No approximate updates. BLAS reference on this host
   uses increasing inner index and sequential fused multiply-add. */
#include <math.h>
#include <string.h>
static inline double dot(double a,double b,double c,double x,double y,double z){
 return fma(c,z,fma(b,y,fma(a,x,0.0)));
}
void run(int mode,int e,int n,int k,int m,int p,const int *ri,const double *r,
         const double *x,const double *st,double *out,double *buf){
 const int *group=ri,*ii=group+3,*jj=ii+m,*bond=jj+m,*tree=bond+m,*pair=tree+4*(n-1);
 int u=e-n+1, d=k+3*(n-1);
 const double *U=r,*c0=U+e*e,*rho=c0+3*u,*L=rho+3,*targ=L+9,*w=targ+m,*bs=w+m,*cut=bs+m,*sig=cut+p,*kc=sig+p;
 double *base=buf,*A=base+3*e,*H=A+3*e,*Z=H+3*e,*W=Z+3*n,*prefix=W+3*n,*G=prefix+3*(n-1)*e;
 // 0 dense, 1 contractual slots, 2 reuse invariant columns & fixed c0 prefix,
 // 3 use all row checkpoints. 4 deliberately unsafe delta update (negative control).
 for(int b=-1;b<d;b++){
  double M[9],s[3];
  for(int i=0;i<3;i++){
   int a=group[i];M[4*i]=a==b?st[a]:x[a];s[i]=sqrt(M[4*i]);
  }
  M[1]=M[3]=rho[0]*s[0]*s[1];M[2]=M[6]=rho[1]*s[0]*s[2];M[5]=M[7]=rho[2]*s[1]*s[2];
  if(mode>=2 && b>=0) memcpy(A,base,sizeof(double)*3*e);
  for(int j=0;j<3;j++){
   int a=b-k, row=u+a/3;
   double *v=A+j*e;
   if(mode>=2 && b>=0){
    if(a<0 || a%3!=j)continue;
    if(mode==4){
      for(int i=0;i<e;i++)v[i]=fma(U[row*e+i],st[b]-x[b],v[i]);
      continue;
    }
   }
   int start=(mode>=2 && b>=0)?(mode==2?u:row):0;
   if(start)memcpy(v,prefix+((start-u)*3+j)*e,sizeof(double)*e);
   else memset(v,0,sizeof(double)*e);
   for(int l=start;l<e;l++){
     if(b<0 && l>=u && (mode==3 || (mode==2 && l==u)))
      memcpy(prefix+((l-u)*3+j)*e,v,sizeof(double)*e);
     int t=k+3*(l-u)+j;
     double y=l<u?c0[3*l+j]:(t==b?st[t]:x[t]);
     const double *col=U+l*e;
     for(int i=0;i<e;i++)v[i]=fma(col[i],y,v[i]);
   }
  }
  if(mode>=2 && b<0)memcpy(base,A,sizeof(double)*3*e);
  for(int j=0;j<3;j++)for(int i=0;i<e;i++) H[j*e+i]=dot(A[i],A[e+i],A[2*e+i],M[j],M[3+j],M[6+j]);
  if(mode==0)for(int i=0;i<e;i++)for(int j=0;j<e;j++)
    G[i*e+j]=dot(H[i],H[e+i],H[2*e+i],A[j],A[e+j],A[2*e+j]);
  double acc=0;
  for(int l=0;l<m;l++){
   int i=ii[l],j=jj[l];
   double g=mode==0?G[i*e+j]:dot(H[i],H[e+i],H[2*e+i],A[j],A[e+j],A[2*e+j]);
   double v=pow(g-targ[l],2.);
   if(bond[l])acc+=v+4*kc[0]*pow(bs[l]/sqrt(g<1.e-10?1.e-10:g),12.);
   else acc+=w[l]*v;
  }
  if(p){
   memset(Z,0,sizeof(double)*3*n);
   for(int h=0;h<n-1;h++){
    const int *t=tree+4*h;
    for(int j=0;j<3;j++){
     double z=Z[t[1]*3+j],a=A[j*e+t[2]];
     Z[t[0]*3+j]=t[3]>0?z+a:z-a;
    }
   }
   for(int i=0;i<n;i++)for(int j=0;j<3;j++)
     W[3*i+j]=dot(Z[3*i],Z[3*i+1],Z[3*i+2],L[j],L[3+j],L[6+j]);
   for(int l=0;l<p;l++){
    const double *h=W+3*pair[l*2],*q=W+3*pair[l*2+1];
    double a=h[0]-q[0],b=h[1]-q[1],c=h[2]-q[2];
    double y=sqrt(a*a+b*b+c*c);
    if(y<1.e-8)y=1.e-8;
    if(y<cut[l])acc+=4*kc[1]*pow(sig[l]/y,12.);
   }
  }
  out[b+1]=acc;
 }
}
