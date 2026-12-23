#include "c2_wire.hpp"
#include <cuda_runtime.h>

extern "C" __global__ void c2_native_local_step(const State *s,const int *b,const int *t,Delta *out,
                                                  const Vocab* v,int rows) {
    const int i=blockIdx.x*blockDim.x+threadIdx.x;
    if (i<rows) out[i]=step(s[i],b[i],t[i],*v);
}

extern "C" __global__ void c2_packed_masks(const State *s,const int *b,Bits *out,const Vocab *v,int rows) {
    const int row=blockIdx.x*blockDim.x+threadIdx.x;
    if (row<rows) out[row]=legal(s[row],b[row],*v);
}
extern "C" __global__ void c2_legal_head(const float *h,const float *w,const int *offset,const int *ids,
                                         const int *row_by_idx,float *out,int n) {
    // One warp per (request,token). Phase-specific batching remains a prospective optimization.
    int q=(blockIdx.x*blockDim.x+threadIdx.x)/32;
    if (q>=n) return;
    const int lane=threadIdx.x%32;
    const int row=row_by_idx[q];
    if(q<offset[row]||q>=offset[row+1]) return;
    constexpr int d=96;
    const float *x=h+row*d,*a=w+ids[q]*d;
    float z=0;
    for (int i=lane;i<d;i+=32) z=fmaf(x[i],a[i],z);
    for (int i=16;i;i>>=1) z+=__shfl_down_sync(0xffffffff,z,i);
    if (!lane) out[q]=z;
}
