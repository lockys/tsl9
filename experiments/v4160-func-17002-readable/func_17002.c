#include <stdint.h>

/* Offline architectural projection of original 0x17002..0x17040, one function per basic block.
 * The callee 0x16b0a is a boundary, never invoked: the caller resumes at the return point with
 * whatever registers and memory the callee really left. GP is an input register, not a constant.
 * Memory callbacks are synchronous and must not modify state or jump out. */
typedef struct { uint32_t r[32], pc; } state;
typedef uint32_t (*load_fn)(void *, uint32_t addr, uint32_t size);
typedef void (*store_fn)(void *, uint32_t addr, uint32_t size, uint32_t value);
#ifdef __cplusplus
#define API extern "C" __declspec(dllexport)
#else
#define API __declspec(dllexport)
#endif

enum { RA = 1, SP = 2, GP = 3, A0 = 10, A4 = 14, A5 = 15 };
enum { FLAGS = 360, CLEAR0 = 361, CLEAR1 = 362 };

/* 17002..17010: frame, load flag byte, test bit0 */
API void blk_17002(state *s, load_fn ld, store_fn st, void *c) {
    s->r[SP] -= UINT32_C(16);
    s->r[A5] = ld(c, s->r[GP] + FLAGS, 1);
    st(c, s->r[SP] + UINT32_C(12), 4, s->r[RA]);
    s->r[A4] = s->r[A5] & UINT32_C(1);
    s->pc = s->r[A4] == 0 ? UINT32_C(0x17020) : UINT32_C(0x17010);
}

/* 17010..1701c: clear bit0, call 0x16b0a(1), return point 0x1701c */
API void blk_17010(state *s, load_fn ld, store_fn st, void *c) {
    (void)ld;
    s->r[A5] &= ~UINT32_C(1);
    s->r[A0] = UINT32_C(1);
    st(c, s->r[GP] + FLAGS, 1, s->r[A5] & 0xff);
    s->r[RA] = UINT32_C(0x1701c);
    s->pc = UINT32_C(0x16b0a);
}

/* 1701c..17020 */
API void blk_1701c(state *s, load_fn ld, store_fn st, void *c) {
    (void)ld;
    st(c, s->r[GP] + CLEAR0, 1, 0);
    s->pc = UINT32_C(0x17020);
}

/* 17020..1702a: reload flag byte, test bit1 */
API void blk_17020(state *s, load_fn ld, store_fn st, void *c) {
    (void)st; (void)c;
    s->r[A5] = ld(c, s->r[GP] + FLAGS, 1);
    s->r[A4] = s->r[A5] & UINT32_C(2);
    s->pc = s->r[A4] == 0 ? UINT32_C(0x1703a) : UINT32_C(0x1702a);
}

/* 1702a..17036: clear bit1, call 0x16b0a(2), return point 0x17036 */
API void blk_1702a(state *s, load_fn ld, store_fn st, void *c) {
    (void)ld;
    s->r[A5] &= ~UINT32_C(2);
    s->r[A0] = UINT32_C(2);
    st(c, s->r[GP] + FLAGS, 1, s->r[A5] & 0xff);
    s->r[RA] = UINT32_C(0x17036);
    s->pc = UINT32_C(0x16b0a);
}

/* 17036..1703a */
API void blk_17036(state *s, load_fn ld, store_fn st, void *c) {
    (void)ld;
    st(c, s->r[GP] + CLEAR1, 1, 0);
    s->pc = UINT32_C(0x1703a);
}

/* 1703a..17040: restore RA, release frame, return (bit0 of target cleared) */
API void blk_1703a(state *s, load_fn ld, store_fn st, void *c) {
    (void)st;
    s->r[RA] = ld(c, s->r[SP] + UINT32_C(12), 4);
    s->r[SP] += UINT32_C(16);
    s->pc = s->r[RA] & ~UINT32_C(1);
}
