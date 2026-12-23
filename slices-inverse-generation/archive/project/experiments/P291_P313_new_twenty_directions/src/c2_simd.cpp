#include "c2_wire.hpp"
#include <immintrin.h>
#include <chrono>
#include <iostream>
#include <vector>
#include <random>

struct Fixture {State state,next;int budget,t,complete;Bits ref;};
static Bits atom_mask,label_mask;
static int masks[5]={0,0,0,0,0};

static Bits simd(State s,int remaining,const Vocab &v) {
    Bits out=empty_set();
    if(s.phase==ended){mark(out,v.eos);return out;}
    if(s.phase==unsupported||s.n<1||s.n>20)return out;
    const int missing=s.n-counts(s.cover);
    if(s.phase==atoms && s.n<20 && remaining>=1+lb(missing+1))out=atom_mask;
    if(s.phase==edge && !missing)mark(out,v.eos);
    if(s.phase==image) {
        if(s.u>=0&&s.v>=0&&s.u<s.n&&s.v<s.n&&
           remaining>=1+lb(missing-counts(((1U<<s.u)|(1U<<s.v))&~s.cover)))return label_mask;
        return out;
    }
    int effective=missing-1,budget=remaining-3;
    uint32_t covered=s.cover;
    if(s.phase==second) {
        if(s.u<0||s.u>=s.n)return out;
        const unsigned u=1U<<s.u;
        effective=missing-int(!(covered&u));
        budget=remaining-2;
        covered|=u;
    }
    for(int i=0;i<s.n;i+=8){
        auto candidates=_mm256_setr_epi32(i,i+1,i+2,i+3,i+4,i+5,i+6,i+7);
        const auto ones=_mm256_set1_epi32(1),zeros=_mm256_setzero_si256();
        auto mask=_mm256_sllv_epi32(ones,candidates);
        auto absent=_mm256_cmpeq_epi32(_mm256_and_si256(mask,_mm256_set1_epi32(covered)),zeros);
        auto e=_mm256_max_epi32(_mm256_add_epi32(_mm256_set1_epi32(effective),absent),zeros);
        auto lbv=_mm256_srli_epi32(_mm256_add_epi32(e,ones),1);
        lbv=_mm256_add_epi32(lbv,_mm256_slli_epi32(lbv,1));
        auto pass=_mm256_and_si256(_mm256_cmpgt_epi32(_mm256_set1_epi32(budget+1),lbv),
                                   _mm256_cmpgt_epi32(_mm256_set1_epi32(s.n),candidates));
        int ids=_mm256_movemask_ps(_mm256_castsi256_ps(pass));
        while(ids){const int bit=__builtin_ctz(ids);mark(out,v.endpoint[i+bit]);ids&=ids-1;}
    }
    return out;
}

template<int P> static Bits specialized(State s,int b,const Vocab& v){s.phase=P;return legal(s,b,v);}
using MaskF=Bits(*)(State,int,const Vocab &);
static MaskF functions[]={specialized<0>,specialized<1>,specialized<2>,specialized<3>,specialized<4>,specialized<5>};
static Bits dispatch(State s,int b,const Vocab& v){return functions[s.phase](s,b,v);}

int main(){
    Vocab v{};
    std::cin>>v.n_atom>>v.n_label>>v.eos;
    for(int i=0;i<v.n_atom;++i){std::cin>>v.atom[i];mark(atom_mask,v.atom[i]);}
    for(int i=0;i<v.n_label;++i){std::cin>>v.label[i];mark(label_mask,v.label[i]);}
    for(auto& x:v.endpoint)std::cin>>x;
    int n;std::cin>>n;
    std::vector<Fixture> input(n);
    for(auto& f:input){
        auto &s=f.state,&want=f.next;
        std::cin>>s.phase>>s.n>>s.u>>s.v>>s.cover>>f.budget>>f.t;
        std::cin>>want.phase>>want.n>>want.u>>want.v>>want.cover>>f.complete;
        for(auto &x:f.ref.word)std::cin>>x;
    }
    std::vector<std::pair<std::string,MaskF>> arms={{"scalar",legal},{"simd",simd},{"phase_specialized",dispatch}};
    for(auto v0:arms)for(auto &f:input){
        const auto got=v0.second(f.state,f.budget,v);
        for(int i=0;i<words;++i)if(got.word[i]!=f.ref.word[i]){
            std::cerr<<"mismatch "<<v0.first<<" phase="<<f.state.phase<<" n="<<f.state.n<<" budget="<<f.budget<<" word="<<i<<'\n';return 1;
        }
    }
    std::mt19937 g(291313);
    std::cout<<"repeat,arm,ns_per_mask,n_states,status\n";
    for(int i=0;i<13;++i){
        if(g()&1)std::swap(arms[0],arms[2]);
        if(g()&1)std::swap(arms[1],arms[2]);
        for(auto &arm:arms){
            volatile uint32_t crc=0;
            auto t0=std::chrono::steady_clock::now();
            for(int loop=0;loop<96;++loop) for(auto &f:input){const auto b=arm.second(f.state,f.budget,v);crc=crc+b.word[loop%words];}
            auto e=std::chrono::steady_clock::now();
            const auto ns=std::chrono::duration<double,std::nano>(e-t0).count();
            std::cout<<i<<','<<arm.first<<','<<ns/(n*96)<<','<<n<<",PASS\n";
        }
    }
}
