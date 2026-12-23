#include "c2_wire.hpp"
#include <iostream>
#include <stdexcept>

int main() {
    Vocab v{};
    std::cin>>v.n_atom>>v.n_label>>v.eos;
    for(int i=0;i<v.n_atom;++i)std::cin>>v.atom[i];
    for(int i=0;i<v.n_label;++i)std::cin>>v.label[i];
    for(auto& x:v.endpoint)std::cin>>x;
    int n;std::cin>>n;
    int ok=0;
    for (int i=0;i<n;++i) {
        State s, wanted;
        int b,t,complete;
        std::cin>>s.phase>>s.n>>s.u>>s.v>>s.cover>>b>>t;
        std::cin>>wanted.phase>>wanted.n>>wanted.u>>wanted.v>>wanted.cover>>complete;
        const Bits mask=legal(s,b,v);
        for(auto a:mask.word){
            unsigned int x;std::cin>>x;
            if(a!=x) {
                std::cerr<<"mask mismatch at "<<i<<"\n";return 1;
            }
        }
        Delta z=step(s,b,t,v);
        bool endpoint_match=true;
        if(wanted.phase==second||wanted.phase==image) endpoint_match=z.next.u==wanted.u;
        if(wanted.phase==image) endpoint_match=endpoint_match&&z.next.v==wanted.v;
        if(!std::cin||!endpoint_match||z.next.phase!=wanted.phase||z.next.n!=wanted.n||
            z.next.cover!=wanted.cover||z.complete!=complete){
            std::cerr<<"transition mismatch at "<<i<<"\n";return 1;
        }
        ++ok;
    }
    std::cout<<"PASS CPU compiled shared C2 subset implementation "<<ok<<" states\n";
    return ok ? 0 : 1;
}
