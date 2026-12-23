#include <stddef.h>
#include <stdint.h>
#include <string.h>
void p442_rows(double *out,const double *x,const double *s,const int64_t *ids,size_t n,size_t m) {
    for (size_t k=0;k<m;k++) {
        double *row=out+k*n;
        memcpy(row,x,n*sizeof(double));
        row[ids[k]]=s[ids[k]];
    }
}
void p442_scatter(double *out,const double *v,const int64_t *ids,size_t m) {
    for (size_t k=0;k<m;k++) out[ids[k]]=v[k];
}
void p442_grad(double *g,const double *f,double f0,const double *dx,size_t n) {
    for (size_t i=0;i<n;i++) g[i]=(f[i]-f0)/dx[i];
}
