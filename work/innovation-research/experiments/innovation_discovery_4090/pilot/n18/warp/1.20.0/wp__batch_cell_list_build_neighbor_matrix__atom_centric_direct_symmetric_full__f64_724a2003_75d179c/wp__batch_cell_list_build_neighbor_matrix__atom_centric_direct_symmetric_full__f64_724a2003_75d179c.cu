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


// /PROJECT_ROOT/work/innovation-torchsim-venv/lib/python3.12/site-packages/nvalchemiops/neighbors/cell_list/kernels.py:793
static CUDA_CALLABLE void _make_store_neighbor_fn__locals___store_neighbor_0(
    wp::int32 var_output_row,
    wp::int32 var_output_slot,
    wp::int32 var_atom_idx,
    wp::int32 var_neighbor_atom_idx,
    wp::vec_t<3, wp::int32> var_shift,
    wp::vec_t<3, wp::float64> var_dr,
    wp::float64 var_distance_sq,
    wp::array_t<wp::int32> var_neighbor_matrix,
    wp::array_t<wp::vec_t<3, wp::int32>> var_neighbor_matrix_shifts,
    wp::array_t<wp::vec_t<3, wp::float64>> var_neighbor_vectors,
    wp::array_t<wp::float64> var_neighbor_distances,
    wp::array_t<wp::float64> var_pair_params,
    wp::array_t<wp::float64> var_pair_energies,
    wp::array_t<wp::vec_t<3, wp::float64>> var_pair_forces)
{
    //---------
    // primal vars
    const bool var_0 = false;
    bool var_1;
    const bool var_2 = false;
    const bool var_3 = false;
    wp::float64 var_4;
    //---------
    // forward
    // def _store_neighbor(                                                                   <L 794>
    // neighbor_matrix[output_row, output_slot] = neighbor_atom_idx                           <L 853>
    wp::array_store(var_neighbor_matrix, var_output_row, var_output_slot, var_neighbor_atom_idx);
    // neighbor_matrix_shifts[output_row, output_slot] = shift                                <L 854>
    wp::array_store(var_neighbor_matrix_shifts, var_output_row, var_output_slot, var_shift);
    // if RETURN_VECTORS:                                                                     <L 855>
    // if RETURN_DISTANCES or HAS_PAIR_FN:                                                    <L 857>
    var_1 = var_2;
    if (!var_1) {
        var_1 = var_1 || var_3;
    }
    if (var_1) {
        // distance = wp.sqrt(distance_sq)                                                    <L 858>
        var_4 = wp::sqrt(var_distance_sq);
        // if RETURN_DISTANCES:                                                               <L 859>
        // if HAS_PAIR_FN:                                                                    <L 861>
    }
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


// /PROJECT_ROOT/work/innovation-torchsim-venv/lib/python3.12/site-packages/nvalchemiops/neighbors/cell_list/kernels.py:793
static CUDA_CALLABLE void adj__make_store_neighbor_fn__locals___store_neighbor_0(
    wp::int32 var_output_row,
    wp::int32 var_output_slot,
    wp::int32 var_atom_idx,
    wp::int32 var_neighbor_atom_idx,
    wp::vec_t<3, wp::int32> var_shift,
    wp::vec_t<3, wp::float64> var_dr,
    wp::float64 var_distance_sq,
    wp::array_t<wp::int32> var_neighbor_matrix,
    wp::array_t<wp::vec_t<3, wp::int32>> var_neighbor_matrix_shifts,
    wp::array_t<wp::vec_t<3, wp::float64>> var_neighbor_vectors,
    wp::array_t<wp::float64> var_neighbor_distances,
    wp::array_t<wp::float64> var_pair_params,
    wp::array_t<wp::float64> var_pair_energies,
    wp::array_t<wp::vec_t<3, wp::float64>> var_pair_forces,
    wp::int32 & adj_output_row,
    wp::int32 & adj_output_slot,
    wp::int32 & adj_atom_idx,
    wp::int32 & adj_neighbor_atom_idx,
    wp::vec_t<3, wp::int32> & adj_shift,
    wp::vec_t<3, wp::float64> & adj_dr,
    wp::float64 & adj_distance_sq,
    wp::array_t<wp::int32> & adj_neighbor_matrix,
    wp::array_t<wp::vec_t<3, wp::int32>> & adj_neighbor_matrix_shifts,
    wp::array_t<wp::vec_t<3, wp::float64>> & adj_neighbor_vectors,
    wp::array_t<wp::float64> & adj_neighbor_distances,
    wp::array_t<wp::float64> & adj_pair_params,
    wp::array_t<wp::float64> & adj_pair_energies,
    wp::array_t<wp::vec_t<3, wp::float64>> & adj_pair_forces)
{
	// reverse mode disabled (no backward-enabled kernel depends on this function)
}



extern "C" __global__ void _batch_cell_list_build_neighbor_matrix__atom_centric_direct_symmetric_full__f64_1580369b_cuda_kernel_forward(
    wp::launch_bounds_t<1> dim,
    wp::array_t<wp::vec_t<3, wp::float64>> var_positions,
    wp::array_t<wp::vec_t<3, wp::int32>> var_atom_periodic_shifts,
    wp::array_t<wp::vec_t<3, wp::float64>> var_sorted_positions,
    wp::array_t<wp::vec_t<3, wp::int32>> var_sorted_atom_periodic_shifts,
    wp::array_t<wp::mat_t<3, 3, wp::float64>> var_cell,
    wp::array_t<bool> var_pbc_single,
    wp::array_t<bool> var_pbc_batch,
    wp::array_t<wp::int32> var_batch_idx,
    wp::float64 var_cutoff,
    wp::array_t<wp::int32> var_cells_per_dimension_single,
    wp::array_t<wp::vec_t<3, wp::int32>> var_cells_per_dimension_batch,
    wp::array_t<wp::int32> var_neighbor_search_radius_single,
    wp::array_t<wp::vec_t<3, wp::int32>> var_neighbor_search_radius_batch,
    wp::array_t<wp::vec_t<3, wp::int32>> var_atom_to_cell_mapping,
    wp::array_t<wp::int32> var_atoms_per_cell_count,
    wp::array_t<wp::int32> var_cell_atom_start_indices,
    wp::array_t<wp::int32> var_cell_atom_list,
    wp::array_t<wp::int32> var_cell_offsets,
    wp::array_t<wp::int32> var_target_indices,
    wp::array_t<wp::int32> var_neighbor_matrix,
    wp::array_t<wp::vec_t<3, wp::int32>> var_neighbor_matrix_shifts,
    wp::array_t<wp::int32> var_num_neighbors,
    wp::array_t<wp::vec_t<3, wp::float64>> var_neighbor_vectors,
    wp::array_t<wp::float64> var_neighbor_distances,
    wp::array_t<wp::float64> var_pair_params,
    wp::array_t<wp::float64> var_pair_energies,
    wp::array_t<wp::vec_t<3, wp::float64>> var_pair_forces,
    wp::array_t<bool> var_rebuild_flags)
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
        const bool var_5 = false;
        const bool var_6 = true;
        wp::shape_t* var_7;
        const wp::int32 var_8 = 0;
        wp::int32 var_9;
        wp::shape_t var_10;
        bool var_11;
        wp::int32 var_12;
        wp::int32 var_13;
        const wp::int32 var_14 = 0;
        wp::int32 var_15;
        const bool var_16 = true;
        wp::int32* var_17;
        wp::int32 var_18;
        const wp::int32 var_19 = 1;
        wp::int32 var_20;
        bool var_21;
        const bool var_22 = false;
        bool* var_23;
        bool var_24;
        const wp::int32 var_25 = 1;
        bool var_26;
        wp::vec_t<3, wp::float64>* var_27;
        wp::vec_t<3, wp::float64> var_28;
        const wp::int32 var_29 = 1;
        wp::vec_t<3, wp::float64> var_30;
        wp::vec_t<3, wp::int32>* var_31;
        wp::vec_t<3, wp::int32> var_32;
        const wp::int32 var_33 = 1;
        wp::vec_t<3, wp::int32> var_34;
        bool var_35;
        bool var_36;
        bool var_37;
        wp::vec_t<3, wp::float64>* var_38;
        wp::vec_t<3, wp::float64> var_39;
        const wp::int32 var_40 = 1;
        wp::vec_t<3, wp::float64> var_41;
        wp::vec_t<3, wp::int32>* var_42;
        wp::vec_t<3, wp::int32> var_43;
        const wp::int32 var_44 = 1;
        wp::vec_t<3, wp::int32> var_45;
        wp::vec_t<3, wp::float64> var_46;
        wp::vec_t<3, wp::int32> var_47;
        wp::vec_t<3, wp::int32>* var_48;
        wp::vec_t<3, wp::int32> var_49;
        const wp::int32 var_50 = 1;
        wp::vec_t<3, wp::int32> var_51;
        wp::float64 var_52;
        wp::shape_t* var_53;
        const wp::int32 var_54 = 1;
        wp::int32 var_55;
        wp::shape_t var_56;
        wp::mat_t<3, 3, wp::float64>* var_57;
        wp::mat_t<3, 3, wp::float64> var_58;
        const wp::int32 var_59 = 1;
        wp::mat_t<3, 3, wp::float64> var_60;
        wp::mat_t<3, 3, wp::float64> var_61;
        const wp::int32 var_62 = 0;
        wp::int32 var_63;
        const wp::int32 var_64 = 0;
        const wp::int32 var_65 = 0;
        const wp::int32 var_66 = 0;
        wp::vec_t<3, wp::int32> var_67;
        const wp::int32 var_68 = 0;
        const wp::int32 var_69 = 0;
        const wp::int32 var_70 = 0;
        wp::vec_t<3, wp::int32> var_71;
        const bool var_72 = false;
        bool var_73;
        const bool var_74 = false;
        bool var_75;
        const bool var_76 = false;
        bool var_77;
        wp::int32* var_78;
        wp::int32 var_79;
        const wp::int32 var_80 = 1;
        wp::int32 var_81;
        wp::vec_t<3, wp::int32>* var_82;
        wp::vec_t<3, wp::int32> var_83;
        const wp::int32 var_84 = 1;
        wp::vec_t<3, wp::int32> var_85;
        wp::vec_t<3, wp::int32>* var_86;
        wp::vec_t<3, wp::int32> var_87;
        const wp::int32 var_88 = 1;
        wp::vec_t<3, wp::int32> var_89;
        const wp::int32 var_90 = 0;
        bool* var_91;
        bool var_92;
        const wp::int32 var_93 = 2;
        bool var_94;
        const wp::int32 var_95 = 1;
        bool* var_96;
        bool var_97;
        const wp::int32 var_98 = 2;
        bool var_99;
        const wp::int32 var_100 = 2;
        bool* var_101;
        bool var_102;
        const wp::int32 var_103 = 2;
        bool var_104;
        const wp::int32 var_105 = 0;
        wp::int32 var_106;
        const wp::int32 var_107 = 1;
        wp::int32 var_108;
        const wp::int32 var_109 = 2;
        wp::int32 var_110;
        const wp::int32 var_111 = 0;
        wp::int32 var_112;
        bool var_113;
        const bool var_114 = false;
        bool var_115;
        const bool var_116 = true;
        bool var_117;
        const wp::int32 var_118 = 0;
        wp::int32 var_119;
        wp::int32 var_120;
        wp::int32 var_121;
        const wp::int32 var_122 = 0;
        wp::int32 var_123;
        const wp::int32 var_124 = 0;
        wp::int32 var_125;
        const wp::int32 var_126 = 1;
        wp::int32 var_127;
        wp::range_t var_128;
        wp::int32 var_129;
        const wp::int32 var_130 = 1;
        wp::int32 var_131;
        wp::int32 var_132;
        const wp::int32 var_133 = 1;
        wp::int32 var_134;
        const wp::int32 var_135 = 1;
        wp::int32 var_136;
        wp::range_t var_137;
        wp::int32 var_138;
        const wp::int32 var_139 = 2;
        wp::int32 var_140;
        wp::int32 var_141;
        const wp::int32 var_142 = 2;
        wp::int32 var_143;
        const wp::int32 var_144 = 1;
        wp::int32 var_145;
        wp::range_t var_146;
        wp::int32 var_147;
        bool var_148;
        bool var_149;
        const wp::int32 var_150 = 0;
        bool var_151;
        bool var_152;
        const wp::int32 var_153 = 0;
        bool var_154;
        const wp::int32 var_155 = 0;
        bool var_156;
        bool var_157;
        const wp::int32 var_158 = 0;
        bool var_159;
        const wp::int32 var_160 = 0;
        bool var_161;
        const wp::int32 var_162 = 0;
        bool var_163;
        bool var_164;
        const wp::int32 var_165 = 0;
        wp::int32 var_166;
        wp::int32 var_167;
        const wp::int32 var_168 = 1;
        wp::int32 var_169;
        wp::int32 var_170;
        const wp::int32 var_171 = 2;
        wp::int32 var_172;
        wp::int32 var_173;
        bool var_174;
        bool var_175;
        bool var_176;
        const wp::int32 var_177 = 0;
        bool var_178;
        bool var_179;
        bool var_180;
        bool var_181;
        bool var_182;
        const wp::int32 var_183 = 0;
        bool var_184;
        bool var_185;
        bool var_186;
        bool var_187;
        bool var_188;
        const wp::int32 var_189 = 0;
        bool var_190;
        bool var_191;
        wp::int32 var_192;
        wp::int32 var_193;
        wp::int32 var_194;
        wp::int32 var_195;
        wp::int32 var_196;
        wp::int32 var_197;
        wp::int32 var_198;
        wp::int32 var_199;
        wp::int32 var_200;
        wp::int32 var_201;
        wp::int32 var_202;
        wp::int32* var_203;
        wp::int32 var_204;
        const wp::int32 var_205 = 1;
        wp::int32 var_206;
        wp::int32* var_207;
        wp::int32 var_208;
        const wp::int32 var_209 = 1;
        wp::int32 var_210;
        wp::range_t var_211;
        wp::int32 var_212;
        wp::int32 var_213;
        wp::int32* var_214;
        wp::int32 var_215;
        const wp::int32 var_216 = 1;
        wp::int32 var_217;
        wp::vec_t<3, wp::int32>* var_218;
        wp::vec_t<3, wp::int32> var_219;
        const wp::int32 var_220 = 1;
        wp::vec_t<3, wp::int32> var_221;
        wp::vec_t<3, wp::float64>* var_222;
        wp::vec_t<3, wp::float64> var_223;
        const wp::int32 var_224 = 1;
        wp::vec_t<3, wp::float64> var_225;
        bool var_226;
        wp::vec_t<3, wp::int32>* var_227;
        wp::vec_t<3, wp::int32> var_228;
        const wp::int32 var_229 = 1;
        wp::vec_t<3, wp::int32> var_230;
        wp::vec_t<3, wp::float64>* var_231;
        wp::vec_t<3, wp::float64> var_232;
        const wp::int32 var_233 = 1;
        wp::vec_t<3, wp::float64> var_234;
        wp::vec_t<3, wp::int32> var_235;
        wp::vec_t<3, wp::float64> var_236;
        wp::int32 var_237;
        wp::int32 var_238;
        wp::int32 var_239;
        bool var_240;
        const wp::int32 var_241 = 0;
        wp::int32 var_242;
        const wp::int32 var_243 = 0;
        wp::int32 var_244;
        wp::int32 var_245;
        wp::int32 var_246;
        const wp::int32 var_247 = 0;
        wp::int32 var_248;
        bool var_249;
        const wp::int32 var_250 = 1;
        wp::int32 var_251;
        const wp::int32 var_252 = 1;
        wp::int32 var_253;
        wp::int32 var_254;
        wp::int32 var_255;
        const wp::int32 var_256 = 0;
        wp::int32 var_257;
        bool var_258;
        const wp::int32 var_259 = 2;
        wp::int32 var_260;
        const wp::int32 var_261 = 2;
        wp::int32 var_262;
        wp::int32 var_263;
        wp::int32 var_264;
        const wp::int32 var_265 = 0;
        wp::int32 var_266;
        bool var_267;
        const wp::int32 var_268 = 0;
        bool var_269;
        const wp::int32 var_270 = 0;
        bool var_271;
        const wp::int32 var_272 = 0;
        bool var_273;
        bool var_274;
        bool var_275;
        bool var_276;
        bool var_277;
        const wp::int32 var_278 = 0;
        bool var_279;
        const wp::int32 var_280 = 0;
        bool var_281;
        const wp::int32 var_282 = 0;
        bool var_283;
        wp::vec_t<3, wp::float64> var_284;
        wp::float64 var_285;
        wp::float64 var_286;
        wp::float64 var_287;
        wp::vec_t<3, wp::float64> var_288;
        wp::vec_t<3, wp::float64> var_289;
        wp::vec_t<3, wp::float64> var_290;
        wp::vec_t<3, wp::float64> var_291;
        wp::vec_t<3, wp::float64> var_292;
        wp::float64 var_293;
        bool var_294;
        const wp::int32 var_295 = 1;
        wp::int32 var_296;
        bool var_297;
        wp::vec_t<3, wp::int32> var_298;
        const wp::int32 var_299 = 1;
        wp::int32 var_300;
        bool var_301;
        wp::int32 var_302;
        wp::int32 var_303;
        wp::int32 var_304;
        wp::vec_t<3, wp::int32> var_305;
        wp::vec_t<3, wp::float64> var_306;
        bool var_307;
        const wp::int32 var_308 = 1;
        wp::int32 var_309;
        wp::int32 var_310;
        wp::int32 var_311;
        bool var_312;
        //---------
        // forward
        // def _kernel(                                                                           <L 932>
        // row = wp.tid()                                                                         <L 1039>
        var_0 = builtin_tid1d();
        // atom_idx = wp.int32(0)                                                                 <L 1040>
        var_2 = wp::int32(var_1);
        // output_row = wp.int32(0)                                                               <L 1041>
        var_4 = wp::int32(var_3);
        // if PARTIAL:                                                                            <L 1042>
        // elif ATOM_CENTRIC_DIRECT:                                                              <L 1047>
        // if row >= positions.shape[0]:                                                          <L 1048>
        var_7 = &(var_positions.shape);
        var_10 = wp::load(var_7);
        var_9 = wp::extract(var_10, var_8);
        var_11 = (var_0 >= var_9);
        if (var_11) {
            // return                                                                             <L 1049>
            continue;
        }
        // atom_idx = row                                                                         <L 1050>
        var_12 = wp::copy(var_0);
        // output_row = atom_idx                                                                  <L 1051>
        var_13 = wp::copy(var_12);
        // system_idx = wp.int32(0)                                                               <L 1060>
        var_15 = wp::int32(var_14);
        // if BATCHED:                                                                            <L 1061>
        // system_idx = batch_idx[atom_idx]                                                       <L 1062>
        var_17 = wp::address(var_batch_idx, var_12);
        var_20 = wp::load(var_17, var_batch_idx, var_19);
        var_18 = wp::copy(var_20);
        // if SELECTIVE and not rebuild_flags[system_idx]:                                        <L 1063>
        var_21 = var_22;
        if (var_21) {
            var_23 = wp::address(var_rebuild_flags, var_18);
            var_26 = wp::load(var_23, var_rebuild_flags, var_25);
            var_24 = wp::unot(var_26);
            var_21 = var_21 && var_24;
        }
        if (var_21) {
            // return                                                                             <L 1064>
            continue;
        }
        // central_atom_position = positions[atom_idx]                                            <L 1069>
        var_27 = wp::address(var_positions, var_12);
        var_30 = wp::load(var_27, var_positions, var_29);
        var_28 = wp::copy(var_30);
        // central_atom_shift = atom_periodic_shifts[atom_idx]                                    <L 1070>
        var_31 = wp::address(var_atom_periodic_shifts, var_12);
        var_34 = wp::load(var_31, var_atom_periodic_shifts, var_33);
        var_32 = wp::copy(var_34);
        // if not ATOM_CENTRIC_DIRECT and not PARTIAL:                                            <L 1071>
        var_36 = wp::unot(var_6);
        var_35 = var_36;
        if (var_35) {
            var_37 = wp::unot(var_5);
            var_35 = var_35 && var_37;
        }
        if (var_35) {
            // central_atom_position = sorted_positions[row]                                      <L 1072>
            var_38 = wp::address(var_sorted_positions, var_0);
            var_41 = wp::load(var_38, var_sorted_positions, var_40);
            var_39 = wp::copy(var_41);
            // central_atom_shift = sorted_atom_periodic_shifts[row]                              <L 1073>
            var_42 = wp::address(var_sorted_atom_periodic_shifts, var_0);
            var_45 = wp::load(var_42, var_sorted_atom_periodic_shifts, var_44);
            var_43 = wp::copy(var_45);
        }
        var_46 = wp::where(var_35, var_39, var_28);
        var_47 = wp::where(var_35, var_43, var_32);
        // central_atom_cell_coords = atom_to_cell_mapping[atom_idx]                              <L 1074>
        var_48 = wp::address(var_atom_to_cell_mapping, var_12);
        var_51 = wp::load(var_48, var_atom_to_cell_mapping, var_50);
        var_49 = wp::copy(var_51);
        // cutoff_distance_sq = cutoff * cutoff                                                   <L 1076>
        var_52 = wp::mul(var_cutoff, var_cutoff);
        // max_neighbors = neighbor_matrix.shape[1]                                               <L 1077>
        var_53 = &(var_neighbor_matrix.shape);
        var_56 = wp::load(var_53);
        var_55 = wp::extract(var_56, var_54);
        // cell_mat = cell[system_idx]                                                            <L 1079>
        var_57 = wp::address(var_cell, var_18);
        var_60 = wp::load(var_57, var_cell, var_59);
        var_58 = wp::copy(var_60);
        // cell_transpose = wp.transpose(cell_mat)                                                <L 1080>
        var_61 = wp::transpose(var_58);
        // s_cell_offset = wp.int32(0)                                                            <L 1081>
        var_63 = wp::int32(var_62);
        // s_cells_per_dimension = wp.vec3i(0, 0, 0)                                              <L 1082>
        var_67 = wp::vec_t<3, wp::int32>(var_64, var_65, var_66);
        // s_neighbor_search_radius = wp.vec3i(0, 0, 0)                                           <L 1083>
        var_71 = wp::vec_t<3, wp::int32>(var_68, var_69, var_70);
        // pbc_x = wp.bool(False)                                                                 <L 1084>
        var_73 = bool(var_72);
        // pbc_y = wp.bool(False)                                                                 <L 1085>
        var_75 = bool(var_74);
        // pbc_z = wp.bool(False)                                                                 <L 1086>
        var_77 = bool(var_76);
        // if BATCHED:                                                                            <L 1087>
        // s_cell_offset = cell_offsets[system_idx]                                               <L 1088>
        var_78 = wp::address(var_cell_offsets, var_18);
        var_81 = wp::load(var_78, var_cell_offsets, var_80);
        var_79 = wp::copy(var_81);
        // s_cells_per_dimension = cells_per_dimension_batch[system_idx]                          <L 1089>
        var_82 = wp::address(var_cells_per_dimension_batch, var_18);
        var_85 = wp::load(var_82, var_cells_per_dimension_batch, var_84);
        var_83 = wp::copy(var_85);
        // s_neighbor_search_radius = neighbor_search_radius_batch[system_idx]                    <L 1090>
        var_86 = wp::address(var_neighbor_search_radius_batch, var_18);
        var_89 = wp::load(var_86, var_neighbor_search_radius_batch, var_88);
        var_87 = wp::copy(var_89);
        // pbc_x = pbc_batch[system_idx, 0]                                                       <L 1091>
        var_91 = wp::address(var_pbc_batch, var_18, var_90);
        var_94 = wp::load(var_91, var_pbc_batch, var_93);
        var_92 = wp::copy(var_94);
        // pbc_y = pbc_batch[system_idx, 1]                                                       <L 1092>
        var_96 = wp::address(var_pbc_batch, var_18, var_95);
        var_99 = wp::load(var_96, var_pbc_batch, var_98);
        var_97 = wp::copy(var_99);
        // pbc_z = pbc_batch[system_idx, 2]                                                       <L 1093>
        var_101 = wp::address(var_pbc_batch, var_18, var_100);
        var_104 = wp::load(var_101, var_pbc_batch, var_103);
        var_102 = wp::copy(var_104);
        // cpd_x = s_cells_per_dimension[0]                                                       <L 1109>
        var_106 = wp::extract(var_83, var_105);
        // cpd_y = s_cells_per_dimension[1]                                                       <L 1110>
        var_108 = wp::extract(var_83, var_107);
        // cpd_z = s_cells_per_dimension[2]                                                       <L 1111>
        var_110 = wp::extract(var_83, var_109);
        // dx_lo = wp.int32(0)                                                                    <L 1113>
        var_112 = wp::int32(var_111);
        // if not HALF_FILL and not SYMMETRIC_FULL_FILL:                                          <L 1114>
        var_115 = wp::unot(var_114);
        var_113 = var_115;
        if (var_113) {
            var_117 = wp::unot(var_116);
            var_113 = var_113 && var_117;
        }
        if (var_113) {
            // dx_lo = -s_neighbor_search_radius[0]                                               <L 1115>
            var_119 = wp::extract(var_87, var_118);
            var_120 = wp::neg(var_119);
        }
        var_121 = wp::where(var_113, var_120, var_112);
        // n = wp.int32(0)                                                                        <L 1117>
        var_123 = wp::int32(var_122);
        // for dx in range(dx_lo, s_neighbor_search_radius[0] + 1):                               <L 1118>
        var_125 = wp::extract(var_87, var_124);
        var_127 = wp::add(var_125, var_126);
        var_128 = wp::range(var_121, var_127);
        start_for_2:;
            if (iter_cmp(var_128) == 0) goto end_for_2;
            var_129 = wp::iter_next(var_128);
            // for dy in range(                                                                   <L 1119>
            // -s_neighbor_search_radius[1], s_neighbor_search_radius[1] + 1                      <L 1120>
            var_131 = wp::extract(var_87, var_130);
            var_132 = wp::neg(var_131);
            var_134 = wp::extract(var_87, var_133);
            var_136 = wp::add(var_134, var_135);
            var_137 = wp::range(var_132, var_136);
            start_for_4:;
                if (iter_cmp(var_137) == 0) goto end_for_4;
                var_138 = wp::iter_next(var_137);
                // for dz in range(                                                               <L 1122>
                // -s_neighbor_search_radius[2], s_neighbor_search_radius[2] + 1                  <L 1123>
                var_140 = wp::extract(var_87, var_139);
                var_141 = wp::neg(var_140);
                var_143 = wp::extract(var_87, var_142);
                var_145 = wp::add(var_143, var_144);
                var_146 = wp::range(var_141, var_145);
                start_for_6:;
                    if (iter_cmp(var_146) == 0) goto end_for_6;
                    var_147 = wp::iter_next(var_146);
                    // if HALF_FILL or SYMMETRIC_FULL_FILL:                                       <L 1125>
                    var_148 = var_114;
                    if (!var_148) {
                        var_148 = var_148 || var_116;
                    }
                    if (var_148) {
                        // if not (                                                               <L 1126>
                        // dx > 0                                                                 <L 1127>
                        var_151 = (var_129 > var_150);
                        var_149 = var_151;
                        if (!var_149) {
                            // or (dx == 0 and dy > 0)                                            <L 1128>
                            var_154 = (var_129 == var_153);
                            var_152 = var_154;
                            if (var_152) {
                                var_156 = (var_138 > var_155);
                                var_152 = var_152 && var_156;
                            }
                            var_149 = var_149 || var_152;
                        }
                        if (!var_149) {
                            // or (dx == 0 and dy == 0 and dz >= 0)                               <L 1129>
                            var_159 = (var_129 == var_158);
                            var_157 = var_159;
                            if (var_157) {
                                var_161 = (var_138 == var_160);
                                var_157 = var_157 && var_161;
                            }
                            if (var_157) {
                                var_163 = (var_147 >= var_162);
                                var_157 = var_157 && var_163;
                            }
                            var_149 = var_149 || var_157;
                        }
                        var_164 = wp::unot(var_149);
                        if (var_164) {
                            // continue                                                           <L 1131>
                            goto start_for_6;
                        }
                    }
                    // target_x = central_atom_cell_coords[0] + dx                                <L 1132>
                    var_166 = wp::extract(var_49, var_165);
                    var_167 = wp::add(var_166, var_129);
                    // target_y = central_atom_cell_coords[1] + dy                                <L 1133>
                    var_169 = wp::extract(var_49, var_168);
                    var_170 = wp::add(var_169, var_138);
                    // target_z = central_atom_cell_coords[2] + dz                                <L 1134>
                    var_172 = wp::extract(var_49, var_171);
                    var_173 = wp::add(var_172, var_147);
                    // if not pbc_x and (target_x < 0 or target_x >= cpd_x):                      <L 1136>
                    var_175 = wp::unot(var_92);
                    var_174 = var_175;
                    if (var_174) {
                        var_178 = (var_167 < var_177);
                        var_176 = var_178;
                        if (!var_176) {
                            var_179 = (var_167 >= var_106);
                            var_176 = var_176 || var_179;
                        }
                        var_174 = var_174 && var_176;
                    }
                    if (var_174) {
                        // continue                                                               <L 1137>
                        goto start_for_6;
                    }
                    // if not pbc_y and (target_y < 0 or target_y >= cpd_y):                      <L 1138>
                    var_181 = wp::unot(var_97);
                    var_180 = var_181;
                    if (var_180) {
                        var_184 = (var_170 < var_183);
                        var_182 = var_184;
                        if (!var_182) {
                            var_185 = (var_170 >= var_108);
                            var_182 = var_182 || var_185;
                        }
                        var_180 = var_180 && var_182;
                    }
                    if (var_180) {
                        // continue                                                               <L 1139>
                        goto start_for_6;
                    }
                    // if not pbc_z and (target_z < 0 or target_z >= cpd_z):                      <L 1140>
                    var_187 = wp::unot(var_102);
                    var_186 = var_187;
                    if (var_186) {
                        var_190 = (var_173 < var_189);
                        var_188 = var_190;
                        if (!var_188) {
                            var_191 = (var_173 >= var_110);
                            var_188 = var_188 || var_191;
                        }
                        var_186 = var_186 && var_188;
                    }
                    if (var_186) {
                        // continue                                                               <L 1141>
                        goto start_for_6;
                    }
                    // cs_x, wc_x = wpdivmod(target_x, cpd_x)                                     <L 1143>
                    wpdivmod_0(var_167, var_106, var_192, var_193);
                    // cs_y, wc_y = wpdivmod(target_y, cpd_y)                                     <L 1144>
                    wpdivmod_0(var_170, var_108, var_194, var_195);
                    // cs_z, wc_z = wpdivmod(target_z, cpd_z)                                     <L 1145>
                    wpdivmod_0(var_173, var_110, var_196, var_197);
                    // linear_cell_index = (                                                      <L 1146>
                    // s_cell_offset + wc_x + cpd_x * (wc_y + cpd_y * wc_z)                       <L 1147>
                    var_198 = wp::add(var_79, var_193);
                    var_199 = wp::mul(var_108, var_197);
                    var_200 = wp::add(var_195, var_199);
                    var_201 = wp::mul(var_106, var_200);
                    var_202 = wp::add(var_198, var_201);
                    // cell_start_index = cell_atom_start_indices[linear_cell_index]              <L 1149>
                    var_203 = wp::address(var_cell_atom_start_indices, var_202);
                    var_206 = wp::load(var_203, var_cell_atom_start_indices, var_205);
                    var_204 = wp::copy(var_206);
                    // num_atoms_in_cell = atoms_per_cell_count[linear_cell_index]                <L 1150>
                    var_207 = wp::address(var_atoms_per_cell_count, var_202);
                    var_210 = wp::load(var_207, var_atoms_per_cell_count, var_209);
                    var_208 = wp::copy(var_210);
                    // for cell_atom_idx in range(num_atoms_in_cell):                             <L 1152>
                    var_211 = wp::range(var_208);
                    start_for_8:;
                        if (iter_cmp(var_211) == 0) goto end_for_8;
                        var_212 = wp::iter_next(var_211);
                        // j_slot = cell_start_index + cell_atom_idx                              <L 1153>
                        var_213 = wp::add(var_204, var_212);
                        // neighbor_atom_idx = cell_atom_list[j_slot]                             <L 1154>
                        var_214 = wp::address(var_cell_atom_list, var_213);
                        var_217 = wp::load(var_214, var_cell_atom_list, var_216);
                        var_215 = wp::copy(var_217);
                        // neighbor_atom_shift = atom_periodic_shifts[neighbor_atom_idx]          <L 1155>
                        var_218 = wp::address(var_atom_periodic_shifts, var_215);
                        var_221 = wp::load(var_218, var_atom_periodic_shifts, var_220);
                        var_219 = wp::copy(var_221);
                        // neighbor_pos = positions[neighbor_atom_idx]                            <L 1156>
                        var_222 = wp::address(var_positions, var_215);
                        var_225 = wp::load(var_222, var_positions, var_224);
                        var_223 = wp::copy(var_225);
                        // if not ATOM_CENTRIC_DIRECT:                                            <L 1157>
                        var_226 = wp::unot(var_6);
                        if (var_226) {
                            // neighbor_atom_shift = sorted_atom_periodic_shifts[j_slot]          <L 1158>
                            var_227 = wp::address(var_sorted_atom_periodic_shifts, var_213);
                            var_230 = wp::load(var_227, var_sorted_atom_periodic_shifts, var_229);
                            var_228 = wp::copy(var_230);
                            // neighbor_pos = sorted_positions[j_slot]                            <L 1159>
                            var_231 = wp::address(var_sorted_positions, var_213);
                            var_234 = wp::load(var_231, var_sorted_positions, var_233);
                            var_232 = wp::copy(var_234);
                        }
                        var_235 = wp::where(var_226, var_228, var_219);
                        var_236 = wp::where(var_226, var_232, var_223);
                        // shift_x = cs_x                                                         <L 1161>
                        var_237 = wp::copy(var_192);
                        // shift_y = cs_y                                                         <L 1162>
                        var_238 = wp::copy(var_194);
                        // shift_z = cs_z                                                         <L 1163>
                        var_239 = wp::copy(var_196);
                        // if pbc_x:                                                              <L 1164>
                        var_240 = wp::copy(var_92);
                        if (var_240) {
                            // shift_x += central_atom_shift[0] - neighbor_atom_shift[0]          <L 1165>
                            var_242 = wp::extract(var_47, var_241);
                            var_244 = wp::extract(var_235, var_243);
                            var_245 = wp::sub(var_242, var_244);
                            var_246 = wp::add(var_237, var_245);
                        }
                        else {
                            // shift_x = 0                                                        <L 1167>
                        }
                        var_248 = wp::where(var_240, var_246, var_247);
                        // if pbc_y:                                                              <L 1168>
                        var_249 = wp::copy(var_97);
                        if (var_249) {
                            // shift_y += central_atom_shift[1] - neighbor_atom_shift[1]          <L 1169>
                            var_251 = wp::extract(var_47, var_250);
                            var_253 = wp::extract(var_235, var_252);
                            var_254 = wp::sub(var_251, var_253);
                            var_255 = wp::add(var_238, var_254);
                        }
                        else {
                            // shift_y = 0                                                        <L 1171>
                        }
                        var_257 = wp::where(var_249, var_255, var_256);
                        // if pbc_z:                                                              <L 1172>
                        var_258 = wp::copy(var_102);
                        if (var_258) {
                            // shift_z += central_atom_shift[2] - neighbor_atom_shift[2]          <L 1173>
                            var_260 = wp::extract(var_47, var_259);
                            var_262 = wp::extract(var_235, var_261);
                            var_263 = wp::sub(var_260, var_262);
                            var_264 = wp::add(var_239, var_263);
                        }
                        else {
                            // shift_z = 0                                                        <L 1175>
                        }
                        var_266 = wp::where(var_258, var_264, var_265);
                        // if dx == 0 and dy == 0 and dz == 0:                                    <L 1177>
                        var_269 = (var_129 == var_268);
                        var_267 = var_269;
                        if (var_267) {
                            var_271 = (var_138 == var_270);
                            var_267 = var_267 && var_271;
                        }
                        if (var_267) {
                            var_273 = (var_147 == var_272);
                            var_267 = var_267 && var_273;
                        }
                        if (var_267) {
                            // if HALF_FILL or SYMMETRIC_FULL_FILL:                               <L 1178>
                            var_274 = var_114;
                            if (!var_274) {
                                var_274 = var_274 || var_116;
                            }
                            if (var_274) {
                                // if neighbor_atom_idx <= atom_idx:                              <L 1179>
                                var_275 = (var_215 <= var_12);
                                if (var_275) {
                                    // continue                                                   <L 1180>
                                    goto start_for_8;
                                }
                            }
                            else {
                                // if neighbor_atom_idx == atom_idx:                              <L 1182>
                                var_276 = (var_215 == var_12);
                                if (var_276) {
                                    // continue                                                   <L 1183>
                                    goto start_for_8;
                                }
                            }
                        }
                        // if shift_x == 0 and shift_y == 0 and shift_z == 0:                     <L 1185>
                        var_279 = (var_248 == var_278);
                        var_277 = var_279;
                        if (var_277) {
                            var_281 = (var_257 == var_280);
                            var_277 = var_277 && var_281;
                        }
                        if (var_277) {
                            var_283 = (var_266 == var_282);
                            var_277 = var_277 && var_283;
                        }
                        if (var_277) {
                            // dr = neighbor_pos - central_atom_position                          <L 1186>
                            var_284 = wp::sub(var_236, var_46);
                        }
                        else {
                            // fractional_shift = type(central_atom_position)(                    <L 1188>
                            // type(cutoff)(shift_x),                                             <L 1189>
                            var_285 = wp::float64(var_248);
                            // type(cutoff)(shift_y),                                             <L 1190>
                            var_286 = wp::float64(var_257);
                            // type(cutoff)(shift_z),                                             <L 1191>
                            var_287 = wp::float64(var_266);
                            var_288 = wp::vec_t<3, wp::float64>(var_285, var_286, var_287);
                            // cartesian_shift = cell_transpose * fractional_shift                <L 1193>
                            var_289 = wp::mul(var_61, var_288);
                            // dr = neighbor_pos - central_atom_position + cartesian_shift        <L 1194>
                            var_290 = wp::sub(var_236, var_46);
                            var_291 = wp::add(var_290, var_289);
                        }
                        var_292 = wp::where(var_277, var_284, var_291);
                        // distance_sq = wp.dot(dr, dr)                                           <L 1195>
                        var_293 = wp::dot(var_292, var_292);
                        // if distance_sq < cutoff_distance_sq:                                   <L 1197>
                        var_294 = (var_293 < var_52);
                        if (var_294) {
                            // if SYMMETRIC_FULL_FILL:                                            <L 1198>
                            // pos_i = wp.atomic_add(num_neighbors, atom_idx, 1)                  <L 1199>
                            var_296 = wp::atomic_add(var_num_neighbors, var_12, var_295);
                            // if pos_i < max_neighbors:                                          <L 1200>
                            var_297 = (var_296 < var_55);
                            if (var_297) {
                                // store_neighbor(                                                <L 1201>
                                // atom_idx,                                                      <L 1202>
                                // pos_i,                                                         <L 1203>
                                // atom_idx,                                                      <L 1204>
                                // neighbor_atom_idx,                                             <L 1205>
                                // wp.vec3i(shift_x, shift_y, shift_z),                           <L 1206>
                                var_298 = wp::vec_t<3, wp::int32>(var_248, var_257, var_266);
                                // dr,                                                            <L 1207>
                                // distance_sq,                                                   <L 1208>
                                // neighbor_matrix,                                               <L 1209>
                                // neighbor_matrix_shifts,                                        <L 1210>
                                // neighbor_vectors,                                              <L 1211>
                                // neighbor_distances,                                            <L 1212>
                                // pair_params,                                                   <L 1213>
                                // pair_energies,                                                 <L 1214>
                                // pair_forces,                                                   <L 1215>
                                _make_store_neighbor_fn__locals___store_neighbor_0(var_12, var_296, var_12, var_215, var_298, var_292, var_293, var_neighbor_matrix, var_neighbor_matrix_shifts, var_neighbor_vectors, var_neighbor_distances, var_pair_params, var_pair_energies, var_pair_forces);
                            }
                            // pos_j = wp.atomic_add(                                             <L 1217>
                            // num_neighbors, neighbor_atom_idx, 1                                <L 1218>
                            var_300 = wp::atomic_add(var_num_neighbors, var_215, var_299);
                            // if pos_j < max_neighbors:                                          <L 1220>
                            var_301 = (var_300 < var_55);
                            if (var_301) {
                                // store_neighbor(                                                <L 1221>
                                // neighbor_atom_idx,                                             <L 1222>
                                // pos_j,                                                         <L 1223>
                                // neighbor_atom_idx,                                             <L 1224>
                                // atom_idx,                                                      <L 1225>
                                // wp.vec3i(-shift_x, -shift_y, -shift_z),                        <L 1226>
                                var_302 = wp::neg(var_248);
                                var_303 = wp::neg(var_257);
                                var_304 = wp::neg(var_266);
                                var_305 = wp::vec_t<3, wp::int32>(var_302, var_303, var_304);
                                // -dr,                                                           <L 1227>
                                var_306 = wp::neg(var_292);
                                // distance_sq,                                                   <L 1228>
                                // neighbor_matrix,                                               <L 1229>
                                // neighbor_matrix_shifts,                                        <L 1230>
                                // neighbor_vectors,                                              <L 1231>
                                // neighbor_distances,                                            <L 1232>
                                // pair_params,                                                   <L 1233>
                                // pair_energies,                                                 <L 1234>
                                // pair_forces,                                                   <L 1235>
                                _make_store_neighbor_fn__locals___store_neighbor_0(var_215, var_300, var_215, var_12, var_305, var_306, var_293, var_neighbor_matrix, var_neighbor_matrix_shifts, var_neighbor_vectors, var_neighbor_distances, var_pair_params, var_pair_energies, var_pair_forces);
                            }
                            // if not SYMMETRIC_FULL_FILL:                                        <L 1254>
                            var_307 = wp::unot(var_116);
                            if (var_307) {
                                // n += 1                                                         <L 1255>
                                var_309 = wp::add(var_123, var_308);
                            }
                            var_310 = wp::where(var_307, var_309, var_123);
                        }
                        var_311 = wp::where(var_294, var_310, var_123);
                        wp::assign(var_123, var_311);
                        goto start_for_8;
                    end_for_8:;
                    goto start_for_6;
                end_for_6:;
                goto start_for_4;
            end_for_4:;
            goto start_for_2;
        end_for_2:;
        // if not SYMMETRIC_FULL_FILL:                                                            <L 1257>
        var_312 = wp::unot(var_116);
        if (var_312) {
            // num_neighbors[output_row] = n                                                      <L 1258>
            wp::array_store(var_num_neighbors, var_13, var_123);
        }
    }
}

