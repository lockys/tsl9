#include <stdint.h>

/* Synthetic byte-addressed memory; callback returns a byte, without faults. */
typedef uint8_t (*load_byte_fn)(void *, uint32_t);
typedef struct { uint32_t gp, ra, a0, pc; } getter_state;
#ifdef __cplusplus
extern "C"
#endif
__declspec(dllexport) void getter_81aa(getter_state *s, load_byte_fn load, void *ctx) {
    s->a0 = load(ctx, s->gp + UINT32_C(167));
    s->pc = s->ra & ~UINT32_C(1);
}
