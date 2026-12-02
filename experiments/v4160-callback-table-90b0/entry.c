#include <stdint.h>
/* Host projection, not the target ABI; successful little-endian word accesses. */
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*load32)(void *,uint32_t);
typedef void (*store32)(void *,uint32_t,uint32_t);
struct entry_result { uint32_t pc,sp,ra,s0,s1,a0,a4,a5; };
__declspec(dllexport) void entry_90b0(uint32_t sp,uint32_t ra,uint32_t s0,
 uint32_t s1,uint32_t a0,load32 load,store32 store,void *ctx,struct entry_result *r)
{
    const uint32_t table=0x2000be08u;
    sp-=16u;
    store(ctx,sp+8u,s0); store(ctx,sp+4u,s1); store(ctx,sp+12u,ra);
    s0=0; s1=table;
    r->pc=load(ctx,table+4u)!=a0 ? 0x9110u : 0x90ccu;
    r->sp=sp; r->ra=ra; r->s0=s0; r->s1=s1; r->a0=a0;
    r->a4=15u; r->a5=table;
}
#ifdef __cplusplus
}
#endif
