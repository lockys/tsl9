#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef uint32_t (*provider_mem_fn)(void *, uint32_t, uint32_t, uint32_t, uint32_t);
typedef struct { uint32_t r[32], pc; } provider_state;
/* Boundary: state is injected AFTER the unknown provider returns. */
__declspec(dllexport) void after_provider_12a50(provider_state *s, provider_mem_fn mem, void *ctx) {
    (void)mem; (void)ctx;
    s->r[10] = 0x40006000u;
    s->r[11] = s->r[2] + 12u;
    s->r[10] += 0x400u;
    s->r[1] = 0x12a5eu;
    s->r[0] = 0;
    s->pc = 0x18ca4u;
}
#ifdef __cplusplus
}
#endif
