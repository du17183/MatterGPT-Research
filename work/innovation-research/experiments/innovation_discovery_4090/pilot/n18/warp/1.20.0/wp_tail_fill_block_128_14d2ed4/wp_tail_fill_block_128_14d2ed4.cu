#define WP_NO_BFLOAT16

#define WP_TILE_BLOCK_DIM 128
#define WP_NO_CRT
#include "builtin.h"
#include "deterministic.h"

// Map wp.breakpoint() to a device brkpt at the call site so cuda-gdb attributes the stop to the generated .cu line
#if defined(__CUDACC__) && !defined(_MSC_VER)
#define __debugbreak() __brkpt()
#endif

#define builtin_tid1d() wp::tid(_idx, dim)
#define builtin_tid2d(x, y) wp::tid(x, y, _idx, dim)
#define builtin_tid3d(x, y, z) wp::tid(x, y, z, _idx, dim)
#define builtin_tid4d(x, y, z, w) wp::tid(x, y, z, w, _idx, dim)

#define builtin_block_dim() wp::block_dim()

// CUDA Thread Block Cluster shape declaration. Expands to __cluster_dims__
// only on devices that support clusters (compute capability 9.0+); otherwise
// expands to nothing so the same source compiles cleanly for any target arch.
#if defined(__CUDA_ARCH__) && (__CUDA_ARCH__ >= 900)
#define WP_CLUSTER_DIMS(x, y, z) __cluster_dims__(x, y, z)
#else
#define WP_CLUSTER_DIMS(x, y, z)
#endif

// Maximum registers per thread. __maxnreg__ was added in CUDA Toolkit 12.4;
// older toolkits ignore the opt-in so the same source remains compilable.
#if defined(__CUDACC_VER_MAJOR__) && (__CUDACC_VER_MAJOR__ > 12 || (__CUDACC_VER_MAJOR__ == 12 && __CUDACC_VER_MINOR__ >= 4))
#define WP_MAXNREG(n) __maxnreg__(n)
#else
#define WP_MAXNREG(n)
#endif

// Allow PTXAS to spill registers into shared memory. CUDA Toolkit 13.0
// introduced the pragma, which is unavailable in device-debug compilation.
#if defined(__CUDACC_VER_MAJOR__) && (__CUDACC_VER_MAJOR__ >= 13) && !defined(_DEBUG)
#define WP_ENABLE_SMEM_SPILLING() asm volatile(".pragma \"enable_smem_spilling\";");
#else
#define WP_ENABLE_SMEM_SPILLING()
#endif


// avoid namespacing of float type for casting to float type, this is to avoid wp::float(x), which is not valid in C++
#define float(x) cast_float(x)
#define adj_float(x, adj_x, adj_ret) adj_cast_float(x, adj_x, adj_ret)

#define int(x) cast_int(x)
#define adj_int(x, adj_x, adj_ret) adj_cast_int(x, adj_x, adj_ret)



extern "C" __global__ void _fill_neighbor_matrix_tail__block_128_aea411c4_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::int32> var_num_neighbors,
    wp::int32 var_natom,
    wp::int32 var_max_neighbors,
    wp::int32 var_fill_value,
    wp::array_t<wp::int32> var_neighbor_matrix)
{
    

    for (size_t _idx = static_cast<size_t>(blockDim.x) * static_cast<size_t>(blockIdx.x) + static_cast<size_t>(threadIdx.x);
         _idx < dim.size;
         _idx += static_cast<size_t>(blockDim.x) * static_cast<size_t>(gridDim.x))
    {
            // reset shared memory allocator
        

        //---------
        // primal vars
        wp::int32 var_0;
        bool var_1;
        wp::int32* var_2;
        wp::int32 var_3;
        const wp::int32 var_4 = 1;
        wp::int32 var_5;
        bool var_6;
        const wp::int32 var_7 = 128;
        wp::tile_register_t<wp::int32,wp::tile_layout_register_t<wp::tile_shape_t<128>>> var_8 = wp::tile_register_t<wp::int32,wp::tile_layout_register_t<wp::tile_shape_t<128>>>{};
        const wp::int32 var_9 = 0;
        const wp::int32 var_10 = 1;
        wp::int32 var_11;
        wp::int32 var_12;
        bool var_13;
        wp::int32 var_14;
        //---------
        // forward
        // def _kernel(                                                                           <L 1659>
        // row = wp.tid()                                                                         <L 1696>
        var_0 = builtin_tid1d();
        // if row >= natom:                                                                       <L 1697>
        var_1 = (var_0 >= var_natom);
        if (var_1) {
            // return                                                                             <L 1698>
            continue;
        }
        // nn = num_neighbors[row]                                                                <L 1699>
        var_2 = wp::address(var_num_neighbors, var_0);
        var_5 = wp::load(var_2, var_num_neighbors, var_4);
        var_3 = wp::copy(var_5);
        // if nn >= max_neighbors:                                                                <L 1700>
        var_6 = (var_3 >= var_max_neighbors);
        if (var_6) {
            // return                                                                             <L 1701>
            continue;
        }
        // lane_tile = wp.tile_arange(block_dim_const, dtype=wp.int32)                            <L 1702>
        var_8 = wp::tile_arange<wp::int32, 128>(var_9, var_7, var_10);
        // lane = wp.untile(lane_tile)                                                            <L 1703>
        var_11 = wp::untile(var_8);
        // k = nn + lane                                                                          <L 1704>
        var_12 = wp::add(var_3, var_11);
        // while k < max_neighbors:                                                               <L 1705>
        start_while_2:;
        var_13 = (var_12 < var_max_neighbors);
        if ((var_13) == false) goto end_while_2;
            // neighbor_matrix[row, k] = fill_value                                               <L 1706>
            wp::array_store(var_neighbor_matrix, var_0, var_12, var_fill_value);
            // k += block_dim_const                                                               <L 1707>
            var_14 = wp::add(var_12, var_7);
            wp::assign(var_12, var_14);
        goto start_while_2;
        end_while_2:;
    }
}

