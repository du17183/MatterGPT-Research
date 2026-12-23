#include <math.h>
void mul(int m,int k,int n,double*a,double*b,double*c){
for(int i=0;i<m;i++)for(int j=0;j<n;j++){
double s=0;for(int l=0;l<k;l++)s=fma(a[i*k+l],b[l*n+j],s);
c[i*n+j]=s;}}
