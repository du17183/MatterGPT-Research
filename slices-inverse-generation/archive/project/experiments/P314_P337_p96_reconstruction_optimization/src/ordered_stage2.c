/* Scalar kernels compiled without floating-point reassociation. */
#include <math.h>
#include <stdint.h>
#include <stddef.h>

void lift_tree(int n, const int32_t *table, const double *arcs, double *xyz) {
    for (int k=0;k<3;++k) xyz[k]=0.0;
    for (int i=0;i<n-1;++i) {
        int out=table[4*i], parent=table[4*i+1], edge=table[4*i+2], sign=table[4*i+3];
        if(sign>0) for(int d=0;d<3;++d) xyz[3*out+d]=xyz[3*parent+d]+arcs[3*edge+d];
        else       for(int d=0;d<3;++d) xyz[3*out+d]=xyz[3*parent+d]-arcs[3*edge+d];
    }
}

double reduce_terms(int n, const double *base, const double *target, const double *weight,
                    const double *sigma, const uint8_t *diag,double k) {
    double sum=0.;
    for(int i=0;i<n;++i) {
        const double error=base[i]-target[i];
        const double sq=error*error;
        if(diag[i]) {
            const double ratio=sigma[i]/sqrt(base[i]>1e-10?base[i]:1e-10);
            sum+=sq+(4*k)*pow(ratio,12);
        } else {
            sum+=weight[i]*sq;
        }
    }
    return sum;
}
