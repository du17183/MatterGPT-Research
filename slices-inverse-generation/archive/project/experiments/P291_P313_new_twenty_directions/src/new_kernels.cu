#include <cuda_runtime.h>
#include <math_constants.h>
#include <cmath>
#include <cstdint>

constexpr int width=256;
constexpr int vocab=183;
__device__ bool before(float a,int ia,float b,int ib) {
    return a>b || (a==b && ia<ib);
}
__device__ uint32_t word(uint32_t key,uint32_t hi,uint32_t step) {
    uint4 z=make_uint4(step,0,0,0);
    for(int round=0;round<10;++round) {
        const uint32_t a=0xD2511F53U,b=0xCD9E8D57U;
        const uint32_t aa=z.x*a,bb=z.z*b;
        z=make_uint4(__umulhi(b,z.z)^z.y^key,bb,__umulhi(a,z.x)^z.w^hi,aa);
        key+=0x9E3779B9U;
        hi+=0xBB67AE85U;
    }
    return z.x;
}
extern "C" __global__ void philox_words(const uint64_t *keys,const uint32_t *steps,uint32_t *out,int n) {
    const int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<n) out[i]=word(uint32_t(keys[i]),uint32_t(keys[i]>>32),steps[i]);
}

// Distribution is normalized over the surviving legal vocabulary in sorted order.
// Lexicographic tie: increasing original ID. Uniform is supplied per request.
extern "C" __global__ void fused_sampling(const float *logits,const uint8_t *mask,const double *uniform,
        float *dist,int *selected,int rows,int top_k,float top_p,float temp) {
    const int row=blockIdx.x,i=threadIdx.x;
    if(row>=rows || blockDim.x!=width) return;
    __shared__ float s[width];
    __shared__ int ids[width];
    s[i]=(i<vocab && mask[row*vocab+i])?logits[row*vocab+i]/temp:-CUDART_INF_F;
    ids[i]=i;
    __syncthreads();
    for(int size=2;size<=width;size*=2) {
        for(int half=size/2;half>0;half/=2) {
            const int j=i^half;
            if(j>i) {
                const bool ascending=!(i&size);
                const bool swap=ascending?before(s[j],ids[j],s[i],ids[i]):before(s[i],ids[i],s[j],ids[j]);
                if(swap) {
                    const float tmp=s[i];s[i]=s[j];s[j]=tmp;
                    const int id=ids[i];ids[i]=ids[j];ids[j]=id;
                }
            }
            __syncthreads();
        }
    }
    if(i<vocab) dist[row*vocab+i]=0;
    __syncthreads();
    if(i==0) {
        selected[row]=-1;
        if(!isfinite(s[0]))return;
        double tot=0;
        const int k=min(top_k,vocab);
        for(int j=0;j<k && isfinite(s[j]);++j)tot+=exp(double(s[j])-double(s[0]));
        double active=0;
        int n=0;
        while(n<k && isfinite(s[n]) && (n==0 || active/tot<=top_p)) {
            active+=exp(double(s[n])-double(s[0]));
            ++n;
        }
        double cum=0;
        for(int j=0;j<n;++j) {
            const double prob=exp(double(s[j])-double(s[0]))/active;
            dist[row*vocab+ids[j]]=prob;
            cum+=prob;
            if(selected[row]<0 && (cum>=uniform[row]||j==n-1)) selected[row]=ids[j];
        }
    }
}

// CPU generated plan has fixed address during graph replay; capacity bound is explicit.
extern "C" __global__ void plan_active(const int *plan,const int *src,int *out,int capacity) {
    const int i=threadIdx.x+blockIdx.x*blockDim.x;
    if(i<capacity && i<plan[0] && plan[0]>=0 && plan[0]<=capacity) out[i]=src[i]+plan[1];
}

// Enumerate only the independently certified lattice bound supplied by the host.
extern "C" __global__ void periodic_norm(const double *df,const double *cells,const int *bounds,
        double *out,int n) {
    int i=threadIdx.x+blockIdx.x*blockDim.x;
    if(i>=n)return;
    const double *L=cells+9*i;
    const double *f=df+3*i;
    int B=bounds[i];
    double least=CUDART_INF;
    for(int a=-B;a<=B;++a) for(int b=-B;b<=B;++b) for(int c=-B;c<=B;++c) {
        double x=f[0]+a,y=f[1]+b,z=f[2]+c;
        const double u=x*L[0]+y*L[3]+z*L[6],v=x*L[1]+y*L[4]+z*L[7],w=x*L[2]+y*L[5]+z*L[8];
        least=fmin(least,u*u+v*v+w*w);
    }
    out[i]=sqrt(least);
}
