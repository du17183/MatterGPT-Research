#define WP_NO_BFLOAT16

#define WP_TILE_BLOCK_DIM 256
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


// /PROJECT_ROOT/work/innovation-torchsim-venv/lib/python3.12/site-packages/nvalchemiops/math/math.py:40
static CUDA_CALLABLE void wpdivmod_0(
    wp::int32 var_a,
    wp::int32 var_b,
    wp::int32 & ret_0,
    wp::int32 & ret_1)
{
    //---------
    // primal vars
    wp::int32 var_0;
    wp::int32 var_1;
    wp::int32 var_2;
    const wp::int32 var_3 = 0;
    bool var_4;
    const wp::int32 var_5 = 1;
    wp::int32 var_6;
    wp::int32 var_7;
    wp::int32 var_8;
    wp::int32 var_9;
    //---------
    // forward
    // def wpdivmod(a: int, b: int):  # type: ignore                                          <L 41>
    // div = int(a / b)                                                                       <L 65>
    var_0 = wp::div(var_a, var_b);
    var_1 = wp::int(var_0);
    // mod = a % b                                                                            <L 66>
    var_2 = wp::mod(var_a, var_b);
    // if mod < 0:                                                                            <L 67>
    var_4 = (var_2 < var_3);
    if (var_4) {
        // div -= 1                                                                           <L 68>
        var_6 = wp::sub(var_1, var_5);
        // mod = b + mod                                                                      <L 69>
        var_7 = wp::add(var_b, var_2);
    }
    var_8 = wp::where(var_4, var_6, var_1);
    var_9 = wp::where(var_4, var_7, var_2);
    // return div, mod                                                                        <L 70>
    ret_0 = var_8;
    ret_1 = var_9;
    return;
}


// /PROJECT_ROOT/work/innovation-torchsim-venv/lib/python3.12/site-packages/nvalchemiops/math/math.py:40
static CUDA_CALLABLE void adj_wpdivmod_0(
    wp::int32 var_a,
    wp::int32 var_b,
    wp::int32 & ret_0,
    wp::int32 & ret_1,
    wp::int32 & adj_a,
    wp::int32 & adj_b,
    wp::int32 & adj_ret_0,
    wp::int32 & adj_ret_1)
{
	// reverse mode disabled (no backward-enabled kernel depends on this function)
}



extern "C" __global__ void _batch_cell_list_construct_bin_size__mincells4__f64_16c6d19f_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::mat_t<3, 3, wp::float64>> var_cell,
    wp::array_t<bool> var_pbc_single,
    wp::array_t<bool> var_pbc_batch,
    wp::array_t<wp::int32> var_cells_per_dimension_single,
    wp::array_t<wp::vec_t<3, wp::int32>> var_cells_per_dimension_batch,
    wp::float64 var_target_cell_size,
    wp::int32 var_max_total_cells)
{
    

    for (size_t _idx = static_cast<size_t>(blockDim.x) * static_cast<size_t>(blockIdx.x) + static_cast<size_t>(threadIdx.x);
         _idx < dim.size;
         _idx += static_cast<size_t>(blockDim.x) * static_cast<size_t>(gridDim.x))
    {
            // reset shared memory allocator
        

        //---------
        // primal vars
        const wp::int32 var_0 = 0;
        wp::int32 var_1;
        const wp::int32 var_2 = 1;
        wp::int32 var_3;
        const bool var_4 = true;
        wp::int32 var_5;
        wp::shape_t* var_6;
        const wp::int32 var_7 = 0;
        wp::int32 var_8;
        wp::shape_t var_9;
        wp::mat_t<3, 3, wp::float64>* var_10;
        wp::mat_t<3, 3, wp::float64> var_11;
        const wp::int32 var_12 = 1;
        wp::mat_t<3, 3, wp::float64> var_13;
        wp::mat_t<3, 3, wp::float64> var_14;
        const wp::int32 var_15 = 0;
        const wp::int32 var_16 = 0;
        const wp::int32 var_17 = 0;
        wp::vec_t<3, wp::int32> var_18;
        const bool var_19 = false;
        bool var_20;
        const bool var_21 = false;
        bool var_22;
        const bool var_23 = false;
        bool var_24;
        const wp::int32 var_25 = 0;
        bool* var_26;
        bool var_27;
        const wp::int32 var_28 = 2;
        bool var_29;
        const wp::int32 var_30 = 1;
        bool* var_31;
        bool var_32;
        const wp::int32 var_33 = 2;
        bool var_34;
        const wp::int32 var_35 = 2;
        bool* var_36;
        bool var_37;
        const wp::int32 var_38 = 2;
        bool var_39;
        const wp::int32 var_40 = 0;
        wp::float64 var_41;
        wp::vec_t<3, wp::float64> var_42;
        wp::float64 var_43;
        wp::float64 var_44;
        wp::float64 var_45;
        wp::float64 var_46;
        wp::float64 var_47;
        wp::int32 var_48;
        const wp::int32 var_49 = 1;
        wp::int32 var_50;
        const wp::int32 var_51 = 1;
        wp::float64 var_52;
        wp::vec_t<3, wp::float64> var_53;
        wp::float64 var_54;
        wp::float64 var_55;
        wp::float64 var_56;
        wp::float64 var_57;
        wp::float64 var_58;
        wp::int32 var_59;
        const wp::int32 var_60 = 1;
        wp::int32 var_61;
        const wp::int32 var_62 = 2;
        wp::float64 var_63;
        wp::vec_t<3, wp::float64> var_64;
        wp::float64 var_65;
        wp::float64 var_66;
        wp::float64 var_67;
        wp::float64 var_68;
        wp::float64 var_69;
        wp::int32 var_70;
        const wp::int32 var_71 = 1;
        wp::int32 var_72;
        const wp::int32 var_73 = 0;
        bool var_74;
        const wp::int32 var_75 = 0;
        bool var_76;
        bool var_77;
        const wp::int32 var_78 = 1;
        bool var_79;
        bool var_80;
        bool var_81;
        bool var_82;
        bool var_83;
        const wp::int32 var_84 = 4;
        const wp::int32 var_85 = 1;
        bool var_86;
        bool var_87;
        wp::int32 var_88;
        const wp::int32 var_89 = 1;
        bool var_90;
        wp::int32 var_91;
        bool var_92;
        wp::int32 var_93;
        const wp::int32 var_94 = 2;
        wp::int32 var_95;
        const wp::int32 var_96 = 1;
        bool var_97;
        const wp::int32 var_98 = 0;
        bool var_99;
        bool var_100;
        const wp::int32 var_101 = 1;
        bool var_102;
        bool var_103;
        bool var_104;
        bool var_105;
        bool var_106;
        const wp::int32 var_107 = 1;
        bool var_108;
        bool var_109;
        wp::int32 var_110;
        const wp::int32 var_111 = 1;
        bool var_112;
        wp::int32 var_113;
        bool var_114;
        wp::int32 var_115;
        const wp::int32 var_116 = 2;
        wp::int32 var_117;
        const wp::int32 var_118 = 2;
        bool var_119;
        const wp::int32 var_120 = 0;
        bool var_121;
        bool var_122;
        const wp::int32 var_123 = 1;
        bool var_124;
        bool var_125;
        bool var_126;
        bool var_127;
        bool var_128;
        const wp::int32 var_129 = 1;
        bool var_130;
        bool var_131;
        wp::int32 var_132;
        const wp::int32 var_133 = 1;
        bool var_134;
        wp::int32 var_135;
        bool var_136;
        wp::int32 var_137;
        const wp::int32 var_138 = 2;
        wp::int32 var_139;
        wp::int64 var_140;
        wp::int64 var_141;
        const wp::int32 var_142 = 0;
        wp::int32 var_143;
        wp::int64 var_144;
        const wp::int32 var_145 = 1;
        wp::int32 var_146;
        wp::int64 var_147;
        wp::int64 var_148;
        const wp::int32 var_149 = 2;
        wp::int32 var_150;
        wp::int64 var_151;
        wp::int64 var_152;
        wp::int32 var_153;
        wp::int64 var_154;
        bool var_155;
        const wp::int32 var_156 = 0;
        wp::int32 var_157;
        const wp::int32 var_158 = 2;
        wp::int32 var_159;
        const wp::int32 var_160 = 1;
        wp::int32 var_161;
        const wp::int32 var_162 = 1;
        wp::int32 var_163;
        const wp::int32 var_164 = 2;
        wp::int32 var_165;
        const wp::int32 var_166 = 1;
        wp::int32 var_167;
        const wp::int32 var_168 = 2;
        wp::int32 var_169;
        const wp::int32 var_170 = 2;
        wp::int32 var_171;
        const wp::int32 var_172 = 1;
        wp::int32 var_173;
        const wp::int32 var_174 = 0;
        wp::int32 var_175;
        wp::int64 var_176;
        const wp::int32 var_177 = 1;
        wp::int32 var_178;
        wp::int64 var_179;
        wp::int64 var_180;
        const wp::int32 var_181 = 2;
        wp::int32 var_182;
        wp::int64 var_183;
        wp::int64 var_184;
        //---------
        // forward
        // def _kernel(                                                                           <L 294>
        // system_idx = wp.int32(0)                                                               <L 338>
        var_1 = wp::int32(var_0);
        // num_systems = wp.int32(1)                                                              <L 339>
        var_3 = wp::int32(var_2);
        // if BATCHED:                                                                            <L 340>
        // system_idx = wp.tid()                                                                  <L 341>
        var_5 = builtin_tid1d();
        // num_systems = cell.shape[0]                                                            <L 342>
        var_6 = &(var_cell.shape);
        var_9 = wp::load(var_6);
        var_8 = wp::extract(var_9, var_7);
        // inverse_cell_transpose = wp.transpose(wp.inverse(cell[system_idx]))                    <L 344>
        var_10 = wp::address(var_cell, var_5);
        var_13 = wp::load(var_10, var_cell, var_12);
        var_11 = wp::inverse(var_13);
        var_14 = wp::transpose(var_11);
        // cells_per_dimension = wp.vec3i(0, 0, 0)                                                <L 345>
        var_18 = wp::vec_t<3, wp::int32>(var_15, var_16, var_17);
        // pbc_x = wp.bool(False)                                                                 <L 346>
        var_20 = bool(var_19);
        // pbc_y = wp.bool(False)                                                                 <L 347>
        var_22 = bool(var_21);
        // pbc_z = wp.bool(False)                                                                 <L 348>
        var_24 = bool(var_23);
        // if BATCHED:                                                                            <L 349>
        // pbc_x = pbc_batch[system_idx, 0]                                                       <L 350>
        var_26 = wp::address(var_pbc_batch, var_5, var_25);
        var_29 = wp::load(var_26, var_pbc_batch, var_28);
        var_27 = wp::copy(var_29);
        // pbc_y = pbc_batch[system_idx, 1]                                                       <L 351>
        var_31 = wp::address(var_pbc_batch, var_5, var_30);
        var_34 = wp::load(var_31, var_pbc_batch, var_33);
        var_32 = wp::copy(var_34);
        // pbc_z = pbc_batch[system_idx, 2]                                                       <L 352>
        var_36 = wp::address(var_pbc_batch, var_5, var_35);
        var_39 = wp::load(var_36, var_pbc_batch, var_38);
        var_37 = wp::copy(var_39);
        // for dim in range(3):                                                                   <L 358>
        // face_distance = type(target_cell_size)(1.0) / wp.length(                               <L 359>
        var_41 = 1.0;
        // inverse_cell_transpose[dim]                                                            <L 360>
        var_42 = wp::extract(var_14, var_40);
        var_43 = wp::length(var_42);
        var_44 = wp::div(var_41, var_43);
        // ratio = wp.min(                                                                        <L 364>
        // face_distance / target_cell_size,                                                      <L 365>
        var_45 = wp::div(var_44, var_target_cell_size);
        // type(target_cell_size)(max_total_cells),                                               <L 366>
        var_46 = wp::float64(var_max_total_cells);
        var_47 = wp::min(var_45, var_46);
        // cells_per_dimension[dim] = max(wp.int32(ratio), 1)                                     <L 368>
        var_48 = wp::int32(var_47);
        var_50 = wp::max(var_48, var_49);
        wp::assign_inplace(var_18, var_40, var_50);
        // face_distance = type(target_cell_size)(1.0) / wp.length(                               <L 359>
        var_52 = 1.0;
        // inverse_cell_transpose[dim]                                                            <L 360>
        var_53 = wp::extract(var_14, var_51);
        var_54 = wp::length(var_53);
        var_55 = wp::div(var_52, var_54);
        // ratio = wp.min(                                                                        <L 364>
        // face_distance / target_cell_size,                                                      <L 365>
        var_56 = wp::div(var_55, var_target_cell_size);
        // type(target_cell_size)(max_total_cells),                                               <L 366>
        var_57 = wp::float64(var_max_total_cells);
        var_58 = wp::min(var_56, var_57);
        // cells_per_dimension[dim] = max(wp.int32(ratio), 1)                                     <L 368>
        var_59 = wp::int32(var_58);
        var_61 = wp::max(var_59, var_60);
        wp::assign_inplace(var_18, var_51, var_61);
        // face_distance = type(target_cell_size)(1.0) / wp.length(                               <L 359>
        var_63 = 1.0;
        // inverse_cell_transpose[dim]                                                            <L 360>
        var_64 = wp::extract(var_14, var_62);
        var_65 = wp::length(var_64);
        var_66 = wp::div(var_63, var_65);
        // ratio = wp.min(                                                                        <L 364>
        // face_distance / target_cell_size,                                                      <L 365>
        var_67 = wp::div(var_66, var_target_cell_size);
        // type(target_cell_size)(max_total_cells),                                               <L 366>
        var_68 = wp::float64(var_max_total_cells);
        var_69 = wp::min(var_67, var_68);
        // cells_per_dimension[dim] = max(wp.int32(ratio), 1)                                     <L 368>
        var_70 = wp::int32(var_69);
        var_72 = wp::max(var_70, var_71);
        wp::assign_inplace(var_18, var_62, var_72);
        // for dim in range(3):                                                                   <L 370>
        // pbc_dim = pbc_z                                                                        <L 371>
        var_74 = wp::copy(var_37);
        // if dim == 0:                                                                           <L 372>
        var_76 = (var_73 == var_75);
        if (var_76) {
            // pbc_dim = pbc_x                                                                    <L 373>
            var_77 = wp::copy(var_27);
        }
        else {
            // elif dim == 1:                                                                     <L 374>
            var_79 = (var_73 == var_78);
            if (var_79) {
                // pbc_dim = pbc_y                                                                <L 375>
                var_80 = wp::copy(var_32);
            }
            var_81 = wp::where(var_79, var_80, var_74);
        }
        var_82 = wp::where(var_76, var_77, var_81);
        // if MIN_CELLS_PER_DIMENSION > 1 and (                                                   <L 376>
        var_86 = (var_84 > var_85);
        var_83 = var_86;
        if (var_83) {
            // pbc_dim or cells_per_dimension[dim] > 1                                            <L 377>
            var_87 = var_82;
            if (!var_87) {
                var_88 = wp::extract(var_18, var_73);
                var_90 = (var_88 > var_89);
                var_87 = var_87 || var_90;
            }
            var_83 = var_83 && var_87;
        }
        if (var_83) {
            // while cells_per_dimension[dim] < MIN_CELLS_PER_DIMENSION:                          <L 379>
            start_while_0:;
            var_91 = wp::extract(var_18, var_73);
            var_92 = (var_91 < var_84);
            if ((var_92) == false) goto end_while_0;
                // cells_per_dimension[dim] = cells_per_dimension[dim] * 2                        <L 380>
                var_93 = wp::extract(var_18, var_73);
                var_95 = wp::mul(var_93, var_94);
                wp::assign_inplace(var_18, var_73, var_95);
        goto start_while_0;
        end_while_0:;
        }
        // pbc_dim = pbc_z                                                                        <L 371>
        var_97 = wp::copy(var_37);
        // if dim == 0:                                                                           <L 372>
        var_99 = (var_96 == var_98);
        if (var_99) {
            // pbc_dim = pbc_x                                                                    <L 373>
            var_100 = wp::copy(var_27);
        }
        else {
            // elif dim == 1:                                                                     <L 374>
            var_102 = (var_96 == var_101);
            if (var_102) {
                // pbc_dim = pbc_y                                                                <L 375>
                var_103 = wp::copy(var_32);
            }
            var_104 = wp::where(var_102, var_103, var_97);
        }
        var_105 = wp::where(var_99, var_100, var_104);
        // if MIN_CELLS_PER_DIMENSION > 1 and (                                                   <L 376>
        var_108 = (var_84 > var_107);
        var_106 = var_108;
        if (var_106) {
            // pbc_dim or cells_per_dimension[dim] > 1                                            <L 377>
            var_109 = var_105;
            if (!var_109) {
                var_110 = wp::extract(var_18, var_96);
                var_112 = (var_110 > var_111);
                var_109 = var_109 || var_112;
            }
            var_106 = var_106 && var_109;
        }
        if (var_106) {
            // while cells_per_dimension[dim] < MIN_CELLS_PER_DIMENSION:                          <L 379>
            start_while_2:;
            var_113 = wp::extract(var_18, var_96);
            var_114 = (var_113 < var_84);
            if ((var_114) == false) goto end_while_2;
                // cells_per_dimension[dim] = cells_per_dimension[dim] * 2                        <L 380>
                var_115 = wp::extract(var_18, var_96);
                var_117 = wp::mul(var_115, var_116);
                wp::assign_inplace(var_18, var_96, var_117);
        goto start_while_2;
        end_while_2:;
        }
        // pbc_dim = pbc_z                                                                        <L 371>
        var_119 = wp::copy(var_37);
        // if dim == 0:                                                                           <L 372>
        var_121 = (var_118 == var_120);
        if (var_121) {
            // pbc_dim = pbc_x                                                                    <L 373>
            var_122 = wp::copy(var_27);
        }
        else {
            // elif dim == 1:                                                                     <L 374>
            var_124 = (var_118 == var_123);
            if (var_124) {
                // pbc_dim = pbc_y                                                                <L 375>
                var_125 = wp::copy(var_32);
            }
            var_126 = wp::where(var_124, var_125, var_119);
        }
        var_127 = wp::where(var_121, var_122, var_126);
        // if MIN_CELLS_PER_DIMENSION > 1 and (                                                   <L 376>
        var_130 = (var_84 > var_129);
        var_128 = var_130;
        if (var_128) {
            // pbc_dim or cells_per_dimension[dim] > 1                                            <L 377>
            var_131 = var_127;
            if (!var_131) {
                var_132 = wp::extract(var_18, var_118);
                var_134 = (var_132 > var_133);
                var_131 = var_131 || var_134;
            }
            var_128 = var_128 && var_131;
        }
        if (var_128) {
            // while cells_per_dimension[dim] < MIN_CELLS_PER_DIMENSION:                          <L 379>
            start_while_4:;
            var_135 = wp::extract(var_18, var_118);
            var_136 = (var_135 < var_84);
            if ((var_136) == false) goto end_while_4;
                // cells_per_dimension[dim] = cells_per_dimension[dim] * 2                        <L 380>
                var_137 = wp::extract(var_18, var_118);
                var_139 = wp::mul(var_137, var_138);
                wp::assign_inplace(var_18, var_118, var_139);
        goto start_while_4;
        end_while_4:;
        }
        // max_total_cells_dp = wp.int64(max_total_cells)                                         <L 384>
        var_140 = wp::int64(var_max_total_cells);
        // num_systems_dp = wp.int64(num_systems)                                                 <L 385>
        var_141 = wp::int64(var_8);
        // total_cells = (                                                                        <L 386>
        // wp.int64(cells_per_dimension[0])                                                       <L 387>
        var_143 = wp::extract(var_18, var_142);
        var_144 = wp::int64(var_143);
        // * wp.int64(cells_per_dimension[1])                                                     <L 388>
        var_146 = wp::extract(var_18, var_145);
        var_147 = wp::int64(var_146);
        var_148 = wp::mul(var_144, var_147);
        // * wp.int64(cells_per_dimension[2])                                                     <L 389>
        var_150 = wp::extract(var_18, var_149);
        var_151 = wp::int64(var_150);
        var_152 = wp::mul(var_148, var_151);
        // while total_cells * num_systems_dp > max_total_cells_dp:                               <L 391>
        var_153 = wp::copy(var_118);
        start_while_6:;
        var_154 = wp::mul(var_152, var_141);
        var_155 = (var_154 > var_140);
        if ((var_155) == false) goto end_while_6;
            // for dim in range(3):                                                               <L 392>
            // cells_per_dimension[dim] = max(cells_per_dimension[dim] // 2, 1)                   <L 393>
            var_157 = wp::extract(var_18, var_156);
            var_159 = wp::floordiv(var_157, var_158);
            var_161 = wp::max(var_159, var_160);
            wp::assign_inplace(var_18, var_156, var_161);
            var_163 = wp::extract(var_18, var_162);
            var_165 = wp::floordiv(var_163, var_164);
            var_167 = wp::max(var_165, var_166);
            wp::assign_inplace(var_18, var_162, var_167);
            var_169 = wp::extract(var_18, var_168);
            var_171 = wp::floordiv(var_169, var_170);
            var_173 = wp::max(var_171, var_172);
            wp::assign_inplace(var_18, var_168, var_173);
            // total_cells = (                                                                    <L 394>
            // wp.int64(cells_per_dimension[0])                                                   <L 395>
            var_175 = wp::extract(var_18, var_174);
            var_176 = wp::int64(var_175);
            // * wp.int64(cells_per_dimension[1])                                                 <L 396>
            var_178 = wp::extract(var_18, var_177);
            var_179 = wp::int64(var_178);
            var_180 = wp::mul(var_176, var_179);
            // * wp.int64(cells_per_dimension[2])                                                 <L 397>
            var_182 = wp::extract(var_18, var_181);
            var_183 = wp::int64(var_182);
            var_184 = wp::mul(var_180, var_183);
            wp::assign(var_153, var_168);
            wp::assign(var_152, var_184);
        goto start_while_6;
        end_while_6:;
        // if BATCHED:                                                                            <L 400>
        // cells_per_dimension_batch[system_idx] = cells_per_dimension                            <L 401>
        wp::array_store(var_cells_per_dimension_batch, var_5, var_18);
    }
}



extern "C" __global__ void _batch_estimate_cell_list_sizes__mincells4__f64_307aa08b_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::mat_t<3, 3, wp::float64>> var_cell,
    wp::array_t<bool> var_pbc_single,
    wp::array_t<bool> var_pbc_batch,
    wp::float64 var_cell_size,
    wp::int32 var_max_nbins,
    wp::array_t<wp::int32> var_number_of_cells,
    wp::array_t<wp::int32> var_neighbor_search_radius_single,
    wp::array_t<wp::vec_t<3, wp::int32>> var_neighbor_search_radius_batch)
{
    

    for (size_t _idx = static_cast<size_t>(blockDim.x) * static_cast<size_t>(blockIdx.x) + static_cast<size_t>(threadIdx.x);
         _idx < dim.size;
         _idx += static_cast<size_t>(blockDim.x) * static_cast<size_t>(gridDim.x))
    {
            // reset shared memory allocator
        

        //---------
        // primal vars
        const wp::int32 var_0 = 0;
        wp::int32 var_1;
        const bool var_2 = true;
        wp::int32 var_3;
        wp::mat_t<3, 3, wp::float64>* var_4;
        wp::mat_t<3, 3, wp::float64> var_5;
        const wp::int32 var_6 = 1;
        wp::mat_t<3, 3, wp::float64> var_7;
        wp::mat_t<3, 3, wp::float64> var_8;
        const wp::int32 var_9 = 0;
        const wp::int32 var_10 = 0;
        const wp::int32 var_11 = 0;
        wp::vec_t<3, wp::int32> var_12;
        const bool var_13 = false;
        bool var_14;
        const bool var_15 = false;
        bool var_16;
        const bool var_17 = false;
        bool var_18;
        const wp::int32 var_19 = 0;
        bool* var_20;
        bool var_21;
        const wp::int32 var_22 = 2;
        bool var_23;
        const wp::int32 var_24 = 1;
        bool* var_25;
        bool var_26;
        const wp::int32 var_27 = 2;
        bool var_28;
        const wp::int32 var_29 = 2;
        bool* var_30;
        bool var_31;
        const wp::int32 var_32 = 2;
        bool var_33;
        const wp::int32 var_34 = 0;
        wp::float64 var_35;
        wp::vec_t<3, wp::float64> var_36;
        wp::float64 var_37;
        wp::float64 var_38;
        wp::float64 var_39;
        wp::float64 var_40;
        wp::float64 var_41;
        wp::int32 var_42;
        const wp::int32 var_43 = 1;
        wp::int32 var_44;
        const wp::int32 var_45 = 1;
        wp::float64 var_46;
        wp::vec_t<3, wp::float64> var_47;
        wp::float64 var_48;
        wp::float64 var_49;
        wp::float64 var_50;
        wp::float64 var_51;
        wp::float64 var_52;
        wp::int32 var_53;
        const wp::int32 var_54 = 1;
        wp::int32 var_55;
        const wp::int32 var_56 = 2;
        wp::float64 var_57;
        wp::vec_t<3, wp::float64> var_58;
        wp::float64 var_59;
        wp::float64 var_60;
        wp::float64 var_61;
        wp::float64 var_62;
        wp::float64 var_63;
        wp::int32 var_64;
        const wp::int32 var_65 = 1;
        wp::int32 var_66;
        const wp::int32 var_67 = 0;
        bool var_68;
        const wp::int32 var_69 = 0;
        bool var_70;
        bool var_71;
        const wp::int32 var_72 = 1;
        bool var_73;
        bool var_74;
        bool var_75;
        bool var_76;
        bool var_77;
        const wp::int32 var_78 = 4;
        const wp::int32 var_79 = 1;
        bool var_80;
        bool var_81;
        wp::int32 var_82;
        const wp::int32 var_83 = 1;
        bool var_84;
        wp::int32 var_85;
        bool var_86;
        wp::int32 var_87;
        const wp::int32 var_88 = 2;
        wp::int32 var_89;
        const wp::int32 var_90 = 1;
        bool var_91;
        const wp::int32 var_92 = 0;
        bool var_93;
        bool var_94;
        const wp::int32 var_95 = 1;
        bool var_96;
        bool var_97;
        bool var_98;
        bool var_99;
        bool var_100;
        const wp::int32 var_101 = 1;
        bool var_102;
        bool var_103;
        wp::int32 var_104;
        const wp::int32 var_105 = 1;
        bool var_106;
        wp::int32 var_107;
        bool var_108;
        wp::int32 var_109;
        const wp::int32 var_110 = 2;
        wp::int32 var_111;
        const wp::int32 var_112 = 2;
        bool var_113;
        const wp::int32 var_114 = 0;
        bool var_115;
        bool var_116;
        const wp::int32 var_117 = 1;
        bool var_118;
        bool var_119;
        bool var_120;
        bool var_121;
        bool var_122;
        const wp::int32 var_123 = 1;
        bool var_124;
        bool var_125;
        wp::int32 var_126;
        const wp::int32 var_127 = 1;
        bool var_128;
        wp::int32 var_129;
        bool var_130;
        wp::int32 var_131;
        const wp::int32 var_132 = 2;
        wp::int32 var_133;
        wp::int64 var_134;
        const wp::int32 var_135 = 0;
        wp::int32 var_136;
        wp::int64 var_137;
        const wp::int32 var_138 = 1;
        wp::int32 var_139;
        wp::int64 var_140;
        wp::int64 var_141;
        const wp::int32 var_142 = 2;
        wp::int32 var_143;
        wp::int64 var_144;
        wp::int64 var_145;
        wp::int32 var_146;
        bool var_147;
        const wp::int32 var_148 = 0;
        wp::int32 var_149;
        const wp::int32 var_150 = 2;
        wp::int32 var_151;
        const wp::int32 var_152 = 1;
        wp::int32 var_153;
        const wp::int32 var_154 = 1;
        wp::int32 var_155;
        const wp::int32 var_156 = 2;
        wp::int32 var_157;
        const wp::int32 var_158 = 1;
        wp::int32 var_159;
        const wp::int32 var_160 = 2;
        wp::int32 var_161;
        const wp::int32 var_162 = 2;
        wp::int32 var_163;
        const wp::int32 var_164 = 1;
        wp::int32 var_165;
        const wp::int32 var_166 = 0;
        wp::int32 var_167;
        wp::int64 var_168;
        const wp::int32 var_169 = 1;
        wp::int32 var_170;
        wp::int64 var_171;
        wp::int64 var_172;
        const wp::int32 var_173 = 2;
        wp::int32 var_174;
        wp::int64 var_175;
        wp::int64 var_176;
        const wp::int32 var_177 = 0;
        const wp::int32 var_178 = 0;
        const wp::int32 var_179 = 0;
        wp::vec_t<3, wp::int32> var_180;
        const wp::int32 var_181 = 0;
        wp::float64 var_182;
        wp::vec_t<3, wp::float64> var_183;
        wp::float64 var_184;
        wp::float64 var_185;
        bool var_186;
        const wp::int32 var_187 = 0;
        bool var_188;
        bool var_189;
        const wp::int32 var_190 = 1;
        bool var_191;
        bool var_192;
        bool var_193;
        bool var_194;
        bool var_195;
        wp::int32 var_196;
        const wp::int32 var_197 = 1;
        bool var_198;
        bool var_199;
        const wp::int32 var_200 = 0;
        wp::int32 var_201;
        wp::float64 var_202;
        wp::float64 var_203;
        wp::float64 var_204;
        wp::float64 var_205;
        wp::int32 var_206;
        const wp::int32 var_207 = 1;
        wp::float64 var_208;
        wp::vec_t<3, wp::float64> var_209;
        wp::float64 var_210;
        wp::float64 var_211;
        bool var_212;
        const wp::int32 var_213 = 0;
        bool var_214;
        bool var_215;
        const wp::int32 var_216 = 1;
        bool var_217;
        bool var_218;
        bool var_219;
        bool var_220;
        bool var_221;
        wp::int32 var_222;
        const wp::int32 var_223 = 1;
        bool var_224;
        bool var_225;
        const wp::int32 var_226 = 0;
        wp::int32 var_227;
        wp::float64 var_228;
        wp::float64 var_229;
        wp::float64 var_230;
        wp::float64 var_231;
        wp::int32 var_232;
        const wp::int32 var_233 = 2;
        wp::float64 var_234;
        wp::vec_t<3, wp::float64> var_235;
        wp::float64 var_236;
        wp::float64 var_237;
        bool var_238;
        const wp::int32 var_239 = 0;
        bool var_240;
        bool var_241;
        const wp::int32 var_242 = 1;
        bool var_243;
        bool var_244;
        bool var_245;
        bool var_246;
        bool var_247;
        wp::int32 var_248;
        const wp::int32 var_249 = 1;
        bool var_250;
        bool var_251;
        const wp::int32 var_252 = 0;
        wp::int32 var_253;
        wp::float64 var_254;
        wp::float64 var_255;
        wp::float64 var_256;
        wp::float64 var_257;
        wp::int32 var_258;
        wp::int32 var_259;
        //---------
        // forward
        // def _kernel(                                                                           <L 128>
        // system_idx = wp.int32(0)                                                               <L 175>
        var_1 = wp::int32(var_0);
        // if BATCHED:                                                                            <L 176>
        // system_idx = wp.tid()                                                                  <L 177>
        var_3 = builtin_tid1d();
        // inverse_cell_transpose = wp.transpose(wp.inverse(cell[system_idx]))                    <L 179>
        var_4 = wp::address(var_cell, var_3);
        var_7 = wp::load(var_4, var_cell, var_6);
        var_5 = wp::inverse(var_7);
        var_8 = wp::transpose(var_5);
        // cells_per_dimension = wp.vec3i(0, 0, 0)                                                <L 180>
        var_12 = wp::vec_t<3, wp::int32>(var_9, var_10, var_11);
        // pbc_x = wp.bool(False)                                                                 <L 181>
        var_14 = bool(var_13);
        // pbc_y = wp.bool(False)                                                                 <L 182>
        var_16 = bool(var_15);
        // pbc_z = wp.bool(False)                                                                 <L 183>
        var_18 = bool(var_17);
        // if BATCHED:                                                                            <L 184>
        // pbc_x = pbc_batch[system_idx, 0]                                                       <L 185>
        var_20 = wp::address(var_pbc_batch, var_3, var_19);
        var_23 = wp::load(var_20, var_pbc_batch, var_22);
        var_21 = wp::copy(var_23);
        // pbc_y = pbc_batch[system_idx, 1]                                                       <L 186>
        var_25 = wp::address(var_pbc_batch, var_3, var_24);
        var_28 = wp::load(var_25, var_pbc_batch, var_27);
        var_26 = wp::copy(var_28);
        // pbc_z = pbc_batch[system_idx, 2]                                                       <L 187>
        var_30 = wp::address(var_pbc_batch, var_3, var_29);
        var_33 = wp::load(var_30, var_pbc_batch, var_32);
        var_31 = wp::copy(var_33);
        // for dim in range(3):                                                                   <L 193>
        // face_distance = type(cell_size)(1.0) / wp.length(                                      <L 194>
        var_35 = 1.0;
        // inverse_cell_transpose[dim]                                                            <L 195>
        var_36 = wp::extract(var_8, var_34);
        var_37 = wp::length(var_36);
        var_38 = wp::div(var_35, var_37);
        // ratio = wp.min(face_distance / cell_size, type(cell_size)(max_nbins))                  <L 199>
        var_39 = wp::div(var_38, var_cell_size);
        var_40 = wp::float64(var_max_nbins);
        var_41 = wp::min(var_39, var_40);
        // cells_per_dimension[dim] = max(wp.int32(ratio), 1)                                     <L 200>
        var_42 = wp::int32(var_41);
        var_44 = wp::max(var_42, var_43);
        wp::assign_inplace(var_12, var_34, var_44);
        // face_distance = type(cell_size)(1.0) / wp.length(                                      <L 194>
        var_46 = 1.0;
        // inverse_cell_transpose[dim]                                                            <L 195>
        var_47 = wp::extract(var_8, var_45);
        var_48 = wp::length(var_47);
        var_49 = wp::div(var_46, var_48);
        // ratio = wp.min(face_distance / cell_size, type(cell_size)(max_nbins))                  <L 199>
        var_50 = wp::div(var_49, var_cell_size);
        var_51 = wp::float64(var_max_nbins);
        var_52 = wp::min(var_50, var_51);
        // cells_per_dimension[dim] = max(wp.int32(ratio), 1)                                     <L 200>
        var_53 = wp::int32(var_52);
        var_55 = wp::max(var_53, var_54);
        wp::assign_inplace(var_12, var_45, var_55);
        // face_distance = type(cell_size)(1.0) / wp.length(                                      <L 194>
        var_57 = 1.0;
        // inverse_cell_transpose[dim]                                                            <L 195>
        var_58 = wp::extract(var_8, var_56);
        var_59 = wp::length(var_58);
        var_60 = wp::div(var_57, var_59);
        // ratio = wp.min(face_distance / cell_size, type(cell_size)(max_nbins))                  <L 199>
        var_61 = wp::div(var_60, var_cell_size);
        var_62 = wp::float64(var_max_nbins);
        var_63 = wp::min(var_61, var_62);
        // cells_per_dimension[dim] = max(wp.int32(ratio), 1)                                     <L 200>
        var_64 = wp::int32(var_63);
        var_66 = wp::max(var_64, var_65);
        wp::assign_inplace(var_12, var_56, var_66);
        // for dim in range(3):                                                                   <L 202>
        // pbc_dim = pbc_z                                                                        <L 203>
        var_68 = wp::copy(var_31);
        // if dim == 0:                                                                           <L 204>
        var_70 = (var_67 == var_69);
        if (var_70) {
            // pbc_dim = pbc_x                                                                    <L 205>
            var_71 = wp::copy(var_21);
        }
        else {
            // elif dim == 1:                                                                     <L 206>
            var_73 = (var_67 == var_72);
            if (var_73) {
                // pbc_dim = pbc_y                                                                <L 207>
                var_74 = wp::copy(var_26);
            }
            var_75 = wp::where(var_73, var_74, var_68);
        }
        var_76 = wp::where(var_70, var_71, var_75);
        // if MIN_CELLS_PER_DIMENSION > 1 and (                                                   <L 208>
        var_80 = (var_78 > var_79);
        var_77 = var_80;
        if (var_77) {
            // pbc_dim or cells_per_dimension[dim] > 1                                            <L 209>
            var_81 = var_76;
            if (!var_81) {
                var_82 = wp::extract(var_12, var_67);
                var_84 = (var_82 > var_83);
                var_81 = var_81 || var_84;
            }
            var_77 = var_77 && var_81;
        }
        if (var_77) {
            // while cells_per_dimension[dim] < MIN_CELLS_PER_DIMENSION:                          <L 211>
            start_while_0:;
            var_85 = wp::extract(var_12, var_67);
            var_86 = (var_85 < var_78);
            if ((var_86) == false) goto end_while_0;
                // cells_per_dimension[dim] = cells_per_dimension[dim] * 2                        <L 212>
                var_87 = wp::extract(var_12, var_67);
                var_89 = wp::mul(var_87, var_88);
                wp::assign_inplace(var_12, var_67, var_89);
        goto start_while_0;
        end_while_0:;
        }
        // pbc_dim = pbc_z                                                                        <L 203>
        var_91 = wp::copy(var_31);
        // if dim == 0:                                                                           <L 204>
        var_93 = (var_90 == var_92);
        if (var_93) {
            // pbc_dim = pbc_x                                                                    <L 205>
            var_94 = wp::copy(var_21);
        }
        else {
            // elif dim == 1:                                                                     <L 206>
            var_96 = (var_90 == var_95);
            if (var_96) {
                // pbc_dim = pbc_y                                                                <L 207>
                var_97 = wp::copy(var_26);
            }
            var_98 = wp::where(var_96, var_97, var_91);
        }
        var_99 = wp::where(var_93, var_94, var_98);
        // if MIN_CELLS_PER_DIMENSION > 1 and (                                                   <L 208>
        var_102 = (var_78 > var_101);
        var_100 = var_102;
        if (var_100) {
            // pbc_dim or cells_per_dimension[dim] > 1                                            <L 209>
            var_103 = var_99;
            if (!var_103) {
                var_104 = wp::extract(var_12, var_90);
                var_106 = (var_104 > var_105);
                var_103 = var_103 || var_106;
            }
            var_100 = var_100 && var_103;
        }
        if (var_100) {
            // while cells_per_dimension[dim] < MIN_CELLS_PER_DIMENSION:                          <L 211>
            start_while_2:;
            var_107 = wp::extract(var_12, var_90);
            var_108 = (var_107 < var_78);
            if ((var_108) == false) goto end_while_2;
                // cells_per_dimension[dim] = cells_per_dimension[dim] * 2                        <L 212>
                var_109 = wp::extract(var_12, var_90);
                var_111 = wp::mul(var_109, var_110);
                wp::assign_inplace(var_12, var_90, var_111);
        goto start_while_2;
        end_while_2:;
        }
        // pbc_dim = pbc_z                                                                        <L 203>
        var_113 = wp::copy(var_31);
        // if dim == 0:                                                                           <L 204>
        var_115 = (var_112 == var_114);
        if (var_115) {
            // pbc_dim = pbc_x                                                                    <L 205>
            var_116 = wp::copy(var_21);
        }
        else {
            // elif dim == 1:                                                                     <L 206>
            var_118 = (var_112 == var_117);
            if (var_118) {
                // pbc_dim = pbc_y                                                                <L 207>
                var_119 = wp::copy(var_26);
            }
            var_120 = wp::where(var_118, var_119, var_113);
        }
        var_121 = wp::where(var_115, var_116, var_120);
        // if MIN_CELLS_PER_DIMENSION > 1 and (                                                   <L 208>
        var_124 = (var_78 > var_123);
        var_122 = var_124;
        if (var_122) {
            // pbc_dim or cells_per_dimension[dim] > 1                                            <L 209>
            var_125 = var_121;
            if (!var_125) {
                var_126 = wp::extract(var_12, var_112);
                var_128 = (var_126 > var_127);
                var_125 = var_125 || var_128;
            }
            var_122 = var_122 && var_125;
        }
        if (var_122) {
            // while cells_per_dimension[dim] < MIN_CELLS_PER_DIMENSION:                          <L 211>
            start_while_4:;
            var_129 = wp::extract(var_12, var_112);
            var_130 = (var_129 < var_78);
            if ((var_130) == false) goto end_while_4;
                // cells_per_dimension[dim] = cells_per_dimension[dim] * 2                        <L 212>
                var_131 = wp::extract(var_12, var_112);
                var_133 = wp::mul(var_131, var_132);
                wp::assign_inplace(var_12, var_112, var_133);
        goto start_while_4;
        end_while_4:;
        }
        // max_nbins_dp = wp.int64(max_nbins)                                                     <L 216>
        var_134 = wp::int64(var_max_nbins);
        // total_cells = (                                                                        <L 217>
        // wp.int64(cells_per_dimension[0])                                                       <L 218>
        var_136 = wp::extract(var_12, var_135);
        var_137 = wp::int64(var_136);
        // * wp.int64(cells_per_dimension[1])                                                     <L 219>
        var_139 = wp::extract(var_12, var_138);
        var_140 = wp::int64(var_139);
        var_141 = wp::mul(var_137, var_140);
        // * wp.int64(cells_per_dimension[2])                                                     <L 220>
        var_143 = wp::extract(var_12, var_142);
        var_144 = wp::int64(var_143);
        var_145 = wp::mul(var_141, var_144);
        // while total_cells > max_nbins_dp:                                                      <L 222>
        var_146 = wp::copy(var_112);
        start_while_6:;
        var_147 = (var_145 > var_134);
        if ((var_147) == false) goto end_while_6;
            // for dim in range(3):                                                               <L 223>
            // cells_per_dimension[dim] = max(cells_per_dimension[dim] // 2, 1)                   <L 224>
            var_149 = wp::extract(var_12, var_148);
            var_151 = wp::floordiv(var_149, var_150);
            var_153 = wp::max(var_151, var_152);
            wp::assign_inplace(var_12, var_148, var_153);
            var_155 = wp::extract(var_12, var_154);
            var_157 = wp::floordiv(var_155, var_156);
            var_159 = wp::max(var_157, var_158);
            wp::assign_inplace(var_12, var_154, var_159);
            var_161 = wp::extract(var_12, var_160);
            var_163 = wp::floordiv(var_161, var_162);
            var_165 = wp::max(var_163, var_164);
            wp::assign_inplace(var_12, var_160, var_165);
            // total_cells = (                                                                    <L 225>
            // wp.int64(cells_per_dimension[0])                                                   <L 226>
            var_167 = wp::extract(var_12, var_166);
            var_168 = wp::int64(var_167);
            // * wp.int64(cells_per_dimension[1])                                                 <L 227>
            var_170 = wp::extract(var_12, var_169);
            var_171 = wp::int64(var_170);
            var_172 = wp::mul(var_168, var_171);
            // * wp.int64(cells_per_dimension[2])                                                 <L 228>
            var_174 = wp::extract(var_12, var_173);
            var_175 = wp::int64(var_174);
            var_176 = wp::mul(var_172, var_175);
            wp::assign(var_146, var_160);
            wp::assign(var_145, var_176);
        goto start_while_6;
        end_while_6:;
        // search_radius = wp.vec3i(0, 0, 0)                                                      <L 231>
        var_180 = wp::vec_t<3, wp::int32>(var_177, var_178, var_179);
        // for dim in range(3):                                                                   <L 232>
        // face_distance = type(cell_size)(1.0) / wp.length(                                      <L 233>
        var_182 = 1.0;
        // inverse_cell_transpose[dim]                                                            <L 234>
        var_183 = wp::extract(var_8, var_181);
        var_184 = wp::length(var_183);
        var_185 = wp::div(var_182, var_184);
        // pbc_dim = pbc_z                                                                        <L 236>
        var_186 = wp::copy(var_31);
        // if dim == 0:                                                                           <L 237>
        var_188 = (var_181 == var_187);
        if (var_188) {
            // pbc_dim = pbc_x                                                                    <L 238>
            var_189 = wp::copy(var_21);
        }
        else {
            // elif dim == 1:                                                                     <L 239>
            var_191 = (var_181 == var_190);
            if (var_191) {
                // pbc_dim = pbc_y                                                                <L 240>
                var_192 = wp::copy(var_26);
            }
            var_193 = wp::where(var_191, var_192, var_186);
        }
        var_194 = wp::where(var_188, var_189, var_193);
        // if cells_per_dimension[dim] == 1 and not pbc_dim:                                      <L 241>
        var_196 = wp::extract(var_12, var_181);
        var_198 = (var_196 == var_197);
        var_195 = var_198;
        if (var_195) {
            var_199 = wp::unot(var_194);
            var_195 = var_195 && var_199;
        }
        if (var_195) {
            // search_radius[dim] = 0                                                             <L 242>
            wp::assign_inplace(var_180, var_181, var_200);
        }
        else {
            // search_radius[dim] = wp.int32(                                                     <L 244>
            // wp.ceil(                                                                           <L 245>
            // cell_size                                                                          <L 246>
            // * type(cell_size)(cells_per_dimension[dim])                                        <L 247>
            var_201 = wp::extract(var_12, var_181);
            var_202 = wp::float64(var_201);
            var_203 = wp::mul(var_cell_size, var_202);
            // / face_distance                                                                    <L 248>
            var_204 = wp::div(var_203, var_185);
            var_205 = wp::ceil(var_204);
            var_206 = wp::int32(var_205);
            // search_radius[dim] = wp.int32(                                                     <L 244>
            wp::assign_inplace(var_180, var_181, var_206);
        }
        // face_distance = type(cell_size)(1.0) / wp.length(                                      <L 233>
        var_208 = 1.0;
        // inverse_cell_transpose[dim]                                                            <L 234>
        var_209 = wp::extract(var_8, var_207);
        var_210 = wp::length(var_209);
        var_211 = wp::div(var_208, var_210);
        // pbc_dim = pbc_z                                                                        <L 236>
        var_212 = wp::copy(var_31);
        // if dim == 0:                                                                           <L 237>
        var_214 = (var_207 == var_213);
        if (var_214) {
            // pbc_dim = pbc_x                                                                    <L 238>
            var_215 = wp::copy(var_21);
        }
        else {
            // elif dim == 1:                                                                     <L 239>
            var_217 = (var_207 == var_216);
            if (var_217) {
                // pbc_dim = pbc_y                                                                <L 240>
                var_218 = wp::copy(var_26);
            }
            var_219 = wp::where(var_217, var_218, var_212);
        }
        var_220 = wp::where(var_214, var_215, var_219);
        // if cells_per_dimension[dim] == 1 and not pbc_dim:                                      <L 241>
        var_222 = wp::extract(var_12, var_207);
        var_224 = (var_222 == var_223);
        var_221 = var_224;
        if (var_221) {
            var_225 = wp::unot(var_220);
            var_221 = var_221 && var_225;
        }
        if (var_221) {
            // search_radius[dim] = 0                                                             <L 242>
            wp::assign_inplace(var_180, var_207, var_226);
        }
        else {
            // search_radius[dim] = wp.int32(                                                     <L 244>
            // wp.ceil(                                                                           <L 245>
            // cell_size                                                                          <L 246>
            // * type(cell_size)(cells_per_dimension[dim])                                        <L 247>
            var_227 = wp::extract(var_12, var_207);
            var_228 = wp::float64(var_227);
            var_229 = wp::mul(var_cell_size, var_228);
            // / face_distance                                                                    <L 248>
            var_230 = wp::div(var_229, var_211);
            var_231 = wp::ceil(var_230);
            var_232 = wp::int32(var_231);
            // search_radius[dim] = wp.int32(                                                     <L 244>
            wp::assign_inplace(var_180, var_207, var_232);
        }
        // face_distance = type(cell_size)(1.0) / wp.length(                                      <L 233>
        var_234 = 1.0;
        // inverse_cell_transpose[dim]                                                            <L 234>
        var_235 = wp::extract(var_8, var_233);
        var_236 = wp::length(var_235);
        var_237 = wp::div(var_234, var_236);
        // pbc_dim = pbc_z                                                                        <L 236>
        var_238 = wp::copy(var_31);
        // if dim == 0:                                                                           <L 237>
        var_240 = (var_233 == var_239);
        if (var_240) {
            // pbc_dim = pbc_x                                                                    <L 238>
            var_241 = wp::copy(var_21);
        }
        else {
            // elif dim == 1:                                                                     <L 239>
            var_243 = (var_233 == var_242);
            if (var_243) {
                // pbc_dim = pbc_y                                                                <L 240>
                var_244 = wp::copy(var_26);
            }
            var_245 = wp::where(var_243, var_244, var_238);
        }
        var_246 = wp::where(var_240, var_241, var_245);
        // if cells_per_dimension[dim] == 1 and not pbc_dim:                                      <L 241>
        var_248 = wp::extract(var_12, var_233);
        var_250 = (var_248 == var_249);
        var_247 = var_250;
        if (var_247) {
            var_251 = wp::unot(var_246);
            var_247 = var_247 && var_251;
        }
        if (var_247) {
            // search_radius[dim] = 0                                                             <L 242>
            wp::assign_inplace(var_180, var_233, var_252);
        }
        else {
            // search_radius[dim] = wp.int32(                                                     <L 244>
            // wp.ceil(                                                                           <L 245>
            // cell_size                                                                          <L 246>
            // * type(cell_size)(cells_per_dimension[dim])                                        <L 247>
            var_253 = wp::extract(var_12, var_233);
            var_254 = wp::float64(var_253);
            var_255 = wp::mul(var_cell_size, var_254);
            // / face_distance                                                                    <L 248>
            var_256 = wp::div(var_255, var_237);
            var_257 = wp::ceil(var_256);
            var_258 = wp::int32(var_257);
            // search_radius[dim] = wp.int32(                                                     <L 244>
            wp::assign_inplace(var_180, var_233, var_258);
        }
        // number_of_cells[system_idx] = wp.int32(total_cells)                                    <L 253>
        var_259 = wp::int32(var_145);
        wp::array_store(var_number_of_cells, var_3, var_259);
        // if BATCHED:                                                                            <L 254>
        // neighbor_search_radius_batch[system_idx] = search_radius                               <L 255>
        wp::array_store(var_neighbor_search_radius_batch, var_3, var_180);
    }
}



extern "C" __global__ void _compute_cells_per_system_3a86ccd1_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::vec_t<3, wp::int32>> var_cells_per_dimension,
    wp::array_t<wp::int32> var_cells_per_system)
{
    

    for (size_t _idx = static_cast<size_t>(blockDim.x) * static_cast<size_t>(blockIdx.x) + static_cast<size_t>(threadIdx.x);
         _idx < dim.size;
         _idx += static_cast<size_t>(blockDim.x) * static_cast<size_t>(gridDim.x))
    {
            // reset shared memory allocator
        

        //---------
        // primal vars
        wp::int32 var_0;
        wp::vec_t<3, wp::int32>* var_1;
        wp::vec_t<3, wp::int32> var_2;
        const wp::int32 var_3 = 1;
        wp::vec_t<3, wp::int32> var_4;
        const wp::int32 var_5 = 0;
        wp::int32 var_6;
        const wp::int32 var_7 = 1;
        wp::int32 var_8;
        wp::int32 var_9;
        const wp::int32 var_10 = 2;
        wp::int32 var_11;
        wp::int32 var_12;
        //---------
        // forward
        // def _compute_cells_per_system(                                                         <L 2130>
        // system_idx = wp.tid()                                                                  <L 2157>
        var_0 = builtin_tid1d();
        // dims = cells_per_dimension[system_idx]                                                 <L 2158>
        var_1 = wp::address(var_cells_per_dimension, var_0);
        var_4 = wp::load(var_1, var_cells_per_dimension, var_3);
        var_2 = wp::copy(var_4);
        // cells_per_system[system_idx] = dims[0] * dims[1] * dims[2]                             <L 2159>
        var_6 = wp::extract(var_2, var_5);
        var_8 = wp::extract(var_2, var_7);
        var_9 = wp::mul(var_6, var_8);
        var_11 = wp::extract(var_2, var_10);
        var_12 = wp::mul(var_9, var_11);
        wp::array_store(var_cells_per_system, var_0, var_12);
    }
}



extern "C" __global__ void _batch_cell_list_bin_atoms__f64_4a06bf6f_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::vec_t<3, wp::float64>> var_positions,
    wp::array_t<wp::mat_t<3, 3, wp::float64>> var_cell,
    wp::array_t<bool> var_pbc_single,
    wp::array_t<bool> var_pbc_batch,
    wp::array_t<wp::int32> var_batch_idx,
    wp::array_t<wp::int32> var_cells_per_dimension_single,
    wp::array_t<wp::vec_t<3, wp::int32>> var_cells_per_dimension_batch,
    wp::array_t<wp::int32> var_cell_offsets,
    wp::array_t<wp::vec_t<3, wp::int32>> var_atom_to_cell_mapping,
    wp::array_t<wp::int32> var_atoms_per_cell_count,
    wp::array_t<wp::int32> var_cell_atom_start_indices,
    wp::array_t<wp::int32> var_cell_atom_list)
{
    

    for (size_t _idx = static_cast<size_t>(blockDim.x) * static_cast<size_t>(blockIdx.x) + static_cast<size_t>(threadIdx.x);
         _idx < dim.size;
         _idx += static_cast<size_t>(blockDim.x) * static_cast<size_t>(gridDim.x))
    {
            // reset shared memory allocator
        

        //---------
        // primal vars
        wp::int32 var_0;
        wp::shape_t* var_1;
        const wp::int32 var_2 = 0;
        wp::int32 var_3;
        wp::shape_t var_4;
        bool var_5;
        const wp::int32 var_6 = 0;
        wp::int32 var_7;
        const wp::int32 var_8 = 0;
        wp::int32 var_9;
        const wp::int32 var_10 = 0;
        const wp::int32 var_11 = 0;
        const wp::int32 var_12 = 0;
        wp::vec_t<3, wp::int32> var_13;
        const bool var_14 = false;
        bool var_15;
        const bool var_16 = false;
        bool var_17;
        const bool var_18 = false;
        bool var_19;
        wp::vec_t<3, wp::float64>* var_20;
        wp::vec_t<3, wp::float64> var_21;
        const wp::int32 var_22 = 1;
        wp::vec_t<3, wp::float64> var_23;
        const bool var_24 = true;
        wp::int32* var_25;
        wp::int32 var_26;
        const wp::int32 var_27 = 1;
        wp::int32 var_28;
        wp::int32* var_29;
        wp::int32 var_30;
        const wp::int32 var_31 = 1;
        wp::int32 var_32;
        wp::vec_t<3, wp::int32>* var_33;
        wp::vec_t<3, wp::int32> var_34;
        const wp::int32 var_35 = 1;
        wp::vec_t<3, wp::int32> var_36;
        const wp::int32 var_37 = 0;
        bool* var_38;
        bool var_39;
        const wp::int32 var_40 = 2;
        bool var_41;
        const wp::int32 var_42 = 1;
        bool* var_43;
        bool var_44;
        const wp::int32 var_45 = 2;
        bool var_46;
        const wp::int32 var_47 = 2;
        bool* var_48;
        bool var_49;
        const wp::int32 var_50 = 2;
        bool var_51;
        wp::vec_t<3, wp::float64>* var_52;
        wp::mat_t<3, 3, wp::float64>* var_53;
        wp::mat_t<3, 3, wp::float64> var_54;
        const wp::int32 var_55 = 1;
        wp::mat_t<3, 3, wp::float64> var_56;
        wp::vec_t<3, wp::float64> var_57;
        const wp::int32 var_58 = 1;
        wp::vec_t<3, wp::float64> var_59;
        const wp::int32 var_60 = 0;
        const wp::int32 var_61 = 0;
        const wp::int32 var_62 = 0;
        wp::vec_t<3, wp::int32> var_63;
        const wp::int32 var_64 = 0;
        wp::float64 var_65;
        wp::float64 var_66;
        wp::int32 var_67;
        wp::float64 var_68;
        wp::float64 var_69;
        wp::float64 var_70;
        wp::int32 var_71;
        bool var_72;
        const wp::int32 var_73 = 0;
        bool var_74;
        bool var_75;
        const wp::int32 var_76 = 1;
        bool var_77;
        bool var_78;
        bool var_79;
        bool var_80;
        bool var_81;
        wp::int32 var_82;
        wp::int32 var_83;
        wp::int32 var_84;
        wp::int32 var_85;
        wp::int32 var_86;
        const wp::int32 var_87 = 0;
        wp::int32 var_88;
        const wp::int32 var_89 = 1;
        wp::int32 var_90;
        wp::int32 var_91;
        const wp::int32 var_92 = 1;
        wp::float64 var_93;
        wp::float64 var_94;
        wp::int32 var_95;
        wp::float64 var_96;
        wp::float64 var_97;
        wp::float64 var_98;
        wp::int32 var_99;
        bool var_100;
        const wp::int32 var_101 = 0;
        bool var_102;
        bool var_103;
        const wp::int32 var_104 = 1;
        bool var_105;
        bool var_106;
        bool var_107;
        bool var_108;
        bool var_109;
        wp::int32 var_110;
        wp::int32 var_111;
        wp::int32 var_112;
        wp::int32 var_113;
        wp::int32 var_114;
        const wp::int32 var_115 = 0;
        wp::int32 var_116;
        const wp::int32 var_117 = 1;
        wp::int32 var_118;
        wp::int32 var_119;
        wp::int32 var_120;
        wp::int32 var_121;
        const wp::int32 var_122 = 2;
        wp::float64 var_123;
        wp::float64 var_124;
        wp::int32 var_125;
        wp::float64 var_126;
        wp::float64 var_127;
        wp::float64 var_128;
        wp::int32 var_129;
        bool var_130;
        const wp::int32 var_131 = 0;
        bool var_132;
        bool var_133;
        const wp::int32 var_134 = 1;
        bool var_135;
        bool var_136;
        bool var_137;
        bool var_138;
        bool var_139;
        wp::int32 var_140;
        wp::int32 var_141;
        wp::int32 var_142;
        wp::int32 var_143;
        wp::int32 var_144;
        const wp::int32 var_145 = 0;
        wp::int32 var_146;
        const wp::int32 var_147 = 1;
        wp::int32 var_148;
        wp::int32 var_149;
        wp::int32 var_150;
        wp::int32 var_151;
        const wp::int32 var_152 = 0;
        wp::int32 var_153;
        wp::int32 var_154;
        const wp::int32 var_155 = 0;
        wp::int32 var_156;
        const wp::int32 var_157 = 1;
        wp::int32 var_158;
        const wp::int32 var_159 = 1;
        wp::int32 var_160;
        const wp::int32 var_161 = 2;
        wp::int32 var_162;
        wp::int32 var_163;
        wp::int32 var_164;
        wp::int32 var_165;
        wp::int32 var_166;
        const wp::int32 var_167 = 1;
        wp::int32 var_168;
        wp::int32* var_169;
        wp::int32 var_170;
        const wp::int32 var_171 = 1;
        wp::int32 var_172;
        //---------
        // forward
        // def _kernel(                                                                           <L 574>
        // atom_idx = wp.tid()                                                                    <L 633>
        var_0 = builtin_tid1d();
        // if atom_idx >= positions.shape[0]:                                                     <L 634>
        var_1 = &(var_positions.shape);
        var_4 = wp::load(var_1);
        var_3 = wp::extract(var_4, var_2);
        var_5 = (var_0 >= var_3);
        if (var_5) {
            // return                                                                             <L 635>
            continue;
        }
        // system_idx = wp.int32(0)                                                               <L 637>
        var_7 = wp::int32(var_6);
        // s_cell_offset = wp.int32(0)                                                            <L 638>
        var_9 = wp::int32(var_8);
        // s_cells_per_dimension = wp.vec3i(0, 0, 0)                                              <L 639>
        var_13 = wp::vec_t<3, wp::int32>(var_10, var_11, var_12);
        // pbc_x = wp.bool(False)                                                                 <L 640>
        var_15 = bool(var_14);
        // pbc_y = wp.bool(False)                                                                 <L 641>
        var_17 = bool(var_16);
        // pbc_z = wp.bool(False)                                                                 <L 642>
        var_19 = bool(var_18);
        // fractional_position = positions[atom_idx]                                              <L 643>
        var_20 = wp::address(var_positions, var_0);
        var_23 = wp::load(var_20, var_positions, var_22);
        var_21 = wp::copy(var_23);
        // if BATCHED:                                                                            <L 644>
        // system_idx = batch_idx[atom_idx]                                                       <L 645>
        var_25 = wp::address(var_batch_idx, var_0);
        var_28 = wp::load(var_25, var_batch_idx, var_27);
        var_26 = wp::copy(var_28);
        // s_cell_offset = cell_offsets[system_idx]                                               <L 646>
        var_29 = wp::address(var_cell_offsets, var_26);
        var_32 = wp::load(var_29, var_cell_offsets, var_31);
        var_30 = wp::copy(var_32);
        // s_cells_per_dimension = cells_per_dimension_batch[system_idx]                          <L 647>
        var_33 = wp::address(var_cells_per_dimension_batch, var_26);
        var_36 = wp::load(var_33, var_cells_per_dimension_batch, var_35);
        var_34 = wp::copy(var_36);
        // pbc_x = pbc_batch[system_idx, 0]                                                       <L 648>
        var_38 = wp::address(var_pbc_batch, var_26, var_37);
        var_41 = wp::load(var_38, var_pbc_batch, var_40);
        var_39 = wp::copy(var_41);
        // pbc_y = pbc_batch[system_idx, 1]                                                       <L 649>
        var_43 = wp::address(var_pbc_batch, var_26, var_42);
        var_46 = wp::load(var_43, var_pbc_batch, var_45);
        var_44 = wp::copy(var_46);
        // pbc_z = pbc_batch[system_idx, 2]                                                       <L 650>
        var_48 = wp::address(var_pbc_batch, var_26, var_47);
        var_51 = wp::load(var_48, var_pbc_batch, var_50);
        var_49 = wp::copy(var_51);
        // fractional_position = positions[atom_idx] * wp.inverse(cell[system_idx])               <L 651>
        var_52 = wp::address(var_positions, var_0);
        var_53 = wp::address(var_cell, var_26);
        var_56 = wp::load(var_53, var_cell, var_55);
        var_54 = wp::inverse(var_56);
        var_59 = wp::load(var_52, var_positions, var_58);
        var_57 = wp::mul(var_59, var_54);
        // cell_coords = wp.vec3i(0, 0, 0)                                                        <L 665>
        var_63 = wp::vec_t<3, wp::int32>(var_60, var_61, var_62);
        // for dim in range(3):                                                                   <L 666>
        // cell_coords[dim] = wp.int32(                                                           <L 667>
        // wp.floor(                                                                              <L 668>
        // fractional_position[dim]                                                               <L 669>
        var_65 = wp::extract(var_57, var_64);
        // * type(fractional_position[dim])(s_cells_per_dimension[dim])                           <L 670>
        var_66 = wp::extract(var_57, var_64);
        var_67 = wp::extract(var_34, var_64);
        var_68 = wp::float64(var_67);
        var_69 = wp::mul(var_65, var_68);
        var_70 = wp::floor(var_69);
        var_71 = wp::int32(var_70);
        // cell_coords[dim] = wp.int32(                                                           <L 667>
        wp::assign_inplace(var_63, var_64, var_71);
        // pbc_dim = pbc_z                                                                        <L 673>
        var_72 = wp::copy(var_49);
        // if dim == 0:                                                                           <L 674>
        var_74 = (var_64 == var_73);
        if (var_74) {
            // pbc_dim = pbc_x                                                                    <L 675>
            var_75 = wp::copy(var_39);
        }
        else {
            // elif dim == 1:                                                                     <L 676>
            var_77 = (var_64 == var_76);
            if (var_77) {
                // pbc_dim = pbc_y                                                                <L 677>
                var_78 = wp::copy(var_44);
            }
            var_79 = wp::where(var_77, var_78, var_72);
        }
        var_80 = wp::where(var_74, var_75, var_79);
        // if pbc_dim:                                                                            <L 678>
        var_81 = wp::copy(var_80);
        if (var_81) {
            // _, remainder = wpdivmod(cell_coords[dim], s_cells_per_dimension[dim])              <L 679>
            var_82 = wp::extract(var_63, var_64);
            var_83 = wp::extract(var_34, var_64);
            wpdivmod_0(var_82, var_83, var_84, var_85);
            // cell_coords[dim] = remainder                                                       <L 680>
            wp::assign_inplace(var_63, var_64, var_85);
        }
        else {
            // cell_coords[dim] = wp.clamp(                                                       <L 682>
            // cell_coords[dim], 0, s_cells_per_dimension[dim] - 1                                <L 683>
            var_86 = wp::extract(var_63, var_64);
            var_88 = wp::extract(var_34, var_64);
            var_90 = wp::sub(var_88, var_89);
            var_91 = wp::clamp(var_86, var_87, var_90);
            // cell_coords[dim] = wp.clamp(                                                       <L 682>
            wp::assign_inplace(var_63, var_64, var_91);
        }
        // cell_coords[dim] = wp.int32(                                                           <L 667>
        // wp.floor(                                                                              <L 668>
        // fractional_position[dim]                                                               <L 669>
        var_93 = wp::extract(var_57, var_92);
        // * type(fractional_position[dim])(s_cells_per_dimension[dim])                           <L 670>
        var_94 = wp::extract(var_57, var_92);
        var_95 = wp::extract(var_34, var_92);
        var_96 = wp::float64(var_95);
        var_97 = wp::mul(var_93, var_96);
        var_98 = wp::floor(var_97);
        var_99 = wp::int32(var_98);
        // cell_coords[dim] = wp.int32(                                                           <L 667>
        wp::assign_inplace(var_63, var_92, var_99);
        // pbc_dim = pbc_z                                                                        <L 673>
        var_100 = wp::copy(var_49);
        // if dim == 0:                                                                           <L 674>
        var_102 = (var_92 == var_101);
        if (var_102) {
            // pbc_dim = pbc_x                                                                    <L 675>
            var_103 = wp::copy(var_39);
        }
        else {
            // elif dim == 1:                                                                     <L 676>
            var_105 = (var_92 == var_104);
            if (var_105) {
                // pbc_dim = pbc_y                                                                <L 677>
                var_106 = wp::copy(var_44);
            }
            var_107 = wp::where(var_105, var_106, var_100);
        }
        var_108 = wp::where(var_102, var_103, var_107);
        // if pbc_dim:                                                                            <L 678>
        var_109 = wp::copy(var_108);
        if (var_109) {
            // _, remainder = wpdivmod(cell_coords[dim], s_cells_per_dimension[dim])              <L 679>
            var_110 = wp::extract(var_63, var_92);
            var_111 = wp::extract(var_34, var_92);
            wpdivmod_0(var_110, var_111, var_112, var_113);
            // cell_coords[dim] = remainder                                                       <L 680>
            wp::assign_inplace(var_63, var_92, var_113);
        }
        else {
            // cell_coords[dim] = wp.clamp(                                                       <L 682>
            // cell_coords[dim], 0, s_cells_per_dimension[dim] - 1                                <L 683>
            var_114 = wp::extract(var_63, var_92);
            var_116 = wp::extract(var_34, var_92);
            var_118 = wp::sub(var_116, var_117);
            var_119 = wp::clamp(var_114, var_115, var_118);
            // cell_coords[dim] = wp.clamp(                                                       <L 682>
            wp::assign_inplace(var_63, var_92, var_119);
        }
        var_120 = wp::where(var_109, var_112, var_84);
        var_121 = wp::where(var_109, var_113, var_85);
        // cell_coords[dim] = wp.int32(                                                           <L 667>
        // wp.floor(                                                                              <L 668>
        // fractional_position[dim]                                                               <L 669>
        var_123 = wp::extract(var_57, var_122);
        // * type(fractional_position[dim])(s_cells_per_dimension[dim])                           <L 670>
        var_124 = wp::extract(var_57, var_122);
        var_125 = wp::extract(var_34, var_122);
        var_126 = wp::float64(var_125);
        var_127 = wp::mul(var_123, var_126);
        var_128 = wp::floor(var_127);
        var_129 = wp::int32(var_128);
        // cell_coords[dim] = wp.int32(                                                           <L 667>
        wp::assign_inplace(var_63, var_122, var_129);
        // pbc_dim = pbc_z                                                                        <L 673>
        var_130 = wp::copy(var_49);
        // if dim == 0:                                                                           <L 674>
        var_132 = (var_122 == var_131);
        if (var_132) {
            // pbc_dim = pbc_x                                                                    <L 675>
            var_133 = wp::copy(var_39);
        }
        else {
            // elif dim == 1:                                                                     <L 676>
            var_135 = (var_122 == var_134);
            if (var_135) {
                // pbc_dim = pbc_y                                                                <L 677>
                var_136 = wp::copy(var_44);
            }
            var_137 = wp::where(var_135, var_136, var_130);
        }
        var_138 = wp::where(var_132, var_133, var_137);
        // if pbc_dim:                                                                            <L 678>
        var_139 = wp::copy(var_138);
        if (var_139) {
            // _, remainder = wpdivmod(cell_coords[dim], s_cells_per_dimension[dim])              <L 679>
            var_140 = wp::extract(var_63, var_122);
            var_141 = wp::extract(var_34, var_122);
            wpdivmod_0(var_140, var_141, var_142, var_143);
            // cell_coords[dim] = remainder                                                       <L 680>
            wp::assign_inplace(var_63, var_122, var_143);
        }
        else {
            // cell_coords[dim] = wp.clamp(                                                       <L 682>
            // cell_coords[dim], 0, s_cells_per_dimension[dim] - 1                                <L 683>
            var_144 = wp::extract(var_63, var_122);
            var_146 = wp::extract(var_34, var_122);
            var_148 = wp::sub(var_146, var_147);
            var_149 = wp::clamp(var_144, var_145, var_148);
            // cell_coords[dim] = wp.clamp(                                                       <L 682>
            wp::assign_inplace(var_63, var_122, var_149);
        }
        var_150 = wp::where(var_139, var_142, var_120);
        var_151 = wp::where(var_139, var_143, var_121);
        // atom_to_cell_mapping[atom_idx] = cell_coords                                           <L 686>
        wp::array_store(var_atom_to_cell_mapping, var_0, var_63);
        // linear_cell_index = (                                                                  <L 687>
        // s_cell_offset                                                                          <L 688>
        // + cell_coords[0]                                                                       <L 689>
        var_153 = wp::extract(var_63, var_152);
        var_154 = wp::add(var_30, var_153);
        // + s_cells_per_dimension[0]                                                             <L 690>
        var_156 = wp::extract(var_34, var_155);
        // * (cell_coords[1] + s_cells_per_dimension[1] * cell_coords[2])                         <L 691>
        var_158 = wp::extract(var_63, var_157);
        var_160 = wp::extract(var_34, var_159);
        var_162 = wp::extract(var_63, var_161);
        var_163 = wp::mul(var_160, var_162);
        var_164 = wp::add(var_158, var_163);
        var_165 = wp::mul(var_156, var_164);
        var_166 = wp::add(var_154, var_165);
        // position_in_cell = wp.atomic_add(atoms_per_cell_count, linear_cell_index, 1)           <L 693>
        var_168 = wp::atomic_add(var_atoms_per_cell_count, var_166, var_167);
        // final_list_index = cell_atom_start_indices[linear_cell_index] + position_in_cell       <L 694>
        var_169 = wp::address(var_cell_atom_start_indices, var_166);
        var_172 = wp::load(var_169, var_cell_atom_start_indices, var_171);
        var_170 = wp::add(var_172, var_168);
        // cell_atom_list[final_list_index] = atom_idx                                            <L 695>
        wp::array_store(var_cell_atom_list, var_170, var_0);
    }
}



extern "C" __global__ void _reset_target_row_lookup_78f27423_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::int32> var_target_row_lookup)
{
    

    for (size_t _idx = static_cast<size_t>(blockDim.x) * static_cast<size_t>(blockIdx.x) + static_cast<size_t>(threadIdx.x);
         _idx < dim.size;
         _idx += static_cast<size_t>(blockDim.x) * static_cast<size_t>(gridDim.x))
    {
            // reset shared memory allocator
        

        //---------
        // primal vars
        wp::int32 var_0;
        const wp::int32 var_1 = -1;
        //---------
        // forward
        // def _reset_target_row_lookup(target_row_lookup: wp.array(dtype=wp.int32)) -> None:       <L 720>
        // atom_idx = wp.tid()                                                                    <L 742>
        var_0 = builtin_tid1d();
        // target_row_lookup[atom_idx] = -1                                                       <L 743>
        wp::array_store(var_target_row_lookup, var_0, var_1);
    }
}



extern "C" __global__ void _build_cell_to_system_map_95e9862b_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::int32> var_cell_offsets,
    wp::array_t<wp::int32> var_cells_per_system,
    wp::array_t<wp::int32> var_cell_to_system)
{
    

    for (size_t _idx = static_cast<size_t>(blockDim.x) * static_cast<size_t>(blockIdx.x) + static_cast<size_t>(threadIdx.x);
         _idx < dim.size;
         _idx += static_cast<size_t>(blockDim.x) * static_cast<size_t>(gridDim.x))
    {
            // reset shared memory allocator
        

        //---------
        // primal vars
        wp::int32 var_0;
        wp::int32* var_1;
        wp::int32 var_2;
        const wp::int32 var_3 = 1;
        wp::int32 var_4;
        wp::int32* var_5;
        wp::int32 var_6;
        const wp::int32 var_7 = 1;
        wp::int32 var_8;
        wp::range_t var_9;
        wp::int32 var_10;
        wp::int32 var_11;
        //---------
        // forward
        // def _build_cell_to_system_map(                                                         <L 2168>
        // system_idx = wp.tid()                                                                  <L 2198>
        var_0 = builtin_tid1d();
        // offset = cell_offsets[system_idx]                                                      <L 2199>
        var_1 = wp::address(var_cell_offsets, var_0);
        var_4 = wp::load(var_1, var_cell_offsets, var_3);
        var_2 = wp::copy(var_4);
        // count = cells_per_system[system_idx]                                                   <L 2200>
        var_5 = wp::address(var_cells_per_system, var_0);
        var_8 = wp::load(var_5, var_cells_per_system, var_7);
        var_6 = wp::copy(var_8);
        // for cell_idx in range(count):                                                          <L 2201>
        var_9 = wp::range(var_6);
        start_for_0:;
            if (iter_cmp(var_9) == 0) goto end_for_0;
            var_10 = wp::iter_next(var_9);
            // cell_to_system[offset + cell_idx] = system_idx                                     <L 2202>
            var_11 = wp::add(var_2, var_10);
            wp::array_store(var_cell_to_system, var_11, var_0);
            goto start_for_0;
        end_for_0:;
    }
}



extern "C" __global__ void _batch_cell_list_count_atoms_per_bin__f64_bfe43c0c_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::vec_t<3, wp::float64>> var_positions,
    wp::array_t<wp::mat_t<3, 3, wp::float64>> var_cell,
    wp::array_t<bool> var_pbc_single,
    wp::array_t<bool> var_pbc_batch,
    wp::array_t<wp::int32> var_batch_idx,
    wp::array_t<wp::int32> var_cells_per_dimension_single,
    wp::array_t<wp::vec_t<3, wp::int32>> var_cells_per_dimension_batch,
    wp::array_t<wp::int32> var_cell_offsets,
    wp::array_t<wp::int32> var_atoms_per_cell_count,
    wp::array_t<wp::vec_t<3, wp::int32>> var_atom_periodic_shifts)
{
    

    for (size_t _idx = static_cast<size_t>(blockDim.x) * static_cast<size_t>(blockIdx.x) + static_cast<size_t>(threadIdx.x);
         _idx < dim.size;
         _idx += static_cast<size_t>(blockDim.x) * static_cast<size_t>(gridDim.x))
    {
            // reset shared memory allocator
        

        //---------
        // primal vars
        wp::int32 var_0;
        const wp::int32 var_1 = 0;
        wp::int32 var_2;
        const wp::int32 var_3 = 0;
        wp::int32 var_4;
        const wp::int32 var_5 = 0;
        const wp::int32 var_6 = 0;
        const wp::int32 var_7 = 0;
        wp::vec_t<3, wp::int32> var_8;
        const bool var_9 = false;
        bool var_10;
        const bool var_11 = false;
        bool var_12;
        const bool var_13 = false;
        bool var_14;
        wp::vec_t<3, wp::float64>* var_15;
        wp::vec_t<3, wp::float64> var_16;
        const wp::int32 var_17 = 1;
        wp::vec_t<3, wp::float64> var_18;
        const bool var_19 = true;
        wp::int32* var_20;
        wp::int32 var_21;
        const wp::int32 var_22 = 1;
        wp::int32 var_23;
        wp::int32* var_24;
        wp::int32 var_25;
        const wp::int32 var_26 = 1;
        wp::int32 var_27;
        wp::vec_t<3, wp::int32>* var_28;
        wp::vec_t<3, wp::int32> var_29;
        const wp::int32 var_30 = 1;
        wp::vec_t<3, wp::int32> var_31;
        const wp::int32 var_32 = 0;
        bool* var_33;
        bool var_34;
        const wp::int32 var_35 = 2;
        bool var_36;
        const wp::int32 var_37 = 1;
        bool* var_38;
        bool var_39;
        const wp::int32 var_40 = 2;
        bool var_41;
        const wp::int32 var_42 = 2;
        bool* var_43;
        bool var_44;
        const wp::int32 var_45 = 2;
        bool var_46;
        wp::vec_t<3, wp::float64>* var_47;
        wp::mat_t<3, 3, wp::float64>* var_48;
        wp::mat_t<3, 3, wp::float64> var_49;
        const wp::int32 var_50 = 1;
        wp::mat_t<3, 3, wp::float64> var_51;
        wp::vec_t<3, wp::float64> var_52;
        const wp::int32 var_53 = 1;
        wp::vec_t<3, wp::float64> var_54;
        const wp::int32 var_55 = 0;
        const wp::int32 var_56 = 0;
        const wp::int32 var_57 = 0;
        wp::vec_t<3, wp::int32> var_58;
        const wp::int32 var_59 = 0;
        wp::float64 var_60;
        wp::float64 var_61;
        wp::int32 var_62;
        wp::float64 var_63;
        wp::float64 var_64;
        wp::float64 var_65;
        wp::int32 var_66;
        bool var_67;
        const wp::int32 var_68 = 0;
        bool var_69;
        bool var_70;
        const wp::int32 var_71 = 1;
        bool var_72;
        bool var_73;
        bool var_74;
        bool var_75;
        bool var_76;
        wp::int32 var_77;
        wp::int32 var_78;
        wp::int32 var_79;
        wp::int32 var_80;
        wp::vec_t<3, wp::int32>* var_81;
        const wp::int32 var_82 = 0;
        wp::vec_t<3, wp::int32>* var_83;
        wp::int32 var_84;
        const wp::int32 var_85 = 0;
        wp::int32 var_86;
        const wp::int32 var_87 = 1;
        wp::int32 var_88;
        wp::int32 var_89;
        const wp::int32 var_90 = 1;
        wp::float64 var_91;
        wp::float64 var_92;
        wp::int32 var_93;
        wp::float64 var_94;
        wp::float64 var_95;
        wp::float64 var_96;
        wp::int32 var_97;
        bool var_98;
        const wp::int32 var_99 = 0;
        bool var_100;
        bool var_101;
        const wp::int32 var_102 = 1;
        bool var_103;
        bool var_104;
        bool var_105;
        bool var_106;
        bool var_107;
        wp::int32 var_108;
        wp::int32 var_109;
        wp::int32 var_110;
        wp::int32 var_111;
        wp::vec_t<3, wp::int32>* var_112;
        const wp::int32 var_113 = 0;
        wp::vec_t<3, wp::int32>* var_114;
        wp::int32 var_115;
        const wp::int32 var_116 = 0;
        wp::int32 var_117;
        const wp::int32 var_118 = 1;
        wp::int32 var_119;
        wp::int32 var_120;
        wp::int32 var_121;
        wp::int32 var_122;
        const wp::int32 var_123 = 2;
        wp::float64 var_124;
        wp::float64 var_125;
        wp::int32 var_126;
        wp::float64 var_127;
        wp::float64 var_128;
        wp::float64 var_129;
        wp::int32 var_130;
        bool var_131;
        const wp::int32 var_132 = 0;
        bool var_133;
        bool var_134;
        const wp::int32 var_135 = 1;
        bool var_136;
        bool var_137;
        bool var_138;
        bool var_139;
        bool var_140;
        wp::int32 var_141;
        wp::int32 var_142;
        wp::int32 var_143;
        wp::int32 var_144;
        wp::vec_t<3, wp::int32>* var_145;
        const wp::int32 var_146 = 0;
        wp::vec_t<3, wp::int32>* var_147;
        wp::int32 var_148;
        const wp::int32 var_149 = 0;
        wp::int32 var_150;
        const wp::int32 var_151 = 1;
        wp::int32 var_152;
        wp::int32 var_153;
        wp::int32 var_154;
        wp::int32 var_155;
        const wp::int32 var_156 = 0;
        wp::int32 var_157;
        wp::int32 var_158;
        const wp::int32 var_159 = 0;
        wp::int32 var_160;
        const wp::int32 var_161 = 1;
        wp::int32 var_162;
        const wp::int32 var_163 = 1;
        wp::int32 var_164;
        const wp::int32 var_165 = 2;
        wp::int32 var_166;
        wp::int32 var_167;
        wp::int32 var_168;
        wp::int32 var_169;
        wp::int32 var_170;
        const wp::int32 var_171 = 1;
        wp::int32 var_172;
        //---------
        // forward
        // def _kernel(                                                                           <L 434>
        // atom_idx = wp.tid()                                                                    <L 487>
        var_0 = builtin_tid1d();
        // system_idx = wp.int32(0)                                                               <L 488>
        var_2 = wp::int32(var_1);
        // s_cell_offset = wp.int32(0)                                                            <L 489>
        var_4 = wp::int32(var_3);
        // s_cells_per_dimension = wp.vec3i(0, 0, 0)                                              <L 490>
        var_8 = wp::vec_t<3, wp::int32>(var_5, var_6, var_7);
        // pbc_x = wp.bool(False)                                                                 <L 491>
        var_10 = bool(var_9);
        // pbc_y = wp.bool(False)                                                                 <L 492>
        var_12 = bool(var_11);
        // pbc_z = wp.bool(False)                                                                 <L 493>
        var_14 = bool(var_13);
        // fractional_position = positions[atom_idx]                                              <L 494>
        var_15 = wp::address(var_positions, var_0);
        var_18 = wp::load(var_15, var_positions, var_17);
        var_16 = wp::copy(var_18);
        // if BATCHED:                                                                            <L 495>
        // system_idx = batch_idx[atom_idx]                                                       <L 496>
        var_20 = wp::address(var_batch_idx, var_0);
        var_23 = wp::load(var_20, var_batch_idx, var_22);
        var_21 = wp::copy(var_23);
        // s_cell_offset = cell_offsets[system_idx]                                               <L 497>
        var_24 = wp::address(var_cell_offsets, var_21);
        var_27 = wp::load(var_24, var_cell_offsets, var_26);
        var_25 = wp::copy(var_27);
        // s_cells_per_dimension = cells_per_dimension_batch[system_idx]                          <L 498>
        var_28 = wp::address(var_cells_per_dimension_batch, var_21);
        var_31 = wp::load(var_28, var_cells_per_dimension_batch, var_30);
        var_29 = wp::copy(var_31);
        // pbc_x = pbc_batch[system_idx, 0]                                                       <L 499>
        var_33 = wp::address(var_pbc_batch, var_21, var_32);
        var_36 = wp::load(var_33, var_pbc_batch, var_35);
        var_34 = wp::copy(var_36);
        // pbc_y = pbc_batch[system_idx, 1]                                                       <L 500>
        var_38 = wp::address(var_pbc_batch, var_21, var_37);
        var_41 = wp::load(var_38, var_pbc_batch, var_40);
        var_39 = wp::copy(var_41);
        // pbc_z = pbc_batch[system_idx, 2]                                                       <L 501>
        var_43 = wp::address(var_pbc_batch, var_21, var_42);
        var_46 = wp::load(var_43, var_pbc_batch, var_45);
        var_44 = wp::copy(var_46);
        // fractional_position = positions[atom_idx] * wp.inverse(cell[system_idx])               <L 502>
        var_47 = wp::address(var_positions, var_0);
        var_48 = wp::address(var_cell, var_21);
        var_51 = wp::load(var_48, var_cell, var_50);
        var_49 = wp::inverse(var_51);
        var_54 = wp::load(var_47, var_positions, var_53);
        var_52 = wp::mul(var_54, var_49);
        // cell_coords = wp.vec3i(0, 0, 0)                                                        <L 516>
        var_58 = wp::vec_t<3, wp::int32>(var_55, var_56, var_57);
        // for dim in range(3):                                                                   <L 517>
        // cell_coords[dim] = wp.int32(                                                           <L 518>
        // wp.floor(                                                                              <L 519>
        // fractional_position[dim]                                                               <L 520>
        var_60 = wp::extract(var_52, var_59);
        // * type(fractional_position[dim])(s_cells_per_dimension[dim])                           <L 521>
        var_61 = wp::extract(var_52, var_59);
        var_62 = wp::extract(var_29, var_59);
        var_63 = wp::float64(var_62);
        var_64 = wp::mul(var_60, var_63);
        var_65 = wp::floor(var_64);
        var_66 = wp::int32(var_65);
        // cell_coords[dim] = wp.int32(                                                           <L 518>
        wp::assign_inplace(var_58, var_59, var_66);
        // pbc_dim = pbc_z                                                                        <L 524>
        var_67 = wp::copy(var_44);
        // if dim == 0:                                                                           <L 525>
        var_69 = (var_59 == var_68);
        if (var_69) {
            // pbc_dim = pbc_x                                                                    <L 526>
            var_70 = wp::copy(var_34);
        }
        else {
            // elif dim == 1:                                                                     <L 527>
            var_72 = (var_59 == var_71);
            if (var_72) {
                // pbc_dim = pbc_y                                                                <L 528>
                var_73 = wp::copy(var_39);
            }
            var_74 = wp::where(var_72, var_73, var_67);
        }
        var_75 = wp::where(var_69, var_70, var_74);
        // if pbc_dim:                                                                            <L 529>
        var_76 = wp::copy(var_75);
        if (var_76) {
            // quotient, remainder = wpdivmod(                                                    <L 530>
            // cell_coords[dim], s_cells_per_dimension[dim]                                       <L 531>
            var_77 = wp::extract(var_58, var_59);
            var_78 = wp::extract(var_29, var_59);
            wpdivmod_0(var_77, var_78, var_79, var_80);
            // atom_periodic_shifts[atom_idx][dim] = quotient                                     <L 533>
            var_81 = &(wp::index(var_atom_periodic_shifts, var_0));
            wp::store(&(wp::index(var_atom_periodic_shifts, var_0).component_ref(var_59)), var_79);
            // cell_coords[dim] = remainder                                                       <L 534>
            wp::assign_inplace(var_58, var_59, var_80);
        }
        else {
            // atom_periodic_shifts[atom_idx][dim] = 0                                            <L 536>
            var_83 = &(wp::index(var_atom_periodic_shifts, var_0));
            wp::store(&(wp::index(var_atom_periodic_shifts, var_0).component_ref(var_59)), var_82);
            // cell_coords[dim] = wp.clamp(                                                       <L 537>
            // cell_coords[dim], 0, s_cells_per_dimension[dim] - 1                                <L 538>
            var_84 = wp::extract(var_58, var_59);
            var_86 = wp::extract(var_29, var_59);
            var_88 = wp::sub(var_86, var_87);
            var_89 = wp::clamp(var_84, var_85, var_88);
            // cell_coords[dim] = wp.clamp(                                                       <L 537>
            wp::assign_inplace(var_58, var_59, var_89);
        }
        // cell_coords[dim] = wp.int32(                                                           <L 518>
        // wp.floor(                                                                              <L 519>
        // fractional_position[dim]                                                               <L 520>
        var_91 = wp::extract(var_52, var_90);
        // * type(fractional_position[dim])(s_cells_per_dimension[dim])                           <L 521>
        var_92 = wp::extract(var_52, var_90);
        var_93 = wp::extract(var_29, var_90);
        var_94 = wp::float64(var_93);
        var_95 = wp::mul(var_91, var_94);
        var_96 = wp::floor(var_95);
        var_97 = wp::int32(var_96);
        // cell_coords[dim] = wp.int32(                                                           <L 518>
        wp::assign_inplace(var_58, var_90, var_97);
        // pbc_dim = pbc_z                                                                        <L 524>
        var_98 = wp::copy(var_44);
        // if dim == 0:                                                                           <L 525>
        var_100 = (var_90 == var_99);
        if (var_100) {
            // pbc_dim = pbc_x                                                                    <L 526>
            var_101 = wp::copy(var_34);
        }
        else {
            // elif dim == 1:                                                                     <L 527>
            var_103 = (var_90 == var_102);
            if (var_103) {
                // pbc_dim = pbc_y                                                                <L 528>
                var_104 = wp::copy(var_39);
            }
            var_105 = wp::where(var_103, var_104, var_98);
        }
        var_106 = wp::where(var_100, var_101, var_105);
        // if pbc_dim:                                                                            <L 529>
        var_107 = wp::copy(var_106);
        if (var_107) {
            // quotient, remainder = wpdivmod(                                                    <L 530>
            // cell_coords[dim], s_cells_per_dimension[dim]                                       <L 531>
            var_108 = wp::extract(var_58, var_90);
            var_109 = wp::extract(var_29, var_90);
            wpdivmod_0(var_108, var_109, var_110, var_111);
            // atom_periodic_shifts[atom_idx][dim] = quotient                                     <L 533>
            var_112 = &(wp::index(var_atom_periodic_shifts, var_0));
            wp::store(&(wp::index(var_atom_periodic_shifts, var_0).component_ref(var_90)), var_110);
            // cell_coords[dim] = remainder                                                       <L 534>
            wp::assign_inplace(var_58, var_90, var_111);
        }
        else {
            // atom_periodic_shifts[atom_idx][dim] = 0                                            <L 536>
            var_114 = &(wp::index(var_atom_periodic_shifts, var_0));
            wp::store(&(wp::index(var_atom_periodic_shifts, var_0).component_ref(var_90)), var_113);
            // cell_coords[dim] = wp.clamp(                                                       <L 537>
            // cell_coords[dim], 0, s_cells_per_dimension[dim] - 1                                <L 538>
            var_115 = wp::extract(var_58, var_90);
            var_117 = wp::extract(var_29, var_90);
            var_119 = wp::sub(var_117, var_118);
            var_120 = wp::clamp(var_115, var_116, var_119);
            // cell_coords[dim] = wp.clamp(                                                       <L 537>
            wp::assign_inplace(var_58, var_90, var_120);
        }
        var_121 = wp::where(var_107, var_110, var_79);
        var_122 = wp::where(var_107, var_111, var_80);
        // cell_coords[dim] = wp.int32(                                                           <L 518>
        // wp.floor(                                                                              <L 519>
        // fractional_position[dim]                                                               <L 520>
        var_124 = wp::extract(var_52, var_123);
        // * type(fractional_position[dim])(s_cells_per_dimension[dim])                           <L 521>
        var_125 = wp::extract(var_52, var_123);
        var_126 = wp::extract(var_29, var_123);
        var_127 = wp::float64(var_126);
        var_128 = wp::mul(var_124, var_127);
        var_129 = wp::floor(var_128);
        var_130 = wp::int32(var_129);
        // cell_coords[dim] = wp.int32(                                                           <L 518>
        wp::assign_inplace(var_58, var_123, var_130);
        // pbc_dim = pbc_z                                                                        <L 524>
        var_131 = wp::copy(var_44);
        // if dim == 0:                                                                           <L 525>
        var_133 = (var_123 == var_132);
        if (var_133) {
            // pbc_dim = pbc_x                                                                    <L 526>
            var_134 = wp::copy(var_34);
        }
        else {
            // elif dim == 1:                                                                     <L 527>
            var_136 = (var_123 == var_135);
            if (var_136) {
                // pbc_dim = pbc_y                                                                <L 528>
                var_137 = wp::copy(var_39);
            }
            var_138 = wp::where(var_136, var_137, var_131);
        }
        var_139 = wp::where(var_133, var_134, var_138);
        // if pbc_dim:                                                                            <L 529>
        var_140 = wp::copy(var_139);
        if (var_140) {
            // quotient, remainder = wpdivmod(                                                    <L 530>
            // cell_coords[dim], s_cells_per_dimension[dim]                                       <L 531>
            var_141 = wp::extract(var_58, var_123);
            var_142 = wp::extract(var_29, var_123);
            wpdivmod_0(var_141, var_142, var_143, var_144);
            // atom_periodic_shifts[atom_idx][dim] = quotient                                     <L 533>
            var_145 = &(wp::index(var_atom_periodic_shifts, var_0));
            wp::store(&(wp::index(var_atom_periodic_shifts, var_0).component_ref(var_123)), var_143);
            // cell_coords[dim] = remainder                                                       <L 534>
            wp::assign_inplace(var_58, var_123, var_144);
        }
        else {
            // atom_periodic_shifts[atom_idx][dim] = 0                                            <L 536>
            var_147 = &(wp::index(var_atom_periodic_shifts, var_0));
            wp::store(&(wp::index(var_atom_periodic_shifts, var_0).component_ref(var_123)), var_146);
            // cell_coords[dim] = wp.clamp(                                                       <L 537>
            // cell_coords[dim], 0, s_cells_per_dimension[dim] - 1                                <L 538>
            var_148 = wp::extract(var_58, var_123);
            var_150 = wp::extract(var_29, var_123);
            var_152 = wp::sub(var_150, var_151);
            var_153 = wp::clamp(var_148, var_149, var_152);
            // cell_coords[dim] = wp.clamp(                                                       <L 537>
            wp::assign_inplace(var_58, var_123, var_153);
        }
        var_154 = wp::where(var_140, var_143, var_121);
        var_155 = wp::where(var_140, var_144, var_122);
        // linear_cell_index = (                                                                  <L 541>
        // s_cell_offset                                                                          <L 542>
        // + cell_coords[0]                                                                       <L 543>
        var_157 = wp::extract(var_58, var_156);
        var_158 = wp::add(var_25, var_157);
        // + s_cells_per_dimension[0]                                                             <L 544>
        var_160 = wp::extract(var_29, var_159);
        // * (cell_coords[1] + s_cells_per_dimension[1] * cell_coords[2])                         <L 545>
        var_162 = wp::extract(var_58, var_161);
        var_164 = wp::extract(var_29, var_163);
        var_166 = wp::extract(var_58, var_165);
        var_167 = wp::mul(var_164, var_166);
        var_168 = wp::add(var_162, var_167);
        var_169 = wp::mul(var_160, var_168);
        var_170 = wp::add(var_158, var_169);
        // wp.atomic_add(atoms_per_cell_count, linear_cell_index, 1)                              <L 547>
        var_172 = wp::atomic_add(var_atoms_per_cell_count, var_170, var_171);
    }
}



extern "C" __global__ void _fill_target_row_lookup_e46a257f_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::int32> var_target_indices,
    wp::array_t<wp::int32> var_target_row_lookup)
{
    

    for (size_t _idx = static_cast<size_t>(blockDim.x) * static_cast<size_t>(blockIdx.x) + static_cast<size_t>(threadIdx.x);
         _idx < dim.size;
         _idx += static_cast<size_t>(blockDim.x) * static_cast<size_t>(gridDim.x))
    {
            // reset shared memory allocator
        

        //---------
        // primal vars
        wp::int32 var_0;
        wp::int32* var_1;
        const wp::int32 var_2 = 1;
        wp::int32 var_3;
        //---------
        // forward
        // def _fill_target_row_lookup(                                                           <L 747>
        // row = wp.tid()                                                                         <L 774>
        var_0 = builtin_tid1d();
        // target_row_lookup[target_indices[row]] = row                                           <L 775>
        var_1 = wp::address(var_target_indices, var_0);
        var_3 = wp::load(var_1, var_target_indices, var_2);
        wp::array_store(var_target_row_lookup, var_3, var_0);
    }
}

