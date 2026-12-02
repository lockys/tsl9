#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
typedef uint8_t (*read_byte)(void *, uint32_t);
typedef struct { uint32_t r[32]; uint32_t pc; } State;

/* Bounded projection: State and callback must be non-null, r[0] zero.
 * Read is synchronous and successful and cannot observe or mutate State.
 * This interface does not model faults, traps, or the firmware ABI. */
__declspec(dllexport) void entry(State *s, read_byte read, void *ctx) {
    uint32_t address = s->r[10] + 11u;
#ifdef BAD_OFFSET
    address++;
#endif
    uint32_t tag = read(ctx, address);
    uint32_t value = (tag - 1u) & 255u;
    s->r[14] = 1u;
    s->r[15] = value;
#ifdef BAD_VALUE
    s->r[15] = tag;
#endif
#ifdef BAD_BRANCH
    s->pc = value >= 1u ? 0x16c6cu : 0x16b8cu;
#else
    s->pc = value > 1u ? 0x16c6cu : 0x16b8cu;
#endif
}
#ifdef __cplusplus
}
#endif
