from pathlib import Path
# Control generator. The aligned ordered graph builder and the projection of outputs are identical.
s=Path("src/fold.hpp").read_text()
prefix=s.index("struct Fold")
g=s[prefix:]
vset="""
struct VSet{
 struct Entry{M key,context;};
 Entry entries[2048];unsigned char valid[2048];
 void clear(){memset(valid,0,sizeof valid);}
 M add(M k,M ctx,int epoch){
  unsigned i=(k*11400714819323198485ull)>>53;
  for(;;){
   if(valid[i]!=epoch){valid[i]=epoch;entries[i]={k,ctx};return ctx;}
   auto&cell=entries[i];
   if(cell.key==k){
    M before=cell.context;
    cell.context=before|ctx;
    return before^cell.context;
   }
   i=(i+1)%2048;
  }
 }
};
"""
i=g.index('  M hash=');j=g.index(' template<int l,bool share> inline void emit',i)
g=g[:i]+"""  return dictionary.add(key,m,root+1);
 }
"""+g[j:]
g=g.replace('struct Fold {','template<bool cache> struct Variation {')
i=g.index(' Cell seen');j=g.index(' ll visits',i)
g=g[:i]+""" VSet dictionary;
 unsigned char made[N];
 M conditions[cache?N:1][64];
 inline void materialize(int v){
  if constexpr(cache){
   if(made[v])return;
   Row &z=rows[v%W];
   for(int j=0;j<z.len;j++)conditions[v][j]=project(z.slots[j].sources,v/W-63);
   made[v]=1;
  }
 }
"""+g[j:]
g=g.replace('if constexpr(share)memset(gen,0,sizeof(gen));else memset(serial,0,b*64);','dictionary.clear(); if constexpr(cache)memset(made,0,sizeof(made));')
g=g.replace('m&=project(e.sources,v/W-63)&live;', '''if constexpr(cache) m&=conditions[v][&e-rows[v%W].slots]&live;
  else m&=project(e.sources,v/W-63)&live;''')
g=g.replace('if(z.special){','if(z.special){materialize(C+root);')
g=g.replace('if(age[v]!=root+1)return;','if(age[v]!=root+1)return;materialize(v);')
g=g.replace('for(int i=0;i<z.len&&(m&live);i++)','materialize(v);for(int i=0;i<z.len&&(m&live);i++)')
g=g.replace('return;materialize(v);','return;\n   materialize(v);')
Path('build/variation.hpp').write_text(vset+g)

