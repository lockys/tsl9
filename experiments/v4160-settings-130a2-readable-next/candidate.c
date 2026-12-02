#include <stdint.h>
#include <stddef.h>

/* Flat little-endian RAM, with every access observable and kept in program order.
   Inputs represent state immediately after the provider has returned. */
typedef struct { uint32_t address, width, value, write; } Access;
typedef struct {
    uint8_t ram[1024];
    uint32_t s0, sp, ra, pc, count, fault;
    Access access[8];
} State;

static uint32_t load(State *s, uint32_t address, uint32_t width) {
    uint32_t v = 0, i;
    if (s->count >= 8 || address > 1024 || width > 1024 - address) { s->fault = 1; return 0; }
    for (i = 0; i < width; ++i) v |= (uint32_t)s->ram[address + i] << (8 * i);
    s->access[s->count].address = address; s->access[s->count].width = width;
    s->access[s->count].value = v; s->access[s->count++].write = 0;
    return v;
}
static void store(State *s, uint32_t address, uint32_t width, uint32_t v) {
    uint32_t i;
    if (s->count >= 8 || address > 1024 || width > 1024 - address) { s->fault = 1; return; }
    v &= width == 4 ? UINT32_MAX : ((UINT32_C(1) << (width * 8)) - 1);
    s->access[s->count].address = address; s->access[s->count].width = width;
    s->access[s->count].value = v; s->access[s->count++].write = 1;
    for (i = 0; i < width; ++i) s->ram[address + i] = (uint8_t)(v >> (8 * i));
}
#ifdef __cplusplus
extern "C" {
#endif
#if defined(_WIN32)
__declspec(dllexport)
#endif
void candidate(State *s) {
    uint32_t word, i;
    s->count = 0;
    for (i = 0; i < 8; ++i) { Access empty = {0, 0, 0, 0}; s->access[i] = empty; }
#ifdef MUTATE_STORE
    store(s, s->s0 + 254, 1, 0x5a);
#else
    store(s, s->s0 + 255, 1, 0x5a);
#endif
    word = load(s, s->s0, 4);
#ifdef MUTATE_MASK
    word = (word & 0x100) | 0x00ff0800;
#else
    word = (word & 0x200) | 0x00ff0800;
#endif
    store(s, s->s0, 4, word);
#ifdef MUTATE_CONSTANT
    store(s, s->s0 + 4, 2, 0x60fe);
#else
    store(s, s->s0 + 4, 2, 0x60ff);
#endif
    store(s, s->s0 + 6, 1, 0x14);
#ifdef MUTATE_RESTORE
    s->ra = load(s, s->sp + 12, 4);
    s->s0 = load(s, s->sp + 8, 4);
#else
    s->s0 = load(s, s->sp + 8, 4);
    s->ra = load(s, s->sp + 12, 4);
#endif
    s->sp += 16;
#ifdef MUTATE_TAIL
    s->pc = 0x13054;
#else
    s->pc = 0x13052;
#endif
}
#ifdef __cplusplus
}
#endif
