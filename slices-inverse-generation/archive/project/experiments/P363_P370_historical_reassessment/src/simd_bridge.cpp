#define main archived_j14_main
#include "c2_simd.cpp"
#undef main

extern "C" void mask_init(const int* atoms, int na, const int* labels,
                          int nl, const int* endpoints, int eos);
extern "C" void mask_words(uint64_t packed, int remaining, uint32_t* out);

static Vocab live_vocab{};

void mask_init(const int* atoms, int na, const int* labels, int nl,
               const int* endpoints, int eos) {
    atom_mask = empty_set();
    label_mask = empty_set();
    live_vocab.n_atom = na;
    live_vocab.n_label = nl;
    live_vocab.eos = eos;
    for (int i = 0; i < na; ++i) {
        live_vocab.atom[i] = atoms[i];
        mark(atom_mask, atoms[i]);
    }
    for (int i = 0; i < nl; ++i) {
        live_vocab.label[i] = labels[i];
        mark(label_mask, labels[i]);
    }
    for (int i = 0; i < max_nodes; ++i) live_vocab.endpoint[i] = endpoints[i];
}

void mask_words(uint64_t packed, int remaining, uint32_t* out) {
    const State state{int((packed >> 35) & 7), int((packed >> 20) & 31),
                      int((packed >> 25) & 31), int((packed >> 30) & 31),
                      uint32_t(packed & ((1U << 20) - 1))};
    const Bits result = simd(state, remaining, live_vocab);
    std::copy(result.word, result.word + words, out);
}
