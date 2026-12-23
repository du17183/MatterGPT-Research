#include <cuda_runtime.h>
#include <math_constants.h>
#include <cstdint>
extern "C" __global__ void cdf_legal(const float *z,const uint8_t *mask,const double *u,
                                     float *p,int *sample,int rows) {
    constexpr int v=183,N=256;
    const int row=blockIdx.x,i=threadIdx.x;
    if(row>=rows||blockDim.x!=N)return;
    __shared__ float s[N],mx[N];
    __shared__ double cdf[N];
    const bool legal=i<v && mask[row*v+i];
    const float q=legal?z[row*v+i]:-CUDART_INF_F;
    s[i]=q;mx[i]=q;
    __syncthreads();
    for(int k=N/2;k>0;k/=2){
        if(i<k)mx[i]=fmaxf(mx[i],mx[i+k]);
        __syncthreads();
    }
    if(!isfinite(mx[0])){
        if(i==0)sample[row]=-1;
        if(i<v)p[row*v+i]=0;
        return;
    }
    const double x=legal?exp(double(s[i])-double(mx[0])):0;
    cdf[i]=x;
    __syncthreads();
    for(int k=1;k<N;k*=2){
        const double add=i>=k?cdf[i-k]:0;
        __syncthreads();
        cdf[i]+=add;
        __syncthreads();
    }
    const double sum=cdf[N-1], threshold=sum*u[row];
    if(i<v) p[row*v+i]=x/sum;
    if(i<v && x>0 && cdf[i]>=threshold && (i==0||cdf[i-1]<threshold))sample[row]=i;
}
