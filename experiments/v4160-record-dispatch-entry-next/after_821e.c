#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*memory_fn)(void *, uint32_t, uint32_t, uint32_t, uint32_t);
typedef struct { uint32_t sp,s0,ra,a0,a1,a2,a5,pc; } after_state;
/* Memory callback: write=0 reads and returns value; write=1 writes value. */
__declspec(dllexport) void after_821e(after_state *s, memory_fn m, void *ctx) {
    uint32_t p, v;
    if (!s->a0) {
        s->ra=m(ctx,s->sp+44u,4,0,0);
        s->s0=m(ctx,s->sp+40u,4,0,0);
        s->sp+=48u; s->pc=s->ra & ~1u; return;
    }
    s->a5=m(ctx,s->s0+11u,1,0,0)&255u;
    if (s->a5) { s->a0=s->s0; s->ra=0x12a6cu; s->pc=0x16b7cu; return; }
    s->a5=m(ctx,s->s0,2,0,0)&65535u;
    s->a2=m(ctx,s->s0+2u,1,0,0)&255u;
    m(ctx,s->sp+20u,2,1,0);
    m(ctx,s->sp+12u,4,1,s->a5);
    m(ctx,s->sp+22u,1,1,s->a2);
    p=m(ctx,0x4004cu,4,0,0);
    s->a5=p; s->a1=s->s0+3u; v=s->sp+23u; s->a0=v;
    s->ra=0x12a50u; s->pc=p & ~1u;
}
#ifdef __cplusplus
}
#endif
